from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.data import ROOT, BOROUGHS, read_data, verify, share, subset, aggregate, time_grid, geo_grid, hour_label
from src import charts as ch

st.set_page_config(page_title='NYC Collision Data Story', page_icon='🚦', layout='wide')

@st.cache_data(show_spinner=False)
def load():
    errors=verify()
    if errors:
        raise ValueError('Output integrity check failed: '+', '.join(errors))
    return read_data()

try:
    d=load()
except (OSError, ValueError, KeyError) as e:
    st.error(f'Unable to load research outputs: {e}')
    st.stop()

facts=d['facts']
years=tuple(facts['study_period'])
support=facts['min_supported_injury_denominator']
all_boroughs=BOROUGHS+['UNKNOWN']


def chart(fig):
    if fig is None:
        st.info('No cells meet the selected criteria.')
    else:
        st.plotly_chart(fig,use_container_width=True,config={'displaylogo':False,'scrollZoom':False})


def metrics(a):
    s=a.sum(numeric_only=True)
    cols=st.columns(4)
    cols[0].metric('Reported crashes',f'{s.crashes:,.0f}')
    cols[1].metric('Injury-involving crashes',f'{s.injury_crashes:,.0f}')
    cols[2].metric('Injury-involving share',f'{share(s.injury_crashes,s.valid_injury):.2f}%' if s.valid_injury else 'Not available')
    cols[3].metric('Coordinate coverage',f'{share(s.valid_coord,s.crashes):.2f}%' if s.crashes else 'Not available')
    st.caption(f'{s.valid_injury:,.0f} valid overall injury counts; {s.crashes-s.known_borough:,.0f} crashes with no recognized borough.')


def paired(a,func):
    c1,c2=st.columns(2)
    with c1: chart(func(a,'crashes'))
    with c2: chart(func(a,'injury_pct'))


def time_view(t):
    c1,c2=st.columns(2)
    with c1: chart(ch.heat(t,'average',support))
    with c2: chart(ch.heat(t,'injury_pct',support))
    if t.crashes.sum():
        f=t.loc[t.average.idxmax()]
        valid=t.loc[t.valid_injury.ge(support)&t.injury_pct.notna()]
        if not valid.empty:
            p=valid.loc[valid.injury_pct.idxmax()]
            st.write(f'**Highest frequency:** {hour_label(f)} ({f.average:.2f} crashes per occurrence; {f.injury_pct:.2f}% involved injury). **Highest supported injury share:** {hour_label(p)} ({p.injury_pct:.2f}% of {p.valid_injury:,} valid records; {p.average:.2f} crashes per occurrence).')
    st.caption(f'Frequency uses calendar weekday occurrences. Injury share uses valid injury counts; cells below {support} valid records are blank in the share heatmap. Neither is per-traveler risk.')


def factor_view(frame,coverage,metric='crashes',limit=10):
    a=aggregate(frame,['factor'])
    a=a.loc[a.valid_injury.ge(support)] if metric=='injury_pct' else a.loc[a.valid_fatal.ge(support)] if metric=='fatal_pct' else a
    a=a.loc[a[metric].notna()].nlargest(limit,metric)
    if a.empty: st.info('No recorded factors meet the selected criteria.')
    else: chart(ch.factor_chart(a,metric))
    c=aggregate(coverage,['factor_status'])
    if not c.empty:
        st.dataframe(c[['factor_status','crashes','injury_pct']].rename(columns={'factor_status':'Factor recording status','crashes':'Crashes','injury_pct':'Injury share (%)'}),hide_index=True,use_container_width=True)
    st.caption('Each distinct recorded factor counts at most once per crash. A crash may have several factors, so factor counts cannot be added to obtain a citywide total. Unspecified and missing labels are tracked separately. Associations are not proven causes.')
    if metric!='crashes': st.caption(f'Rankings require at least {support} valid outcome records for the selected measure.')


def severity_view(frame):
    a=aggregate(frame,['year'])
    if a.empty: return
    totals=a.sum(numeric_only=True)
    c=st.columns(3)
    c[0].metric('Fatal collisions',f'{totals.fatal_crashes:,.0f}')
    c[1].metric('People killed',f'{totals.people_killed:,.0f}')
    c[2].metric('Multiple-injury crashes',f'{totals.multiple_injuries:,.0f}')
    chart(ch.severity(a))
    chart(ch.style(px.line(a,x='year',y='fatal_crashes',markers=True,color_discrete_sequence=['#773d3d'],labels={'year':'Year','fatal_crashes':'Fatal collisions'},title='Fatal collisions by year')))
    st.caption(f'Fatal collisions take precedence over nonfatal injuries in the outcome classification; {totals.severity_3:,.0f} crashes have unknown casualty outcome. These are recorded outcomes, not clinical injury severity grades. The main injury share counts injuries independently of fatalities.')


