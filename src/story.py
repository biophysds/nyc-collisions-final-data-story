import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from .data import evidence, figure, manifest, readable, OUTCOMES
from .charts import line, paired_bars, heat, map_cells, show, BLUE, ORANGE, GRAY

CHAPTERS = ['Introduction','Understanding the data','Annual trends','Behind the numbers','Time of week','Borough comparisons','Geographic patterns','Collision characteristics','Modeling','Conclusions']
SLUGS = ['introduction','data','annual','composition','time','boroughs','geography','characteristics','modeling','conclusions']
QUESTIONS = [
    'How did collision counts and injury percentages change from 2017 to 2025?',
    'Do collision counts and injury percentages rank times and boroughs similarly?',
    'Where are pedestrian and cyclist injuries concentrated?',
    'Which recorded collision characteristics are associated with injury involvement?',
    'How effectively can models distinguish collisions involving injuries?',
]
MODEL_NAMES = {'Expanded prevalence baseline':'Baseline model','Logistic: Context':'Borough and time',
    'Logistic: Context + factors':'Borough, time and factors','Logistic: Context + vehicles':'Borough, time and vehicles',
    'Logistic: All recorded characteristics':'All selected predictor groups','Matched logistic':'Logistic regression',
    'Random forest':'Random forest','Gradient boosting':'Gradient boosting'}
FULL_MODELS = list(MODEL_NAMES)[:5]
MATCHED_MODELS = list(MODEL_NAMES)[5:]


def more(title,*names):
    with st.expander(title):
        for name in names:
            figure(name)


def explore_link(view):
    st.link_button('Explore this topic',f'https://nyc-collisions-final-data-story-rifxc2w5zrsq3733dattkg.streamlit.app/?chapter=explore&dashboard={view}')


def model_chart(frame, names, key):
    a=frame.set_index('model').loc[names].reset_index()
    fig=go.Figure(go.Bar(x=a.roc_auc,y=a.model.map(MODEL_NAMES),orientation='h',
        marker_color=BLUE,text=[f'{v:.3f}' for v in a.roc_auc],textposition='outside',
        hovertemplate='%{y}<br>ROC-AUC: %{x:.3f}<extra></extra>'))
    fig.update_xaxes(range=[0,1],title='ROC-AUC (0.5 = chance-level ranking)')
    fig.add_vline(x=.5,line_dash='dot',line_color=GRAY)
    fig.update_yaxes(autorange='reversed')
    fig.update_layout(height=320)
    show(fig,key)


def composition(a):
    st.write('Choose two years to compare the number of collisions involving injuries and those without recorded injuries. The percentage can rise even if the number of injury-involving collisions falls.')
    c1,c2=st.columns(2)
    years=a.year.astype(int).tolist()
    start=c1.selectbox('First year',years,index=0,key='composition_first')
    end=c2.selectbox('Second year',years,index=len(years)-1,key='composition_second')
    d=a.set_index('year').loc[[start,end]].reset_index()
    labels=['First: '+str(start),'Second: '+str(end)]
    fig=go.Figure()
    for field,label,color in [('no_injury_crashes','Without recorded injury',BLUE),('injury_crashes','Involving injury',ORANGE)]:
        fig.add_bar(y=labels,x=d[field],name=label,orientation='h',marker_color=color,
            text=[f'{v:,}' for v in d[field]],textposition='auto',hovertemplate='%{y}<br>'+label+': %{x:,}<extra></extra>')
    fig.update_layout(barmode='stack',height=280,xaxis_title='Collisions with valid injury counts',legend=dict(orientation='h',y=1.16))
    fig.update_yaxes(autorange='reversed')
    show(fig,'story_composition')
    st.dataframe(pd.DataFrame({'Year':d.year,'Injury collisions':d.injury_crashes,'Valid injury records':d.valid_injury,
                              'Injury share (%)':d.injury_pct.round(2)}),hide_index=True)
    startrow,endrow=a.iloc[0],a.iloc[-1]
    decline=startrow.crashes-endrow.crashes
    non=startrow.no_injury_crashes-endrow.no_injury_crashes
    st.write(f'Across the full study period, approximately {100*non/decline:.0f}% of the overall decline came from collisions without recorded injuries. Their counts fell by {100*(1-endrow.no_injury_crashes/startrow.no_injury_crashes):.2f}%, compared with {100*(1-endrow.injury_crashes/startrow.injury_crashes):.2f}% for injury-involving collisions. This explains the increase in injury share mathematically, not the underlying causes of the decline.')
    with st.expander('Compare relative changes over all nine years'):
        figure('12_indexed_annual')
        st.write('Each series starts at 100 in 2017. The index compares relative changes rather than injury percentages.')
    with st.expander('Could changes in the composition of records explain the trend?'):
        s=evidence('composition_standardization')
        fig=px.line(s,x='year',y=['observed_supported_pct','standardized_pct'],markers=True,
                    color_discrete_sequence=[ORANGE,BLUE],labels={'value':'Injury share (%)','year':'Year','variable':'Measurement'})
        for trace,label in zip(fig.data,['Observed (supported groups)','Standardized']):trace.name=label
        fig.update_yaxes(rangemode='tozero')
        show(fig,'story_standardization')
        st.write(f'Recalculating the percentages using a fixed 2017–2019 distribution of recorded boroughs and weekday/weekend categories produces a similar increase. The largest difference from the observed supported-group percentages is {(s.standardized_pct-s.observed_supported_pct).abs().max():.2f} percentage points. These measured composition changes alone do not explain the increase.')
        figure('14_coverage_and_composition')


