import streamlit as st
from .data import evidence, manifest, readable, download

SECTIONS = [
    ('Source fields and quality',
     'One row is one police-reported collision. All eligible records from 2017–2025 are retained for descriptive analysis. Missing injury counts are not interpreted as zero, and unusual or inconsistent counts are flagged rather than silently altered.',
     [('field_dictionary','Selected fields and definitions'),('source_field_audit','Source field availability'),('data_quality','Data preparation and coverage')]),
    ('Missing geography and subgroup agreement',
     'Missing borough information limits named-borough comparisons, while unusable coordinates limit maps. Comparing complete and incomplete record groups helps identify possible differences in coverage. Recorded road-user injury counts sometimes disagree with overall counts; these discrepancies are assessed separately.',
     [('borough_sensitivity_by_year','Known borough versus all records'),('map_coverage_by_year','Coordinate coverage by year'),('subgroup_discrepancy_sensitivity','Sensitivity to inconsistent injury counts')]),
    ('Statistical comparisons',
     'Standardization holds the recorded borough and weekday/weekend distribution fixed to examine whether measured composition changes account for annual injury-share trends. Spearman correlation measures ranking agreement. Wilson intervals describe statistical precision under an independent binomial model; they do not account for reporting bias or missing data.',
     [('composition_standardization','Observed and standardized injury shares'),('rank_relationships','Rank agreement across comparisons'),('borough_precision','Borough injury-share precision intervals')]),
    ('Spatial sensitivity',
     'Projected grids group coordinates into cells of consistent physical size. Different resolutions and shifted boundaries can change apparent concentrations without changing the source population. The tables compare grid configurations independently and assess overlap among leading cells. A minimum valid-record count limits unstable percentages; it is not a significance test.',
     [('legacy_grid_comparison','Alternative legacy grid placements'),('grid_sensitivity','Projected grid sizes, placements and support'),('spatial_top_cell_overlap','Overlap among highest-ranked cells')]),
    ('Factors and casualty outcomes',
     'Repeated identical factors are counted once within a collision, but distinct factor categories overlap. Unspecified and nonapplicable labels are separated. Casualty categories distinguish fatal, nonfatal injury, no recorded injury or death, and unknown outcomes. Adjusted odds ratios describe associations after accounting for other included features, not causal effects.',
     [('factor_label_audit','Recorded factor labels'),('factor_coverage','Availability of substantive factors'),('severity_annual','Annual casualty outcomes'),('adjusted_indicator_associations','Adjusted associations and odds ratios')]),
    ('Classification and validation',
     'Models classify injury involvement conditional on a reported collision. Chronological development folds validate on 2021–2023; final training uses 2017–2023 and evaluation uses 2024–2025 retrospectively. Full-data feature experiments and matched-training comparisons use different training scopes. Cutoffs are chosen using development years, not evaluation years.',
     [('model_metrics','Original logistic regression specifications'),('extended_model_metrics','Expanded model performance'),('development_thresholds','Development-selected probability thresholds'),('model_fit_log','Model fitting and training details')]),
    ('Research validation',
     'Automated checks verify internal record accounting, aggregation, geographic calculations and model evaluation. Comparisons with earlier research outputs document changes in source snapshots or analytical definitions. Passing these checks does not establish that the original reports are complete or error-free.',
     [('validation_checks','Automated consistency checks'),('previous_final_comparison','Comparison with earlier final outputs'),('intermediate_report_comparison','Comparison with intermediate results')]),
]


def render():
    st.header('Data and methods')
    st.markdown('[NYPD Motor Vehicle Collisions–Crashes](https://data.cityofnewyork.us/d/h9gi-nx95) · NYC Open Data')
    m=manifest()
    st.write(f'The study includes {m["retained_rows"]:,} reported collisions from 2017–2025. This section provides the methodological explanations, detailed evidence and downloadable tables behind the guided story and interactive dashboards.')
    for title,description,tables in SECTIONS:
        with st.expander(title):
            st.write(description)
            for name,label in tables:
                st.markdown('**'+label+'**');a=evidence(name);st.dataframe(readable(a),hide_index=True);download(a,'methods_'+name)
    st.subheader('Limitations')
    st.write('Police-reported collisions do not represent all incidents. The study lacks trip counts, mileage, road-user exposure and clinical injury severity. The coordinate rectangle is a plausibility screen, not an official city boundary. Observed associations and retrospective model results do not establish causal effects or future prediction performance.')
    st.markdown('[Source repository](https://github.com/biophysds/nyc-collisions-final-data-story)')
