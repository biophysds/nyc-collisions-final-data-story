import pandas as pd
import streamlit as st
import plotly.express as px
from .data import table, evidence, subset, aggregate, share, OUTCOMES, BOROUGHS, DAYS, download, readable, outcome_label, outcome_help
from .charts import show, line, paired_bars, heat, map_cells, BLUE, ORANGE
from .story import MODEL_NAMES, FULL_MODELS, MATCHED_MODELS

VIEWS = ['Annual and seasonal trends','Time of week','Borough comparisons','Geographic patterns','Contributing factors and outcomes','Model evaluation']
SLUGS = ['annual','time','boroughs','geography','factors','models']


def reset_filters():
    st.session_state['explore_years']=(2017,2025)
    st.session_state['explore_boroughs']=BOROUGHS.copy()
    for key in list(st.session_state):
        if key.startswith('filter_'):
            del st.session_state[key]


def filters():
    st.button('Reset filters',on_click=reset_filters,key='reset_explore')
    a,b=st.columns(2)
    years=a.slider('Years',2017,2025,(2017,2025),key='explore_years')
    boroughs=b.multiselect('Borough recorded in collision report',BOROUGHS,default=BOROUGHS,
        format_func=lambda x:'Unknown borough' if x=='UNKNOWN' else x.title(),key='explore_boroughs')
    if not boroughs:
        st.info('Select at least one borough category to explore results.')
        st.stop()
    total=subset(table('app_annual_road_user'),years,boroughs).crashes.sum()
    st.caption(f'Selected population: {years[0]}–{years[1]} · {total:,} reported collisions · '+('all borough categories' if len(boroughs)==6 else ', '.join(x.title() for x in boroughs)))
    return years,boroughs


def outcome():
    return st.selectbox('Road-user injury category',list(OUTCOMES),key='filter_outcome',
                        help='Overall includes any recorded injury. Other choices refer to injury outcomes, not road-user exposure.')


def trend(years,boroughs):
    period=st.radio('Compare by',['Year','Month of year','Season'],horizontal=True,key='filter_period')
    kind=outcome();n,d,p=OUTCOMES[kind]
    key,name,cal={'Year':('year','app_annual_road_user',None),'Month of year':('month','app_monthly_borough','app_calendar_month'),'Season':('season','app_seasonal_borough','app_calendar_season')}[period]
    a=aggregate(subset(table(name),years,boroughs),[key],['crashes',n,d]+([p] if p else []))
    a['injury_share']=share(a[n],a[d])
    if key=='season':
        a[key]=pd.Categorical(a[key],categories=['Winter','Spring','Summer','Autumn'],ordered=True);a=a.sort_values(key)
    if cal:
        c=table(cal);c=c[c.year.between(*years)].groupby(key).days.sum()
        a['crashes_per_day']=a.crashes/pd.to_numeric(a[key].map(c))
    if key=='month':
        import calendar
        a[key]=a[key].map(lambda v:calendar.month_abbr[int(v)])
    options={'Reported collisions':'crashes','Collisions involving selected injuries':n,'Percentage involving selected injuries (%)':'injury_share'}
    if p: options['Number of people injured']=p
    if cal: options['Average daily reported collisions']='crashes_per_day'
    metric=st.selectbox('Measurement',list(options),key='filter_trend_metric')
    field=options[metric]
    label=metric
    if field==n:label='Collisions involving '+outcome_label(kind)
    elif field=='injury_share':label='Percentage involving '+outcome_label(kind)+' (%)'
    elif field==p and kind!='Overall':label=kind+'s injured'
    line(a,key,field,label,BLUE if field in ('crashes','crashes_per_day') else ORANGE,'explore_trend')
    st.write(outcome_help(kind))
    if cal:st.caption('Monthly and seasonal daily averages account for different numbers of calendar days. Each day is counted once, not once per borough.')
    if field in ('crashes','crashes_per_day'):st.caption('The all-collision count does not change when a road-user injury category is selected.')
    st.dataframe(readable(a),hide_index=True);download(a,'trends')