def maps(frame,coverage,comparison='injury_pct'):
    a=geo_grid(frame)
    s=coverage.sum(numeric_only=True)
    st.caption(f'{s.valid_coord:,.0f} of {s.crashes:,.0f} selected crashes passed the coordinate screen ({share(s.valid_coord,s.crashes):.2f}%).')
    if a.empty: st.info('No mappable crashes in this selection.'); return
    c1,c2=st.columns(2)
    label,den={'injury_pct':('Injury-involving share (%)','valid_injury'),'road_user_pct':('Pedestrian or cyclist injury share (%)','valid_road_user'),'road_user_crashes':('Pedestrian or cyclist injury crashes',None),'pedestrian_crashes':('Pedestrian injury crashes',None),'cyclist_crashes':('Cyclist injury crashes',None)}[comparison]
    with c1: chart(ch.map_chart(a,'crashes','All reported crashes'))
    with c2: chart(ch.map_chart(a,comparison,label,den,support))
    eligible=a.loc[a[den].ge(support)] if den else a
    eligible=eligible.loc[eligible[comparison].notna()]
    if not eligible.empty:
        hi=a.loc[a.crashes.idxmax()]; other=eligible.loc[eligible[comparison].idxmax()]
        st.write(f'**Highest-volume cell:** ({hi.lat_cell:.2f}, {hi.lon_cell:.2f}), {hi.crashes:,.0f} crashes. **Highest displayed {label.lower()}:** ({other.lat_cell:.2f}, {other.lon_cell:.2f}), {other[comparison]:,.2f}' + ('%.' if den else ' crashes.'))
        fields=['lat_cell','lon_cell','crashes']+([den] if den else [])+[comparison]
        with st.expander('Top 10 cells for selected comparison'):
            st.dataframe(eligible.nlargest(10,comparison)[fields],hide_index=True,use_container_width=True)
    st.caption('Points represent rounded 0.01° grid cells, not intersections. Coordinate bounds are a rectangular plausibility screen, not official borough boundaries. Percentages compare outcomes among reported crashes in cells, not exposure-adjusted risk. '+(f'At least {support} valid records are required for a share; low-support cells are excluded from that map.' if den else 'Pedestrian and cyclist categories overlap; the combined category counts each collision once.'))


