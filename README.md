# Crash Frequency and Injury Involvement in New York City, 2017–2025

Brandon Imhof · CS7510: Communication and Presentation · SUNY Old Westbury

[Interactive data story](https://nyc-collisions-final-data-story-rifxc2w5zrsq3733dattkg.streamlit.app)

## Research question

Do the years, times and locations with the most reported motor vehicle collisions also have the highest percentage involving injuries? The study examines 1,274,913 eligible collisions reported between 2017 and 2025, including temporal patterns, borough differences, road-user outcomes, contributing factors and retrospective classification.

## Findings

Reported collisions declined by approximately 63% between 2017 and 2025, while the injury-involving share rose from 19.26% to 43.54%. The decline in crashes without recorded injuries accounted for approximately 95% of the net decrease. Temporal and geographic comparisons show that the highest-volume groups need not have the highest injury shares. The increase in annual injury share persists after standardizing recorded borough and weekday/weekend composition.

## Application

Ten guided chapters answer the five research questions, from annual trends and collision composition to road-user injuries, contributing factors and retrospective classification. Six exploration dashboards provide filters, geographic count and percentage maps, model comparisons, and downloadable evidence. The application generates interactive figures from aggregate research tables; original figures and detailed methodology are also available. No model training occurs during browsing.

## Data and limitations

Source: [NYPD Motor Vehicle Collisions–Crashes](https://data.cityofnewyork.us/d/h9gi-nx95), NYC Open Data. All eligible records are included in the descriptive research. Classification includes full-data logistic experiments and capped matched-training comparisons, with retrospective evaluation in 2024–2025. Recorded factors are not causal estimates. Missing geographic information, reporting practices and unavailable travel exposure limit interpretation; neither counts nor injury shares measure individual travel risk.

`outputs/tables` contains aggregate data, `outputs/figures` contains research figures, and `outputs/evidence` contains statistical results and validation. `RUN_COMPLETE.json` documents the source snapshot and exported files.
