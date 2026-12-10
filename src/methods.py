import streamlit as st
from .data import evidence, manifest, verify, OUT, download

def render():
    st.header('Data and methods')
    m=manifest()
    st.markdown('[NYPD Motor Vehicle Collisions–Crashes](https://data.cityofnewyork.us/d/h9gi-nx95) · NYC Open Data')
    st.write(f'{m["source_rows"]:,} source records; {m["retained_rows"]:,} eligible collisions; 2017–2025. All eligible descriptive records and all retrospective evaluation records are included. Matched model training is capped at {m["nonlinear_training_cap"]:,} records per fit.')
    sections={
        'Source fields and quality':['field_dictionary','source_field_audit','data_quality'],
        'Missing geography and subgroup agreement':['borough_sensitivity_by_year','map_coverage_by_year','subgroup_discrepancy_sensitivity'],
        'Statistical comparisons':['composition_standardization','rank_relationships','borough_precision'],
        'Spatial sensitivity':['legacy_grid_comparison','grid_sensitivity','spatial_top_cell_overlap'],
        'Factors and casualty outcomes':['factor_label_audit','factor_coverage','severity_annual','adjusted_indicator_associations'],
        'Classification and validation':['model_metrics','extended_model_metrics','development_thresholds','model_fit_log'],
        'Research validation':['validation_checks','previous_final_comparison','intermediate_report_comparison'],
    }
    st.write('Percentages use outcome-specific valid records. Geographic shares require a minimum denominator; grid sensitivity compares resolutions and origins separately. Wilson intervals assume independent binomial observations and do not account for reporting bias. Model thresholds are selected on development years, not retrospective evaluation years.')
    for title,names in sections.items():
        with st.expander(title):
            for name in names:
                st.markdown('**'+name.replace('_',' ').capitalize()+'**');a=evidence(name);st.dataframe(a,hide_index=True);download(a,'methods_'+name)
    st.caption('Research archive integrity: '+('all manifest-listed files match.' if verify() else 'one or more files do not match.'))
    st.write('The study cannot estimate risk per trip or establish causal mechanisms. The geographic rectangle is a plausibility screen rather than an official boundary. Clinical injury severity is not recorded in these fields.')
    st.markdown('[Source repository](https://github.com/biophysds/nyc-collisions-final-data-story)')