def models(details=False):
    m=d['model_metrics'].copy()
    m['label']=['Training prevalence baseline','Context only','Context + factors + vehicles']
    st.write(f'Trained on {int(m.train_n.iloc[0]):,} labeled crashes from 2017–2023; tested on {int(m.test_n.iloc[0]):,} from 2024–2025. Injury and fatality outcome counts were not used as predictors.')
    c1,c2=st.columns(2)
    with c1:
        f=px.bar(m,x='label',y='roc_auc',color='label',text_auto='.3f',labels={'label':'','roc_auc':'ROC-AUC'},color_discrete_sequence=[ch.GRAY,ch.BLUE,ch.ORANGE],title='Ability to distinguish injury involvement')
        f.update_layout(showlegend=False); f.update_yaxes(range=[0,1]); f.add_hline(y=.5,line_dash='dash',line_color=ch.GRAY); chart(ch.style(f))
    with c2:
        f=px.bar(m,x='label',y='recall',color='label',text_auto='.1%',labels={'label':'','recall':'Injury recall'},color_discrete_sequence=[ch.GRAY,ch.BLUE,ch.ORANGE],title='Share of actual injury crashes identified')
        f.update_layout(showlegend=False); f.update_yaxes(range=[0,1],tickformat='.0%'); chart(ch.style(f))
    best=m.iloc[-1]
    st.write(f'Adding recorded factors and vehicle types raised ROC-AUC from {m.roc_auc.iloc[1]:.3f} to {best.roc_auc:.3f}. At the evaluated threshold, the expanded model missed {int(best.fn):,} injury crashes out of {int(best.fn+best.tp):,} ({1-best.recall:.1%}).')
    st.caption(f'Injury prevalence shifted from {best.train_prevalence:.2%} in training to {best.test_prevalence:.2%} in testing. Models are retrospective associations conditional on a reported crash, not a pre-crash risk tool. ROC-AUC measures ranking ability, not accuracy.')
    if details:
        st.subheader('Model evaluation (fixed full study)')
        st.dataframe(m[['label','roc_auc','average_precision','accuracy','balanced_accuracy','precision','recall','f1','brier','log_loss']],hide_index=True,use_container_width=True)
        choice=st.selectbox('Confusion matrix model',list(m.label),index=2)
        r=m.loc[m.label.eq(choice)].iloc[0]
        f=go.Figure(go.Heatmap(z=[[r.tn,r.fp],[r.fn,r.tp]],x=['Predicted no injury','Predicted injury'],y=['Actual no injury','Actual injury'],colorscale='Blues',text=[[f'{r.tn:,}',f'{r.fp:,}'],[f'{r.fn:,}',f'{r.tp:,}']],texttemplate='%{text}',showscale=False))
        f.update_yaxes(autorange='reversed'); chart(ch.style(f,320))
        cal=d['model_calibration']; f=px.line(cal,x='predicted',y='observed',color='model',markers=True,labels={'predicted':'Mean predicted probability','observed':'Observed injury fraction'},title='Calibration on held-out years'); f.add_shape(type='line',x0=0,y0=0,x1=1,y1=1,line=dict(dash='dash',color=ch.GRAY)); f.update_xaxes(range=[0,1]); f.update_yaxes(range=[0,1]); chart(ch.style(f,400))
        st.subheader('Feature associations')
        co=d['model_coefficients']; name=st.selectbox('Coefficient model',co.model.unique(),index=len(co.model.unique())-1); co=co.loc[co.model.eq(name)&co.train_n.ge(support)].copy()
        feature=st.selectbox('Feature',sorted(co.feature.unique())); co=co.loc[co.feature.eq(feature)].copy()
        st.caption('Odds ratios are relative to the listed training reference category, holding the other encoded features fixed. They are descriptive model associations, not causal effects or absolute probabilities. Categories shown have at least 100 training records.')
        st.dataframe(co[['category','reference','train_n','odds_ratio']].sort_values('odds_ratio',ascending=False),hide_index=True,use_container_width=True)


def story():
    a=aggregate(d['annual'],['year']).sort_values('year'); b=aggregate(d['annual'].loc[d['annual'].borough.isin(BOROUGHS)],['borough']); t=time_grid(d['hourly'],d['calendar'],years)
    st.caption('GUIDED STORY  ·  FULL STUDY PERIOD  ·  2017–2025')
    st.header('When crashes fall, does injury involvement fall too?')
    st.write('Imagine choosing between two travel periods: one has more reported crashes, but the other has a higher share involving injury. Which number answers your question? This story compares both, using all eligible NYPD collision records from nine complete years.')
    metrics(d['annual'])
    st.caption('A crash involving several injured people counts once toward injury involvement. The denominator is crashes with a valid overall injury count, not trips or travelers.')
    st.divider(); st.header('1 · Fewer reported crashes, a higher injury share')
    paired(a,ch.annual)
    first,last=a.iloc[0],a.iloc[-1]
    st.write(f'The largest annual count was {int(facts["peak_count_year"]["year"])} ({facts["peak_count_year"]["crashes"]:,.0f}); the highest injury share was {int(facts["peak_share_year"]["year"])} ({facts["peak_share_year"]["injury_pct"]:.2f}%). From 2017 to 2025, total recorded crashes fell {1-last.crashes/first.crashes:.1%}, while injury share rose {last.injury_pct-first.injury_pct:.2f} percentage points.')
    st.header('2 · What changed inside the total?')
    chart(ch.composition(a)); decline=first.crashes-last.crashes; non=first.no_injury_crashes-last.no_injury_crashes; inj=first.injury_crashes-last.injury_crashes
    st.write(f'Crashes without recorded injury declined by **{non:,.0f}**, compared with **{inj:,.0f}** fewer injury-involving crashes. Non-injury crashes account for {non/decline:.1%} of the net decline. The share rose because the denominator shrank faster than the injury count; this arithmetic does not identify the cause of the decline.')
    st.header('3 · Borough rankings tell two stories')
    paired(b,ch.borough)
    st.write(f'Brooklyn leads both measures among recognized boroughs. But Queens ranks ahead of the Bronx in counts, while the Bronx has a larger injury share. About {facts["unknown_borough_pct"]:.2f}% of records lack a recognized borough; they remain in citywide totals but not in these rankings.')
    known=aggregate(d['annual'].assign(status=np.where(d['annual'].borough.eq('UNKNOWN'),'Unknown borough','Known borough')),['year','status'])
    chart(ch.style(px.line(known,x='year',y='injury_pct',color='status',markers=True,color_discrete_sequence=[ch.BLUE,ch.GRAY],labels={'year':'Year','injury_pct':'Injury share (%)','status':'Borough recording'},title='Known versus unknown borough records')))
    st.header('4 · The busiest hour is not the highest injury-share hour')
    time_view(t)
    st.header('5 · Recorded contributing factors and casualty outcomes')
    st.write(f'{facts["identified_factor_crashes"]:,} crashes had an identified contributing factor. Frequency alone cannot tell us how often injuries occur within each factor category.')
    c1,c2=st.columns(2)
    f=aggregate(d['factors'],['factor'])
    with c1: chart(ch.factor_chart(f.nlargest(8,'crashes'),'crashes'))
    with c2: chart(ch.factor_chart(f.loc[f.valid_injury.ge(support)].nlargest(8,'injury_pct'),'injury_pct'))
    st.caption('Top eight by each measure; injury-share rankings require at least 100 valid injury records. Factors overlap and may reflect retrospective reporting rather than verified causes.')
    severity_view(d['severity'])
    st.header('6 · What can classification add?')
    models()
    st.header('7 · Where do counts and shares diverge?')
    maps(d['geo'],d['coverage'])
    st.write(f'The most concentrated pedestrian-or-cyclist injury cell contains {facts["top_combined_map_cell"]["crash_count"]:,.0f} such crashes. That is a count, not a measure of danger. Use the exploration view to compare road-user injury outcomes and geographic coverage.')
    st.divider(); st.header('The takeaway')
    st.write('**Reported crash frequency and injury involvement are different measurements.** They can agree, as in the Brooklyn comparison, or diverge, as in the annual and hourly comparisons. We can identify places and times for further investigation, but cannot infer individual travel risk without traffic, walking and cycling exposure data.')
    st.info('Continue with Explore It Yourself in the sidebar to test the same comparisons for your own borough and years.')