def temporal(years,boroughs):
    kind=outcome();n,d,_=OUTCOMES[kind]
    a=aggregate(subset(table('app_hourly_road_user'),years,boroughs),['weekday_num','hour'],['crashes',n,d])
    full=pd.MultiIndex.from_product([range(7),range(24)],names=['weekday_num','hour']).to_frame(index=False)
    a=full.merge(a,how='left').fillna(0);c=table('app_calendar');c=c[c.year.between(*years)].groupby('weekday_num').occurrences.sum()
    a['average_crashes']=a.crashes/a.weekday_num.map(c);a['injury_share']=share(a[n],a[d]).where(a[d]>=100)
    heat(a,'average_crashes','Average reported collisions per weekday/hour','Blues','explore_time_count',n,d)
    heat(a,'injury_share','Percentage involving '+outcome_label(kind),'Oranges','explore_time_share',n,d)
    def time_label(r):return f'{DAYS[int(r.weekday_num)]}, {int(r.hour):02d}:00–{int(r.hour):02d}:59'
    if a.crashes.sum():
        r=a.loc[a.average_crashes.idxmax()];st.write(f'For this selection, the highest average collision frequency occurs on {time_label(r)} ({r.average_crashes:.2f} collisions).')
    if a.injury_share.notna().any():
        r=a.loc[a.injury_share.idxmax()];st.write(f'The highest injury percentage occurs on {time_label(r)} ({r.injury_share:.2f}%, among {int(r[d]):,} valid records).')
    else:st.info('No weekday/hour group has at least 100 valid records for this outcome.')
    st.caption('Outlined cells mark one maximum in each chart. Percentages with fewer than 100 valid records are omitted. Average frequency includes every calendar occurrence of the weekday.')
    st.write(outcome_help(kind));download(a,'time_patterns',label='Download heatmap data (CSV)')


def borough(years,boroughs):
    kind=outcome();n,d,_=OUTCOMES[kind]
    a=aggregate(subset(table('app_annual_road_user'),years,boroughs),['borough'],['crashes',n,d]);a['injury_share']=share(a[n],a[d])
    sort=st.radio('Order boroughs by',['Collision count','Injury percentage'],horizontal=True,key='filter_borough_order')
    known=a[a.borough!='UNKNOWN'].sort_values('crashes' if sort=='Collision count' else 'injury_share',ascending=False).copy()
    known['borough']=known.borough.str.title()
    if not known.empty:
        paired_bars(known,'borough','crashes','injury_share','Reported collisions','Percentage involving selected injuries',n,d,'explore_borough')
    else:st.info('No named boroughs are selected.')
    unknown=a[a.borough=='UNKNOWN']
    if not unknown.empty:
        r=unknown.iloc[0];st.write(f'Unknown borough: {int(r.crashes):,} collisions ({100*r.crashes/a.crashes.sum():.2f}% of the selected records). This reporting category is excluded from the named-borough charts, but included in the table below.')
    st.write(outcome_help(kind));st.dataframe(readable(a),hide_index=True);download(a,'boroughs')


