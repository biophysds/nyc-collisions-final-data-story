import pandas as pd
import streamlit as st
import plotly.express as px
from .data import table, evidence, subset, aggregate, share, OUTCOMES, BOROUGHS, download
from .charts import show, line, bars, heat, map_cells, BLUE, ORANGE

VIEWS = ['Annual and seasonal trends','Time of week','Borough comparisons','Geographic patterns','Contributing factors and outcomes','Model evaluation']

def filters():
    a,b = st.columns(2)
    years = a.slider('Years',2017,2025,(2017,2025))
    boroughs = b.multiselect('Recorded borough',BOROUGHS,default=BOROUGHS,format_func=lambda x:x.title())
    if not boroughs:
        st.info('Select at least one borough category.')
        st.stop()
    return years,boroughs

def outcome():
    return st.selectbox('Injury outcome',list(OUTCOMES))

def trend(years,boroughs):
    period=st.radio('Time grouping',['Year','Month of year','Season'],horizontal=True)
    kind=outcome(); n,d,p=OUTCOMES[kind]
    key,name,cal = {'Year':('year','app_annual_road_user',None),'Month of year':('month','app_monthly_borough','app_calendar_month'),'Season':('season','app_seasonal_borough','app_calendar_season')}[period]
    cols=['crashes',n,d]+([p] if p else [])
    a=aggregate(subset(table(name),years,boroughs),[key],cols)
    a['injury_share']=share(a[n],a[d])
    if key=='season':
        a[key]=pd.Categorical(a[key],categories=['Winter','Spring','Summer','Autumn'],ordered=True);a=a.sort_values(key)
    if cal:
        c=table(cal); c=c[c.year.between(*years)].groupby(key).days.sum(); a['crashes_per_day']=a.crashes/a[key].map(c)
    options={'Reported collisions':'crashes','Outcome crashes':n,'Outcome share (%)':'injury_share'}
    if p: options['People injured']=p
    if cal: options['Average crashes per calendar day']='crashes_per_day'
    metric=st.selectbox('Measurement',list(options)); line(a,key,options[metric],metric,ORANGE if metric!='Reported collisions' else BLUE)
    st.caption('Outcome shares use valid counts for the selected injury category, not road-user involvement or travel exposure. Calendar days are counted once, regardless of borough selection.')
    st.dataframe(a,hide_index=True);download(a,'trends')

def temporal(years,boroughs):
    kind=outcome(); n,d,_=OUTCOMES[kind]
    a=aggregate(subset(table('app_hourly_road_user'),years,boroughs),['weekday_num','hour'],['crashes',n,d])
    full=pd.MultiIndex.from_product([range(7),range(24)],names=['weekday_num','hour']).to_frame(index=False)
    a=full.merge(a,how='left').fillna(0);c=table('app_calendar'); c=c[c.year.between(*years)].groupby('weekday_num').occurrences.sum()
    a['average_crashes']=a.crashes/a.weekday_num.map(c); a['injury_share']=share(a[n],a[d]).where(a[d]>=100)
    heat(a,'average_crashes','Average reported crashes per occurrence','Blues');heat(a,'injury_share',kind+' injury share (%)','Oranges')
    st.caption('Percentages with fewer than 100 valid records are omitted. Frequency includes all calendar occurrences of each weekday.');download(a,'time_patterns')

def borough(years,boroughs):
    kind=outcome();n,d,_=OUTCOMES[kind];a=aggregate(subset(table('app_annual_road_user'),years,boroughs),['borough'],['crashes',n,d]);a['injury_share']=share(a[n],a[d]);a=a.sort_values('crashes',ascending=False)
    bars(a,'borough','crashes','Reported collisions');bars(a,'borough','injury_share',kind+' injury share (%)',ORANGE)
    st.caption('Unknown is a reporting category, not a sixth borough. No missing labels are assigned to a named borough.');st.dataframe(a,hide_index=True);download(a,'boroughs')

def geography(years,boroughs):
    c1,c2,c3=st.columns(3);size=c1.selectbox('Grid size (m)',[500,1000,2000],index=1);shift=c2.radio('Grid origin',['Original','Half-cell offset']);support=c3.selectbox('Minimum valid records',[50,100,200,500],index=1)
    kind=outcome();n,d,_=OUTCOMES[kind]; raw=table('app_geographic_grids'); raw=raw[(raw.grid_size_m==size)&(raw.offset_m==(0 if shift=='Original' else size/2))];raw=subset(raw,years,boroughs)
    a=aggregate(raw,['grid_x','grid_y','lat_center','lon_center'],['crashes',n,d]); a['injury_share']=share(a[n],a[d]).where(a[d]>=support)
    total=subset(table('app_annual_road_user'),years,boroughs).crashes.sum();st.metric('Mapped collisions',f'{a.crashes.sum():,}',f'{100*a.crashes.sum()/total:.2f}% of selected records' if total else None,delta_color='off')
    if a.empty: st.info('No mapped records for this selection.');return
    map_cells(a,'crashes','Reported collisions','Blues',n,d,size); supported=a.dropna(subset=['injury_share'])
    if not supported.empty:
        map_cells(supported,'injury_share',kind+' injury share (%)','Oranges',n,d,size)
        show(px.scatter(supported,x='crashes',y='injury_share',labels={'crashes':'Reported collisions','injury_share':'Injury share (%)'},hover_data=[n,d],color_discrete_sequence=[BLUE]))
        st.write(f'Spearman rank correlation among supported cells: {supported.crashes.corr(supported.injury_share,method="spearman"):.3f}')
    else: st.info('No cells meet the selected support threshold.')
    st.caption('Polygons represent projected grid cells, not exact crash locations. Counts and shares are not exposure-adjusted risk. Only one grid configuration is included at a time.')
    coverage=subset(table('app_geographic_coverage'),years,boroughs)
    coverage['coordinate_status']=coverage.valid_coord.gt(0).map({True:'Usable',False:'Unusable'})
    coverage=aggregate(coverage,['coordinate_status'],['crashes','valid_injury','injury_crashes'])
    coverage['injury_share']=share(coverage.injury_crashes,coverage.valid_injury)
    with st.expander('Coverage of selected records'):
        st.dataframe(coverage,hide_index=True)
        st.caption('Coverage uses disjoint coordinate-status groups from the geographic coverage table, not a count of grid cells.')
    download(a,'geographic_cells')