def explore():
    st.header('Explore It Yourself')
    st.write('Select a time period and borough coverage. All descriptive views below recalculate from original counts; the model evaluation remains fixed to its original held-out years.')
    with st.sidebar:
        if st.button('Reset exploration filters'):
            for k in ['year_filter','scope_filter','borough_filter','factor_metric','factor_limit','map_metric']:
                st.session_state.pop(k,None)
        yr=st.slider('Year range',years[0],years[1],years,key='year_filter')
        scope=st.radio('Borough coverage',['All records','Five known boroughs','Select boroughs','Unknown borough only'],key='scope_filter')
        allowed=all_boroughs if scope=='All records' else BOROUGHS if scope=='Five known boroughs' else ['UNKNOWN'] if scope=='Unknown borough only' else st.multiselect('Boroughs',BOROUGHS,default=['BROOKLYN'],key='borough_filter')
    if not allowed: st.info('Select at least one borough.'); return
    a=subset(d['annual'],yr,allowed)
    if a.empty: st.info('No crashes match these filters.'); return
    st.caption(f'{yr[0]}–{yr[1]} · {scope}' + (': '+', '.join(allowed).title() if scope=='Select boroughs' else ''))
    metrics(a)
    tabs=st.tabs(['Annual & borough','Weekday & hour','Factors & outcomes','Geography','Model evaluation'])
    with tabs[0]:
        yearly=aggregate(a,['year']); paired(yearly,ch.annual); chart(ch.composition(yearly))
        b=aggregate(a.loc[a.borough.isin(BOROUGHS)],['borough'])
        if not b.empty:
            paired(b,ch.borough)
            trends=aggregate(a.loc[a.borough.isin(BOROUGHS)],['year','borough']); chart(ch.style(px.line(trends,x='year',y='injury_pct',color='borough',markers=True,labels={'year':'Year','injury_pct':'Injury share (%)','borough':'Borough'},title='Borough injury share over time')))
        else: st.info('No recognized boroughs in this selection; borough rankings are unavailable.')
        st.download_button('Download filtered annual summary',yearly.to_csv(index=False).encode('utf-8'),'selected_annual.csv','text/csv')
    with tabs[1]:
        t=time_grid(subset(d['hourly'],yr,allowed),d['calendar'],yr); time_view(t)
        st.download_button('Download filtered weekday/hour summary',t.to_csv(index=False).encode('utf-8'),'selected_hours.csv','text/csv')
    with tabs[2]:
        measure=st.radio('Rank factors by',['Reported crashes','Injury share','Fatal collision share'],horizontal=True,key='factor_metric'); limit=st.slider('Number of factors',5,20,10,key='factor_limit'); factor_view(subset(d['factors'],yr,allowed),subset(d['factor_coverage'],yr,allowed),{'Reported crashes':'crashes','Injury share':'injury_pct','Fatal collision share':'fatal_pct'}[measure],limit)
        severity_view(subset(d['severity'],yr,allowed))
    with tabs[3]:
        m=st.selectbox('Compare collision volume against',['Injury-involving share','Pedestrian or cyclist injury share','Pedestrian or cyclist injury count','Pedestrian injury count','Cyclist injury count'],key='map_metric'); maps(subset(d['geo'],yr,allowed),subset(d['coverage'],yr,allowed),dict(zip(['Injury-involving share','Pedestrian or cyclist injury share','Pedestrian or cyclist injury count','Pedestrian injury count','Cyclist injury count'],['injury_pct','road_user_pct','road_user_crashes','pedestrian_crashes','cyclist_crashes']))[m]); st.download_button('Download selected map cell summary',geo_grid(subset(d['geo'],yr,allowed)).to_csv(index=False).encode('utf-8'),'selected_map_cells.csv','text/csv')
    with tabs[4]:
        st.info('Full-study model evaluation. Year and borough filters do not retrain or change the held-out model results.'); models(True)