def geography(years,boroughs):
    size=st.radio('Geographic detail',[500,1000,2000],index=1,horizontal=True,format_func=lambda x:{500:'500 m — local',1000:'1 km — standard',2000:'2 km — broad'}[x],key='filter_grid_size')
    kind=outcome();n,d,p=OUTCOMES[kind]
    with st.expander('Advanced geographic settings'):
        shift=st.radio('Grid placement',['Original','Half-cell offset'],key='filter_grid_shift')
        support=st.selectbox('Minimum valid injury records per cell',[50,100,200,500],index=1,key='filter_grid_support')
        st.caption('Higher minimums reduce the influence of small denominators but exclude more cells from the percentage map. A half-cell offset shifts the cell boundaries without changing the source population.')
    raw=table('app_geographic_grids');raw=raw[(raw.grid_size_m==size)&(raw.offset_m==(0 if shift=='Original' else size/2))];raw=subset(raw,years,boroughs)
    a=aggregate(raw,['grid_x','grid_y','lat_center','lon_center'],['crashes',n,d]+([p] if p else []));a['injury_share']=share(a[n],a[d]).where(a[d]>=support)
    total=subset(table('app_annual_road_user'),years,boroughs).crashes.sum()
    st.metric('Mapped collisions',f'{a.crashes.sum():,}',f'{100*a.crashes.sum()/total:.2f}% of selected records' if total else None,delta_color='off')
    if a.empty:st.info('No mapped records for this selection.');return
    modes={'All reported collisions':'crashes','Collisions involving selected injuries':n}
    if p:modes['Number of people injured']=p
    mode=st.selectbox('Count map measurement',list(modes),key='filter_geo_count')
    field=modes[mode]; label=mode
    if field==n:label='Collisions involving '+outcome_label(kind)
    if p and field==p and kind!='Overall':label=kind+'s injured'
    supported=a.dropna(subset=['injury_share']);c1,c2=st.columns(2)
    with c1:map_cells(a,field,label,'Blues' if field=='crashes' else 'Oranges',n,d,size,'explore_geo_count')
    with c2:
        if not supported.empty:map_cells(supported,'injury_share','Percentage involving '+outcome_label(kind),'Oranges',n,d,size,'explore_geo_share')
        else:st.info('No cells meet the selected minimum number of valid injury records.')
    st.caption('The all-collision count is unchanged by road-user selection. Select a different count measurement to examine the selected injuries. Color scales reflect the displayed measurement and selection.')
    if not supported.empty:
        fig=px.scatter(supported,x='crashes',y='injury_share',labels={'crashes':'All reported collisions','injury_share':'Injury share (%)',n:'Selected injury collisions',d:'Valid injury records'},hover_data=[n,d],color_discrete_sequence=[BLUE]);show(fig,'explore_geo_scatter')
        corr=supported.crashes.corr(supported.injury_share,method='spearman') if len(supported)>1 and supported.crashes.nunique()>1 and supported.injury_share.nunique()>1 else float('nan')
        if pd.notna(corr):st.write(f'Spearman rank correlation: {corr:.3f} across {len(supported):,} supported cells. Values near zero indicate little agreement between rankings; values closer to 1 or −1 indicate stronger agreement or opposite rankings, respectively.')
        else:st.info('Rank correlation is undefined when fewer than two cells are supported or one measurement is constant.')
    st.write('Grid cells are not exact crash locations or official neighborhood boundaries. Counts and injury percentages do not establish risk per trip. '+outcome_help(kind))
    coverage=subset(table('app_geographic_coverage'),years,boroughs)
    coverage['coordinate_status']=coverage.valid_coord.gt(0).map({True:'Usable',False:'Unusable'})
    coverage=aggregate(coverage,['coordinate_status'],['crashes',n,d]);coverage['injury_share']=share(coverage[n],coverage[d])
    with st.expander('Coverage of selected records'):
        st.dataframe(readable(coverage),hide_index=True);st.caption('Coverage uses disjoint coordinate-status groups and the selected injury outcome.')
    download(a,'geographic_cells',label='Download selected geographic cells (CSV)')