def render(i):
    st.caption(f'Chapter {i+1} of {len(CHAPTERS)}')
    st.progress((i+1)/len(CHAPTERS))
    st.header(CHAPTERS[i])
    a=evidence('annual_summary'); start,end=a.iloc[0],a.iloc[-1]
    if i==0:
        st.subheader('Do collision counts and injury percentages reveal the same patterns across New York City?')
        st.write('Traffic collisions affect pedestrians, cyclists, motorists and everyone who travels through the city. A count of reported collisions describes how often incidents were recorded; the percentage involving injuries describes a different aspect of those incidents.')
        c=st.columns(3)
        c[0].metric('Study period','2017–2025');c[1].metric('Reported collisions',f'{a.crashes.sum():,}');c[2].metric('People injured',f'{a.people_injured.sum():,.0f}')
        st.subheader('Research questions')
        st.markdown('\n'.join(f'{j}. {q}' for j,q in enumerate(QUESTIONS,1)))
        st.write('Follow the chapters in order, or choose a topic from the sidebar. The exploration dashboards let you compare years, boroughs, road-user injuries, geographic patterns and model results.')
    elif i==1:
        st.write('The source is the NYPD Motor Vehicle Collisions–Crashes dataset, available through NYC Open Data. One row represents one reported collision, which can involve multiple people. All eligible descriptive records from nine complete calendar years are included.')
        n=a.crashes.sum(); valid=a.valid_injury.sum()
        st.table(pd.DataFrame({'Measurement':['Study period','Reported collisions','Collisions involving injuries','People injured','Records with valid injury counts','Records with usable coordinates','Records with a recognized borough'],
            'Value':['2017–2025',f'{n:,}',f'{a.injury_crashes.sum():,}',f'{a.people_injured.sum():,.0f}',f'{100*valid/n:.3f}%',f'{100*a.valid_coord.sum()/n:.2f}%',f'{100*a.known_borough.sum()/n:.2f}%']}))
        st.latex(r'\text{Injury share}=100\times\frac{\text{collisions involving injuries}}{\text{collisions with valid injury counts}}')
        st.write('A collision with two injured people counts as one collision involving injury and two people injured. Missing injury counts are not treated as zero. Records missing geographic information remain in citywide totals but cannot be used in comparisons requiring that information.')
        with st.expander('Detailed data preparation and field definitions'):
            m=manifest();st.write(f'The source snapshot contains {m["source_rows"]:,} records and {m["source_column_count"]} fields. {len(m["selected_columns"])} fields were selected; no descriptive records were randomly sampled.')
            st.dataframe(readable(evidence('data_quality')),hide_index=True)
            st.dataframe(readable(evidence('field_dictionary')),hide_index=True)
            figure('26_data_coverage')
    elif i==2:
        st.write('The two graphs have different units. Blue shows the number of reported collisions; orange shows the percentage involving at least one injury.')
        c1,c2=st.columns(2)
        with c1:line(a,'year','crashes','Reported collisions',BLUE,'story_annual_count',True)
        with c2:line(a,'year','injury_pct','Percentage involving injuries (%)',ORANGE,'story_annual_share',True)
        st.write(f'From 2017 to 2025, reported collisions declined by {100*(1-end.crashes/start.crashes):.2f}%, while the percentage involving injuries increased from {start.injury_pct:.2f}% to {end.injury_pct:.2f}%. Collision counts peaked in 2018 and injury share peaked in 2024. The largest annual decline occurred between 2019 and 2020.')
        st.write('These trends do not establish that travel became more dangerous or explain what caused the changes. How can fewer collisions produce a greater injury percentage?')
        explore_link('annual')
    elif i==3:
        composition(a)
    elif i==4:
        st.write('Each cell represents one weekday and hour. Average collision counts divide the total by the number of calendar occurrences of that weekday; percentages use collisions with valid injury counts.')
        h=evidence('weekday_hour_summary').rename(columns={'injury_pct_supported':'injury_share'})
        heat(h,'average_crashes','Average reported collisions per weekday/hour','Blues','story_time_count')
        heat(h,'injury_share','Percentage involving injuries','Oranges','story_time_share')
        f=evidence('top_frequency_hours').iloc[0];s=evidence('top_injury_share_hours').iloc[0]
        st.write(f'Friday from 4–5 p.m. had the highest average frequency, with {f.average_crashes:.2f} reported collisions during a typical Friday afternoon hour. Tuesday from 9–10 p.m. had the highest injury percentage ({s.injury_pct:.2f}%), despite averaging only {s.average_crashes:.2f} collisions. The outlined cells identify these peaks.')
        with st.expander('Do these patterns persist across individual years?'):
            st.write('The Friday afternoon frequency peak ranks among the ten highest-frequency periods in all nine years. The Tuesday evening injury-share peak ranks among the ten highest injury-share periods in six years. Injury percentage rankings require at least 100 valid injury records.')
            st.dataframe(readable(evidence('pooled_peak_annual_stability')),hide_index=True)
        more('Road-user and monthly patterns','16_road_user_heatmaps','17_monthly_patterns')
        explore_link('time')
    elif i==5:
        b=evidence('borough_summary_all'); b=b[b.borough!='UNKNOWN'].sort_values('crashes',ascending=False).copy();b['borough']=b.borough.str.title()
        paired_bars(b,'borough','crashes','injury_pct','Recorded collisions','Percentage involving injuries','injury_crashes','valid_injury','story_borough')
        st.write('Brooklyn had the highest recorded collision count and injury share among the five boroughs. Queens had more recorded collisions than the Bronx, but a lower injury share. Approximately one-third of records lack a recognized borough, limiting location-based comparisons.')
        with st.expander('Missing borough information and annual trends'):
            figure('05_borough_missingness');figure('07_borough_trends');figure('15_borough_precision')
            st.write('Wilson intervals illustrate statistical precision under an independent binomial model. They do not account for reporting bias or missing data.')
        explore_link('boroughs')
    elif i==6:
        st.write('The maps group usable coordinates into one-square-kilometer cells. Injury percentages are shown only for cells with at least 100 valid injury records; the count map includes all mapped collisions.')
        g=evidence('projected_city_grid');g=g[(g.grid_size_m==1000)&(g.offset_m==0)].copy();g['injury_share']=g.injury_pct.where(g.valid_injury>=100)
        c1,c2=st.columns(2)
        with c1:map_cells(g,'crashes','Recorded collisions','Blues','injury_crashes','valid_injury',1000,'story_geo_count')
        with c2:map_cells(g.dropna(subset=['injury_share']),'injury_share','Percentage involving injuries','Oranges','injury_crashes','valid_injury',1000,'story_geo_share')
        st.write('For communities, areas with the most reported collisions are not necessarily those where a reported collision is most likely to involve an injury. The maps do not measure injury severity or risk per trip.')
        st.subheader('Where pedestrians, cyclists and motorists were injured')
        kind=st.selectbox('Road-user group',['Pedestrian','Cyclist','Motorist'],key='story_road_user')
        n,d,p=OUTCOMES[kind];map_cells(g,p,f'{kind}s injured','Oranges',n,d,1000,'story_road_map')
        st.write('Pedestrian and cyclist injuries were concentrated in parts of Manhattan, while motorist injuries were more geographically dispersed, with prominent concentrations in parts of Brooklyn and the Bronx. These maps count people injured rather than collisions; color scales differ across road-user groups.')
        road=evidence('road_user_annual'); first,last=road.iloc[0],road.iloc[-1]
        changes=pd.DataFrame({'Measurement':['All reported collisions','Motorists injured','Pedestrians injured','Cyclists injured'],
            '2017':[first.crashes,first.motorist_injured,first.pedestrian_injured,first.cyclist_injured],
            '2025':[last.crashes,last.motorist_injured,last.pedestrian_injured,last.cyclist_injured]})
        changes['Change (%)']=100*(changes['2025']/changes['2017']-1)
        fig=px.bar(changes,x='Change (%)',y='Measurement',orientation='h',text=changes['Change (%)'].map(lambda x:f'{x:.1f}%'),color='Measurement',color_discrete_sequence=[BLUE,ORANGE,ORANGE,ORANGE]);fig.update_layout(showlegend=False,height=300);fig.update_traces(textposition='outside');fig.update_xaxes(range=[-80,0]);fig.update_yaxes(autorange='reversed');show(fig,'story_road_change')
        st.write('Between 2017 and 2025, pedestrian and cyclist injuries fell by only about 18% and 6%, respectively, compared with 26% for motorists and 63% for all reported collisions. Overall counts can obscure the outcomes of particular road-user groups.')
        with st.expander('How do geographic boundaries affect the results?'):
            s=evidence('grid_sensitivity');s=s[s.min_support==100]
            st.write(f'Spearman rank correlation compares how similarly cells rank by collision counts and injury percentages. The six tested grid configurations give weak positive correlations from {s.spearman.min():.3f} to {s.spearman.max():.3f}. Changing cell size and placement did not eliminate this distinction.')
            figure('20_grid_sensitivity');figure('21_count_share_relationship')
            st.write('The legacy grid methods each map 118,040 pedestrian-or-cyclist injury collisions, but the maximum cell count changes from 1,093 to 1,218. This illustrates how aggregation boundaries affect apparent concentrations. Cells are not individual intersections or official neighborhoods.')
            figure('06_geographic_concentrations');figure('10_geographic_comparison')
        st.caption('Approximately 92.58% of study records have usable coordinates; missing locations are not mapped.')
        explore_link('geography')
    elif i==7:
        st.write('Recorded contributing factors describe circumstances noted in collision reports. A collision may have several distinct factors, so these categories overlap.')
        f=evidence('factor_city_summary');names=['Driver Inattention/Distraction','Failure to Yield Right-of-Way','Backing Unsafely','Unsafe Speed']
        f=f.set_index(f.factor.str.casefold()).reindex([x.casefold() for x in names]).reset_index(drop=True)
        st.table(pd.DataFrame({'Recorded factor':names,'Associated collisions':f.crashes.astype(int),'Injury share (%)':f.injury_pct.round(2)}))
        st.write('Failure to yield was recorded less frequently than driver inattention or distraction, but a greater percentage of those collisions involved injuries. Recorded associations do not establish causation.')
        st.subheader('Human impact');s=evidence('severity_annual')
        line(s,'year','fatal_crashes','Fatal collisions',ORANGE,'story_fatal')
        st.write(f'{int(s.fatal_crashes.sum()):,} collisions involved at least one recorded death. Fatal collisions increased from 238 in 2019 to 287 in 2021 despite fewer reported collisions overall. The dataset records casualty counts, not clinical injury severity.')
        more('Full contributing-factor rankings','08_contributing_factors')
        with st.expander('Adjusted associations and casualty categories'):
            st.write('Regularized logistic regression estimates how recorded features relate to injury involvement while accounting for other included features. Odds ratios above one indicate higher estimated odds, not an equivalent increase in probability. These are descriptive associations.')
            figure('22_adjusted_factors');figure('13_road_user_trends');figure('09_severity')
            st.write('Repeated factor labels within a collision are counted once. Missing, unspecified and nonapplicable labels are excluded from substantive rankings. Fatal and nonfatal injury categories are mutually exclusive; multiple-injury counts may overlap them.')
        explore_link('factors')
    elif i==8:
        st.write('The models classify whether a reported collision involved at least one injury. Training uses 2017–2023 records and retrospective evaluation uses 2024–2025 records. ROC-AUC measures how well models rank injury cases above non-injury cases: 0.5 is chance-level ranking and 1 is perfect discrimination.')
        m=evidence('extended_model_metrics');m=m[(m.phase=='retrospective')&(m.threshold_rule=='fixed_0.50')]
        st.subheader('Which information helps distinguish injury involvement?');model_chart(m,FULL_MODELS,'story_full_models')
        st.write('Borough and time alone perform only slightly better than chance. Adding recorded contributing factors and vehicle characteristics improves discrimination to approximately 0.70. ROC-AUC is not classification accuracy.')
        st.subheader('Are more complex models necessarily better?');model_chart(m,MATCHED_MODELS,'story_matched_models')
        old=evidence('model_metrics');orig=old.loc[old.model.eq('Context + recorded factors and vehicles')].iloc[0]
        st.write(f'Gradient boosting leads the matched-training comparison, while the original full-training logistic regression specification achieved a ROC-AUC of {orig.roc_auc:.3f}. These experiments use different feature representations and training sizes, so they cannot isolate algorithm effects across groups. Greater complexity does not guarantee better performance.')
        st.subheader('Detecting more injury collisions means more false alarms')
        comparison=evidence('extended_model_metrics');comparison=comparison[(comparison.phase=='retrospective')&(comparison.model=='Logistic: All recorded characteristics')].set_index('threshold_rule')
        rule=st.radio('Classification threshold',['fixed_0.50','development_balanced_accuracy'],format_func=lambda x:'Default (0.500)' if x=='fixed_0.50' else f'Development-selected ({comparison.loc[x,"threshold"]:.3f})',horizontal=True,key='story_threshold')
        r=comparison.loc[rule];identified=round(100*r.recall)
        # A normalized illustration, not additional sampled observations.
        fig=go.Figure(go.Bar(x=[identified,100-identified],y=['Identified','Missed'],orientation='h',marker_color=[ORANGE,GRAY],text=[identified,100-identified],textposition='outside'))
        fig.update_layout(height=200,xaxis=dict(range=[0,110],title='Out of 100 actual injury-involving collisions'));fig.update_yaxes(autorange='reversed');show(fig,'story_recall')
        st.write(f'At this threshold, the model identifies {r.recall:.2%} of actual injury collisions. Of the collisions it flags as involving injuries, {r.precision:.2%} actually involved injury. Lowering the threshold identifies more actual cases but generates more false alarms.')
        st.caption('The cutoff was chosen using earlier development years. These models use retrospective descriptors and do not establish pre-crash prediction performance.')
        with st.expander('Detailed performance, development and calibration'):
            st.dataframe(readable(m[['model','training_scope','train_n','eval_n','roc_auc','average_precision','recall']]),hide_index=True)
            st.dataframe(readable(comparison.reset_index()[['threshold_rule','threshold','precision','recall','balanced_accuracy']]),hide_index=True)
            for name in ['25_threshold_and_stability','24_extended_model_curves','11_model_calibration']:figure(name)
            st.write('Development folds validate in 2021, 2022 and 2023. Full-training experiments use all eligible labeled training records; matched models use a capped training subset of 150,000 records per fit. All evaluation records are retained. Injury and fatality outcomes are excluded from predictors.')
        explore_link('models')
    else:
        answers=[
            'Reported collisions fell by about 63%, while injury share rose from 19.26% to 43.54%. Collisions without recorded injuries accounted for approximately 95% of the decline.',
            'The highest-frequency time period differs from the highest injury-share period. Borough and geographic comparisons likewise show that higher collision counts do not necessarily correspond to higher injury percentages.',
            'Pedestrian and cyclist injuries concentrate in parts of Manhattan. Their counts declined far less than total collision counts; motorist injuries were more geographically dispersed.',
            'Frequently recorded contributing factors do not necessarily have the highest injury percentages. For example, failure to yield has a higher injury share than driver inattention or distraction.',
            'Recorded contributing factors and vehicle characteristics improve retrospective classification over borough and time alone. Model complexity and decision thresholds affect performance and how it should be interpreted.',
        ]
        for j,(q,answer) in enumerate(zip(QUESTIONS,answers),1):
            st.markdown(f'**{j}. {q}**');st.write(answer)
        st.write('Collision frequency, injury share and the number of people injured provide different perspectives on traffic safety. These findings describe reported collisions, not individual travel risk. Estimating risk would require traffic volume, trip counts or road-user exposure; missing geography and reporting changes also limit interpretation.')
        st.link_button('Explore the research dashboards','https://nyc-collisions-final-data-story-rifxc2w5zrsq3733dattkg.streamlit.app/?chapter=explore')
        st.markdown('[NYPD Motor Vehicle Collisions–Crashes](https://data.cityofnewyork.us/d/h9gi-nx95) · [Research source](https://github.com/biophysds/nyc-collisions-final-data-story)')