def methods():
    st.header('Data & Methods')
    st.markdown('[NYPD Motor Vehicle Collisions–Crashes (NYC Open Data)]('+facts['source_url']+')')
    st.write(f'{facts["source_rows"]:,} source rows were read; {facts["retained_crashes"]:,} eligible 2017–2025 collisions remained. No sampling was applied. Eighteen selected fields were read from the 29-column snapshot. Duplicate nonmissing IDs were checked; invalid times or coordinates only affect their respective comparisons.')
    st.latex(r'\mathrm{Injury\ share}=100\times\frac{\mathrm{crashes\ with\ at\ least\ one\ injury}}{\mathrm{crashes\ with\ valid\ injury\ counts}}')
    st.subheader('Data quality'); st.dataframe(d['data_quality'],hide_index=True,use_container_width=True)
    st.write('Missing borough information is retained in citywide comparisons; invalid overall injury counts are excluded from injury-share denominators. Subgroup disagreements and unusually high counts are flagged rather than silently discarded. Recorded injury and death counts do not indicate clinical severity.')
    st.subheader('Geographic coverage and interpretation'); st.write('Coordinates are screened using 40.49–40.92° latitude and −74.27–−73.68° longitude, then rounded to 0.01° cells. Shares require 100 valid records for ranking/display. These thresholds are descriptive support rules, not statistical significance tests.')
    st.subheader('Validation and provenance'); st.success(f'{facts["validation_checks_passed"]} notebook checks passed; all {len(d["manifest"]["files"])} manifest-listed output files match their recorded SHA-256 hashes.')
    st.dataframe(d['validation_checks'],hide_index=True,use_container_width=True)
    with st.expander('Source snapshot and run settings'): st.json({k:v for k,v in d['manifest'].items() if k!='files'})
    with st.expander('Comparison with intermediate results'): st.dataframe(d['intermediate_report_comparison'],hide_index=True,use_container_width=True)
    st.subheader('Limitations'); st.write('Police-reported collisions exclude some incidents. Reporting practices and traffic composition may change over time. No exposure denominators are available; counts and shares cannot establish individual risk or causal effects. Recorded factors and vehicle labels are retrospective, and classification performance changes across years.')
    st.download_button('Download original validation manifest',(ROOT/'RUN_COMPLETE.json').read_bytes(),'RUN_COMPLETE.json','application/json')

st.title('New York City Collision Data Story')
st.caption('Crash Frequency and Injury Involvement in New York City, 2017–2025 · Brandon Imhof · CS7510')
page=st.sidebar.radio('Navigate',['The Story','Explore It Yourself','Data & Methods'])
if page=='The Story': story()
elif page=='Explore It Yourself': explore()
else: methods()
st.divider()
st.caption('Source: NYPD Motor Vehicle Collisions–Crashes, NYC Open Data. All charts are derived from the saved research outputs; descriptive measures are not exposure-adjusted risk.')