def factors(years,boroughs):
    metric=st.selectbox('Rank contributing factors by',['Frequency','Overall injury share','Fatal collision share','Pedestrian injury share','Cyclist injury share','Motorist injury share'],key='filter_factor_metric')
    if metric in ['Frequency','Overall injury share','Fatal collision share']:
        a=aggregate(subset(table('app_factors_by_year_borough'),years,boroughs),['factor'],['crashes','injury_crashes','valid_injury','fatal_crashes','valid_fatal']);n,d=('fatal_crashes','valid_fatal') if metric=='Fatal collision share' else ('injury_crashes','valid_injury')
    else:
        n,d,_=OUTCOMES[metric.split()[0]];a=aggregate(subset(table('app_factor_road_user'),years,boroughs),['factor'],['crashes',n,d])
    a['share']=share(a[n],a[d]);field='crashes' if metric=='Frequency' else 'share'
    count=st.radio('Number of factors',[5,10,15],index=2,horizontal=True,key='filter_factor_number')
    shown=a if field=='crashes' else a[a[d]>=100];shown=shown.nlargest(count,field).copy();shown['factor']=shown.factor.str.title()
    compare=st.checkbox('Compare counts and percentages for the same factors',value=True,key='filter_factor_compare')
    if shown.empty:st.info('No factors meet the selected ranking requirements.')
    elif compare:
        plotted=shown.copy();plotted['share']=plotted['share'].where(plotted[d]>=100)
        paired_bars(plotted,'factor','crashes','share','Associated collisions','Fatal collision share (%)' if metric=='Fatal collision share' else 'Injury share (%)',n,d,'explore_factors_pair')
    else:
        fig=px.bar(shown.sort_values(field),x=field,y='factor',orientation='h',hover_data=['crashes',n,d],labels={field:metric+' (%)' if field=='share' else 'Associated collisions','factor':'Recorded factor',n:'Outcome collisions',d:'Valid outcome records'},color_discrete_sequence=[BLUE if field=='crashes' else ORANGE],height=max(300,35*len(shown)+100));show(fig,'explore_factors_rank')
    st.caption(f'Top {len(shown)} factors ranked by {metric.lower()}. Factor categories overlap; percentages with fewer than 100 valid records are omitted. Recorded associations do not establish causation.')
    download(shown,'factor_ranking',label='Download displayed factor ranking (CSV)');download(a,'factors',label='Download all filtered factors (CSV)')
    st.subheader('Recorded casualty outcomes')
    s=aggregate(subset(table('app_severity_by_year_borough'),years,boroughs),['year'],['severity_0','severity_1','severity_2','severity_3','people_killed','multiple_injuries'])
    choices={'Fatal collisions':'severity_0','People killed':'people_killed','Nonfatal injury collisions':'severity_1'}
    selected=st.selectbox('Casualty measurement',list(choices),key='filter_casualty')
    line(s,'year',choices[selected],selected,ORANGE,'explore_casualty')
    st.dataframe(s.rename(columns={'severity_0':'Fatal collisions','severity_1':'Nonfatal injury collisions','severity_2':'No recorded injury or death','severity_3':'Unknown outcome','people_killed':'People killed','multiple_injuries':'Multiple-injury collisions','year':'Year'}),hide_index=True)


def confusion(r):
    st.dataframe(pd.DataFrame([[int(r.tn),int(r.fp)],[int(r.fn),int(r.tp)]],index=['Actual no injury','Actual injury'],columns=['Predicted no injury','Predicted injury']),use_container_width=True)


def interpretation(r):
    c=st.columns(3);c[0].metric('ROC-AUC',f'{r.roc_auc:.3f}');c[1].metric('Recall',f'{r.recall:.2%}');c[2].metric('Precision',f'{r.precision:.2%}' if r.tp+r.fp else 'Not defined')
    st.write(f'The model identifies {r.recall:.2%} of actual injury-involving collisions (recall). '+(f'Of the collisions it flags as involving injury, {r.precision:.2%} actually did (precision).' if r.tp+r.fp else 'It flags no collisions as injury-involving, so precision is undefined; the exported evaluation uses zero for this case.'))
    st.caption('ROC-AUC measures ranking discrimination; 0.5 is chance-level ranking, not 50% accuracy.')
    confusion(r)


