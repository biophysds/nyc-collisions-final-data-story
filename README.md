# Crash Frequency and Injury Involvement in New York City, 2017–2025

Brandon Imhof  
CS7510: Communication and Presentation for Data Science  
SUNY Old Westbury — Fall 2026

## Research question

Do the years, boroughs, and times with the most reported motor vehicle collisions also have the highest percentage of collisions involving injuries?

This project examines 1,274,913 reported collisions from 2017 through 2025. The analysis compares collision frequency, injury involvement, recorded contributing factors, casualty outcomes, and geographic patterns. Logistic regression is used to examine characteristics associated with injury involvement.

## Main findings

- Reported collisions decreased by 63% from 2017 to 2025, while the injury-involving share increased from 19.26% to 43.54%.
- Collisions without recorded injuries accounted for approximately 95% of the net decline in reported collisions.
- Friday from 4 to 5 p.m. had the highest average collision frequency; Tuesday from 9 to 10 p.m. had the highest injury-involving share among periods with sufficient records.
- Including recorded contributing factors and vehicle types improved held-out classification ROC-AUC from 0.524 to 0.722.

## Interactive application

- **The Story:** a guided comparison of frequency, injury involvement, and collision characteristics.
- **Explore It Yourself:** interactive charts and maps with year, borough, and measurement selections.
- **Data & Methods:** dataset coverage, definitions, model evaluation methodology, and limitations.

## Data and methods

Source: [NYPD Motor Vehicle Collisions–Crashes](https://data.cityofnewyork.us/d/h9gi-nx95), NYC Open Data.

The source snapshot contains 2,307,963 rows and 29 fields. All eligible records from the nine complete calendar years were retained after cleaning; no row sampling was performed. The application uses aggregated CSV tables. Model training uses 2017–2023 records, with evaluation on 2024–2025 records.

The injury-involving share is the number of crashes with at least one recorded injury divided by the number with a valid overall injury count. Missing borough labels are retained in citywide summaries. Maps exclude unusable coordinates and use approximate 0.01-degree cells.

Police-reported collision counts and injury percentages do not measure risk per trip or traveler. Recorded contributing factors and vehicle types are retrospective characteristics, not independently established causes or pre-crash predictors.

## Repository

`app.py` contains the Streamlit interface. `src/` contains the data and chart functions. `outputs/` contains the research tables, figures, and supporting results. `RUN_COMPLETE.json` documents the source snapshot and validation results. The full source CSV is available from NYC Open Data and is not included here; a newer snapshot may produce different totals.
