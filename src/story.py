import streamlit as st
import pandas as pd
from .data import evidence, figure, manifest
from .charts import line, ORANGE, BLUE, show
import plotly.express as px

CHAPTERS = ['Introduction','Understanding the data','Annual trends','Behind the numbers','Time of week','Borough comparisons','Geographic patterns','Collision characteristics','Modeling','Conclusions']
SLUGS = ['introduction','data','annual','composition','time','boroughs','geography','characteristics','modeling','conclusions']

def figures(*names):
    for name in names:
        figure(name)

def more(title,*names):
    with st.expander(title):
        figures(*names)

def render(i):
    st.caption(f'CHAPTER {i+1:02d} / {len(CHAPTERS)}')
    st.progress((i+1)/len(CHAPTERS))
    st.header(CHAPTERS[i])
    a=evidence('annual_summary'); start,end=a.iloc[0],a.iloc[-1]
    if i==0:
        st.subheader('Do the busiest places and times tell the whole story?')
        st.write('Traffic collisions affect pedestrians, cyclists, motorists and everyone who travels through New York City. A count of reported crashes tells us how often incidents were recorded. The percentage involving injuries describes a different aspect of those incidents. This study asks whether those two measurements agree across years, times and places.')
        c=st.columns(3);c[0].metric('Study period','2017–2025');c[1].metric('Reported collisions',f'{a.crashes.sum():,}');c[2].metric('People injured',f'{a.people_injured.sum():,.0f}')
        st.markdown('**The investigation**\n\n1. How did annual counts and injury shares change?\n2. Do the busiest hours and boroughs have the highest shares?\n3. Where do road-user injuries concentrate, and how sensitive are maps to grid choices?\n4. Which recorded characteristics are associated with injury and casualty outcomes?\n5. How well can these characteristics distinguish injury involvement in later years?')
        st.write('Follow the chapters in order or use the sidebar to revisit a topic. After the guided story, the exploration dashboards let you choose years, boroughs, road-user outcomes and spatial resolutions. You do not need to have attended a presentation to follow the investigation.')
        st.caption('Source: NYPD Motor Vehicle Collisions–Crashes, NYC Open Data. These records do not include every crash or travel exposure.')
    elif i==1:
        m=manifest();st.write(f'The source snapshot contains {m["source_rows"]:,} records and {m["source_column_count"]} fields. The analysis reads every source row, selects {len(m["selected_columns"])} fields, and retains all eligible collisions in nine complete calendar years. No descriptive records were randomly sampled.')
        st.markdown('**One row is one reported collision, not a person.** A crash with two injured people contributes one collision, one injury-involving collision and two people injured. Injury share is the percentage of crashes with valid injury counts that report at least one injury.')
        st.latex(r'\text{Injury share}=100\times\frac{\text{injury-involving crashes}}{\text{crashes with valid injury counts}}')
        st.write('Missing injury counts are not treated as zero. Missing borough labels and unusable coordinates do not remove a collision from citywide statistics, but they restrict particular geographic comparisons. Duplicate nonmissing collision IDs are checked before aggregation.')
        figures('26_data_coverage');st.dataframe(evidence('data_quality'),hide_index=True)
        with st.expander('Selected fields and definitions'):st.dataframe(evidence('field_dictionary'),hide_index=True)
        st.write('Next, compare the annual counts and shares. They answer different questions even when they use the same records.')
    elif i==2:
        st.write('Read the two panels separately: the blue series counts reported collisions, while the orange series divides injury-involving crashes by valid injury records. Both begin at zero, but their units differ.')
        figures('01_annual_comparison')
        st.write(f'Annual reports fell from {start.crashes:,} in 2017 to {end.crashes:,} in 2025, a decline of {100*(1-end.crashes/start.crashes):.2f}%. The injury share increased from {start.injury_pct:.2f}% to {end.injury_pct:.2f}%. The highest count occurred in 2018, whereas the highest share occurred in 2024. The particularly large decline between 2019 and 2020 is visible in the count series.')
        st.write('The divergence is not evidence that individual travel became more dangerous. Changes in the number of reports, exposure or recorded characteristics may affect these measurements. How can the two trends move in opposite directions?')
    elif i==3:
        st.write('Separate crashes with recorded injuries from those without recorded injuries. The share depends on both counts, so it can rise even if injury crashes decline.')
        figures('02_annual_composition','12_indexed_annual')
        decline=start.crashes-end.crashes;non=start.no_injury_crashes-end.no_injury_crashes
        st.write(f'Between 2017 and 2025, injury-involving crashes declined by {start.injury_crashes-end.injury_crashes:,}, while crashes without recorded injuries declined by {non:,}. The latter accounts for {100*non/decline:.1f}% of the net decrease in all reported crashes. The indexed graph sets each series to 100 in 2017 so their relative changes are directly comparable.')
        st.subheader('Does the increase persist after standardization?')
        figures('14_coverage_and_composition')
        s=evidence('composition_standardization');st.write(f'Using fixed 2017–2019 weights for recorded borough and weekday/weekend strata, the standardized share rises from {s.standardized_pct.iloc[0]:.2f}% to {s.standardized_pct.iloc[-1]:.2f}%. The largest annual difference from the observed supported-strata share is {(s.standardized_pct-s.observed_supported_pct).abs().max():.2f} percentage points. Those measured composition changes alone do not explain the increase; reporting or exposure changes remain possible.')
        st.subheader('Inspect the denominator')
        year=st.select_slider('Choose a study year',options=a.year.tolist(),value=int(end.year))
        row=a[a.year==year].iloc[0]
        c=st.columns(3);c[0].metric('Injury crashes',f'{row.injury_crashes:,.0f}');c[1].metric('Valid injury records',f'{row.valid_injury:,.0f}');c[2].metric('Injury share',f'{row.injury_pct:.2f}%')
        st.write('The same distinction between counts and shares can be tested across the hours of the week.')
    elif i==4:
        st.write('Each heatmap cell represents a weekday and hour. Frequency is the number of crashes divided by the number of calendar occurrences of that weekday; injury share uses valid injury counts instead. Darker colors represent larger values within each panel. The outlined cells identify the respective peaks.')
        figures('04_time_comparison')
        f=evidence('top_frequency_hours').iloc[0];s=evidence('top_injury_share_hours').iloc[0]
        st.write(f'{f.weekday} at {int(f.hour):02d}:00 has the highest average frequency ({f.average_crashes:.2f} crashes per occurrence; {f.injury_pct:.2f}% injury share). {s.weekday} at {int(s.hour):02d}:00 has the highest supported injury share ({s.injury_pct:.2f}% among {int(s.valid_injury):,} valid records), despite a lower average frequency of {s.average_crashes:.2f}.')
        st.dataframe(evidence('pooled_peak_annual_stability'),hide_index=True)
        st.write('The pooled frequency peak ranks in the top ten in all nine years; the pooled share peak does so in six. Neither result predicts future travel risk. Shares with fewer than 100 valid records are excluded from peak rankings.')
        more('Road-user and monthly patterns','16_road_user_heatmaps','17_monthly_patterns')
    elif i==5:
        st.write('The five boroughs are compared in the same order in both panels. Counts describe the volume of reported crashes; percentages describe injury involvement within each borough’s valid records.')
        figures('03_borough_comparison','05_borough_missingness')
        st.write('Brooklyn leads both measures. Queens has more recorded collisions than the Bronx, but the Bronx has a greater injury share. These are not interchangeable rankings. About one-third of records lack a recognized borough; the missing category is not assigned to any borough.')
        st.write('The missingness comparison shows how the known-borough subset differs from all records. Precision intervals illustrate an independent binomial model, not uncertainty from incomplete reporting or correlated crashes.')
        more('Borough trends and precision','07_borough_trends','15_borough_precision')
    elif i==6:
        st.write('Coordinates passing a broad plausibility screen are grouped into projected 1 km cells. The maps compare counts and injury percentages within the same spatial framework; the percentage map uses at least 100 valid injury records per cell. Cells are not exact intersections or official neighborhood boundaries.')
        figures('18_projected_grid_comparison','19_road_user_geography')
        g=evidence('grid_sensitivity');g=g[g.min_support==100];st.write(f'Across the six tested grid sizes and origins, Spearman rank correlations between counts and injury shares range from {g.spearman.min():.3f} to {g.spearman.max():.3f}. High-volume areas do not necessarily have high injury shares. The direction of this descriptive relationship persists under the tested grid choices.')
        figures('20_grid_sensitivity','21_count_share_relationship')
        st.write('The legacy grid comparison contains the same 118,040 mapped pedestrian-or-cyclist injury crashes under both methods, yet the maximum cell count changes from 1,093 to 1,218. Grid placement affects the apparent concentration. About 92.58% of study records pass the coordinate screen; none of these maps adjusts for travel exposure.')
        more('Legacy geographic comparisons','06_geographic_concentrations','10_geographic_comparison')
    elif i==7:
        st.write('Reported factors describe circumstances recorded in collision reports. A crash can have multiple factors, so category counts overlap. Missing, unspecified and nonapplicable labels are separated from substantive factors; repeated labels within one collision are counted once.')
        figures('08_contributing_factors');st.write('A frequently recorded circumstance need not have the highest injury share. Compare driver inattention/distraction with failure to yield or unsafe backing in the exploration dashboard. Adjusted logistic associations account for other recorded features but do not prove causation.')
        more('Adjusted associations','22_adjusted_factors')
        st.subheader('Human impact');figures('13_road_user_trends','09_severity');s=evidence('severity_annual');st.write(f'{int(s.fatal_crashes.sum()):,} crashes involved at least one recorded death. Fatal and nonfatal injury categories are mutually exclusive in the casualty classification; multiple-injury counts may overlap them. Separate scales make rare fatal outcomes visible. Reported subgroup counts can disagree with overall counts and clinical injury severity is not available.')
    elif i==8:
        st.write('The classification target is whether a reported collision involved at least one injury. Logistic regression estimates a conditional probability using recorded features. A prevalence baseline provides a reference, while context-only, factor and vehicle experiments assess what additional information contributes. Injury and fatality outcomes are excluded from the predictors.')
        figures('23_extended_model_comparison');m=evidence('extended_model_metrics');m=m[(m.phase=='retrospective')&(m.threshold_rule=='fixed_0.50')];st.dataframe(m[['model','training_scope','train_n','eval_n','roc_auc','average_precision','recall']],hide_index=True)
        st.write('The development folds validate on 2021, 2022 and 2023 in sequence; the final fit uses 2017–2023 and evaluates 2024–2025 retrospectively. All evaluation records are retained. Matched logistic, random forest and boosting use capped matched training subsets, so compare those algorithms separately from the full-data feature experiments. ROC-AUC measures ranking discrimination; 0.5 is chance-level ranking.')
        old=evidence('model_metrics');st.write(f'The original two-slot expanded logistic specification achieved ROC-AUC {old.roc_auc.iloc[-1]:.3f}, compared with {m.loc[m.model.eq("Logistic: All recorded characteristics"),"roc_auc"].iloc[0]:.3f} for the newer expanded specification. More features did not automatically improve discrimination.')
        comparison=evidence('extended_model_metrics');comparison=comparison[(comparison.phase=='retrospective')&(comparison.model=='Logistic: All recorded characteristics')]
        st.dataframe(comparison[['threshold_rule','threshold','precision','recall','balanced_accuracy']],hide_index=True)
        st.write('The development-selected threshold trades precision for recall without changing ROC-AUC.')
        figures('25_threshold_and_stability');more('ROC, precision-recall and calibration','24_extended_model_curves','11_model_calibration')
        st.write('These retrospective descriptors may be recorded after a crash. The models do not establish prospective prediction performance or causal effects. The model exploration dashboard provides the exact metrics and threshold trade-offs.')
    else:
        st.write('The five research questions return to a single distinction: collision counts, injury shares and injury burden are related, but they are not equivalent.')
        for _,r in evidence('chapter_evidence').iloc[1:].iterrows():
            st.markdown('**'+r.question+'**');st.write(r.result);st.caption(r.limitation)
        st.write('The results describe police-reported collisions, not all incidents. Missing location information, reporting changes and absent travel exposure limit interpretation. Further work could combine collision reports with traffic volumes, road-user exposure and reporting information. Use the independent dashboards to investigate a question of your own.')
        st.markdown('[NYPD Motor Vehicle Collisions–Crashes](https://data.cityofnewyork.us/d/h9gi-nx95) · [Research application source](https://github.com/biophysds/nyc-collisions-final-data-story)')