def models():
    st.button('Reset model controls',on_click=reset_filters,key='reset_model')
    group=st.radio('Experiment',['Full-data feature experiments','Matched-training algorithms','Original logistic specification'],key='filter_model_group')
    if group=='Original logistic specification':
        a=evidence('model_metrics'); model=st.selectbox('Model',a.model.tolist(),index=2,key='filter_original_model');r=a[a.model==model].iloc[0]
        st.write('Original model specification: full 2017–2023 training population; pooled 2024–2025 evaluation only. Feature representations differ from the newer specifications.')
        interpretation(r);st.caption(f'{r.train_n:,} training records · {r.test_n:,} evaluation records')
        st.dataframe(readable(a[['model','roc_auc','average_precision','accuracy','balanced_accuracy','precision','recall','f1','brier']]),hide_index=True);return
    mode=st.radio('Evaluation view',['Fixed and development-selected thresholds','Explore other thresholds'],horizontal=True,key='filter_model_mode')
    names=FULL_MODELS if group=='Full-data feature experiments' else MATCHED_MODELS
    model=st.selectbox('Model',names,index=len(names)-1,format_func=lambda x:MODEL_NAMES[x],key='filter_model_name')
    a=evidence('extended_model_metrics')
    if mode=='Fixed and development-selected thresholds':
        period=st.selectbox('Evaluation period',['2024–2025','2024','2025'],key='filter_eval_period')
        rule=st.radio('Decision threshold',['fixed_0.50','development_balanced_accuracy'],format_func=lambda x:'Default (0.500)' if x=='fixed_0.50' else 'Development-selected',key='filter_eval_rule')
        a=a[(a.year.astype(str)==period)&(a.threshold_rule==rule)&a.model.isin(names)]
        r=a[a.model==model].iloc[0];interpretation(r)
        st.write(f'Threshold: {r.threshold:.3f} · {r.train_n:,} training records · {r.eval_n:,} evaluation records. Development-selected cutoffs were chosen on earlier years, not these evaluation records.')
        display=a[['model','roc_auc','average_precision','accuracy','balanced_accuracy','precision','recall','f1','brier']].copy();display['model']=display.model.map(MODEL_NAMES)
        st.dataframe(readable(display),hide_index=True)
    else:
        st.write('This view always uses pooled 2024–2025 evaluation records. Moving the slider explores precomputed results and does not train or validate a new model.')
        t=evidence('model_threshold_sensitivity');t=t[t.model==model].sort_values('threshold')
        threshold=st.select_slider('Probability threshold',options=t.threshold.tolist(),value=.5,key='filter_threshold_slider');r=t[t.threshold==threshold].iloc[0]
        c=st.columns(3);c[0].metric('Recall',f'{r.recall:.2%}');c[1].metric('Precision',f'{r.precision:.2%}' if r.tp+r.fp else 'Not defined');c[2].metric('Balanced accuracy',f'{r.balanced_accuracy:.2%}')
        confusion(r)
        st.write(f'About {r.recall*100:.0f} out of every 100 actual injury-involving collisions are identified at this cutoff. Lower cutoffs generally identify more injury cases but can increase false alarms.')
        plot=t.rename(columns={'precision':'Precision','recall':'Recall','balanced_accuracy':'Balanced accuracy'});fig=px.line(plot,x='threshold',y=['Precision','Recall','Balanced accuracy'],labels={'value':'Metric','variable':'Measure','threshold':'Probability threshold'});fig.update_yaxes(tickformat='.0%',range=[0,1]);fig.add_vline(x=threshold,line_dash='dot');show(fig,'explore_threshold')
    with st.expander('How to interpret model metrics'):
        st.write('Accuracy is the fraction of correct classifications. Balanced accuracy averages recall across both classes. F1 combines precision and recall. Average precision summarizes the precision-recall curve. Brier score measures squared probability error (lower is better).')
    st.caption('Compare algorithms within the matched-training group. All models classify recorded past collisions; they do not establish prospective travel risk or causal effects.')


def dashboard_changed():
    st.query_params['dashboard']=st.session_state['explore_dashboard']


def render():
    st.header('Explore it yourself')
    st.write('Choose a dashboard to compare measurements. Percentages are recalculated from selected collision counts and valid outcome records, not averaged across groups.')
    view=st.query_params.get('dashboard','annual')
    if view not in SLUGS:view='annual'
    if st.session_state.get('explore_dashboard')!=view:st.session_state['explore_dashboard']=view
    slug=st.selectbox('Dashboard',SLUGS,format_func=lambda x:VIEWS[SLUGS.index(x)],key='explore_dashboard',on_change=dashboard_changed)
    if slug=='models':models();return
    years,boroughs=filters();[trend,temporal,borough,geography,factors][SLUGS.index(slug)](years,boroughs)
