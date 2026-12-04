# NYC Collision Data Story

Crash Frequency and Injury Involvement in New York City, 2017–2025

Brandon Imhof · CS7510: Communication and Presentation for Data Science · SUNY Old Westbury

An interactive data story about the difference between reported crash frequency and the proportion of crashes involving injuries. The application uses a saved NYPD collision snapshot: 2,307,963 source rows were read and 1,274,913 eligible records were retained. No row sampling was used.

## Application

- **The Story:** guided narrative from annual trends through collision composition, boroughs, time of week, recorded factors, casualty outcomes, classification and geography.
- **Explore It Yourself:** year and borough filters, comparison charts, factor ranking, paired geographic maps, downloadable summaries and full-study model evaluation.
- **Data & Methods:** source, definitions, data quality, limitations and validation results.

The model evaluation is fixed to the original chronological training (2017–2023) and test (2024–2025) periods; filters do not retrain models. Recorded contributing factors and vehicle types describe reported crashes retrospectively. Neither the models nor the maps establish individual travel risk or causation.

## Research output integrity

The app reads the supplied research outputs without changing them. Downloaded filtered summaries are generated in memory. The 65 manifest-listed files are checked against their SHA-256 hashes on load. The original `RUN_COMPLETE.json` is also included. Git line-ending normalization is disabled for the research exports in `.gitattributes`.

## Data and reproduction

Source: [NYPD Motor Vehicle Collisions–Crashes, NYC Open Data](https://data.cityofnewyork.us/d/h9gi-nx95).

The original 571.7 MiB source CSV is not included. The original research exports in `outputs/tables`, `outputs/evidence`, and `outputs/figures` are included with the original completion manifest. The snapshot fingerprint, selected columns, date interval and research software versions are documented in the manifest. To reproduce the exact results, use the same source snapshot and the final research notebook; a newer download may yield different counts. The executed notebook is a separate submission artifact and can be added to `notebooks/` without affecting the app.

## Deploy

Upload the contents of the extracted package (including `.gitattributes` and `.streamlit/config.toml`) to the new repository `biophysds/nyc-collisions-final-data-story` on `main`. In Streamlit Community Cloud, create a new app with repository `biophysds/nyc-collisions-final-data-story`, branch `main`, and main file `app.py`. Do not change the earlier project deployment.