def factors(years,boroughs):
    metric=st.selectbox('Outcome',['Frequency','Overall injury share','Fatal collision share','Pedestrian injury share','Cyclist injury share','Motorist injury share'])
    if metric in ['Frequency','Overall injury share','Fatal collision share']:
        a=aggregate(subset(table('app_factors_by_year_borough'),years,boroughs),['factor'],['crashes','injury_crashes','valid_injury','fatal_crashes','valid_fatal']); n,d=('fatal_crashes','valid_fatal') if metric=='Fatal collision share' else ('injury_crashes','valid_injury')
    else:
        n,d,_=OUTCOMES[metric.split()[0]];a=aggregate(subset(table('app_factor_road_user'),years,boroughs),['factor'],['crashes',n,d])
    a['share']=share(a[n],a[d]); field='crashes' if metric=='Frequency' else 'share'; shown=a if field=='crashes' else a[a[d]>=100]; shown=shown.nlargest(15,field).sort_values(field)
    show(px.bar(shown,x=field,y='factor',orientation='h',hover_data=['crashes',n,d],labels={field:metric+' (%)' if field=='share' else metric,'factor':'Recorded factor'},color_discrete_sequence=[BLUE if field=='crashes' else ORANGE],height=550))
    st.caption('Factor categories overlap. Share rankings require 100 valid records and do not establish causation.');download(a,'factors')
    s=aggregate(subset(table('app_severity_by_year_borough'),years,boroughs),['year'],['severity_0','severity_1','severity_2','severity_3','people_killed','multiple_injuries']);st.subheader('Recorded casualty outcomes');line(s,'year','severity_0','Fatal collisions',ORANGE);st.dataframe(s.rename(columns={'severity_0':'Fatal','severity_1':'Nonfatal injury','severity_2':'No injury or death','severity_3':'Unknown'}),hide_index=True)

def models():
    a=evidence('extended_model_metrics'); period=st.selectbox('Evaluation period',['2024–2025','2024','2025']); rule=st.radio('Decision threshold',['fixed_0.50','development_balanced_accuracy'],format_func=lambda x:'0.50 fixed' if x=='fixed_0.50' else 'Development-selected'); a=a[(a.year.astype(str)==period)&(a.threshold_rule==rule)]
    model=st.selectbox('Model',a.model.tolist());r=a[a.model==model].iloc[0];cols=st.columns(3)
    for c,k in zip(cols,['roc_auc','precision','recall']):c.metric(k.replace('_',' ').title(),f'{r[k]:.3f}')
    st.write(f'Training records: {r.train_n:,}; evaluation records: {r.eval_n:,}; threshold: {r.threshold:.3f}. {r.training_scope}.')
    st.dataframe(pd.DataFrame([[r.tn,r.fp],[r.fn,r.tp]],index=['Actual no injury','Actual injury'],columns=['Predicted no injury','Predicted injury']))
    st.dataframe(a[['model','training_scope','roc_auc','average_precision','accuracy','balanced_accuracy','precision','recall','f1','brier']],hide_index=True)
    t=evidence('model_threshold_sensitivity');t=t[t.model==model]; threshold=st.select_slider('Explore pooled retrospective threshold',options=t.threshold.tolist(),value=0.5); v=t[t.threshold==threshold].iloc[0];st.write(f'Pooled 2024–2025: precision {v.precision:.1%}, recall {v.recall:.1%}, balanced accuracy {v.balanced_accuracy:.1%}.')
    show(px.line(t,x='threshold',y=['precision','recall','balanced_accuracy'],labels={'value':'Metric','variable':'Measure'}));st.caption('Exploration is retrospective; the slider does not select a new validated threshold or retrain a model. Matched nonlinear models use capped training subsets.')

def render():
    st.header('Explore it yourself');st.write('Choose a dashboard and compare measurements for the records that interest you. Each share is recomputed from counts, not averaged across groups.')
    view=st.selectbox('Dashboard',VIEWS)
    if view==VIEWS[-1]:models();return
    years,boroughs=filters();[trend,temporal,borough,geography,factors][VIEWS.index(view)](years,boroughs)
