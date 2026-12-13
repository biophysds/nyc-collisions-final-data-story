# Crash Frequency and Injury Involvement in New York City, 2017–2025

Brandon Imhof · CS7510: Communication and Presentation · SUNY Old Westbury · Fall 2026

[Interactive data story](https://nyc-collisions-final-data-story-rifxc2w5zrsq3733dattkg.streamlit.app)

## Research

Do the years, times, and locations with the most reported motor vehicle collisions also have the highest percentage involving injuries?

This investigation examines 1,274,913 eligible collisions reported between 2017 and 2025, including temporal patterns, borough differences, geographic concentrations, road-user outcomes, contributing factors, and retrospective classification.

## Findings

- Reported collisions declined by approximately 63%, while the percentage involving injuries increased from 19.26% to 43.54%.
- Approximately 95% of the overall decline came from collisions without recorded injuries.
- Temporal and geographic collision-frequency rankings differed from injury-share rankings.
- Pedestrian, cyclist, and motorist injuries declined less proportionally than overall collision counts.
- Recorded contributing factors and vehicle characteristics improved classification beyond geographic and temporal information alone.

## Application

The application contains ten guided chapters, six interactive exploration dashboards, and a Data and Methods section.

The exploration dashboards cover annual and seasonal trends, time-of-week patterns, borough comparisons, geographic patterns, contributing factors, casualty outcomes, and model evaluation.

The application uses precomputed aggregate research tables. Filtered measurements are calculated in memory without modifying the original research outputs or retraining models.

## Installation and execution

Python 3 is required.

Clone the repository:

```bash
git clone https://github.com/biophysds/nyc-collisions-final-data-story.git
cd nyc-collisions-final-data-story
```

Install the application dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the application:

```bash
python -m streamlit run app.py
```

Open the local address displayed in the terminal.

The application uses the research outputs included in this repository. Downloading the original collision dataset or training the classification models is not necessary to run the application.

## Repository structure

```text
app.py
requirements.txt
README.md
RUN_COMPLETE.json
.streamlit/
src/
    __init__.py
    charts.py
    data.py
    explore.py
    methods.py
    story.py
outputs/
    tables/
    figures/
    evidence/
```

- `app.py`: Application entry point and navigation.
- `src/charts.py`: Interactive chart construction.
- `src/data.py`: Data loading, aggregation, and verification.
- `src/explore.py`: Independent exploration dashboards.
- `src/story.py`: Guided research chapters.
- `src/methods.py`: Methodological explanations and supporting evidence.
- `outputs/tables/`: Aggregate application data.
- `outputs/figures/`: Research figures.
- `outputs/evidence/`: Statistical results and validation records.
- `RUN_COMPLETE.json`: Source snapshot information, software versions, exported files, and file hashes.

## Data source

New York City Police Department, Motor Vehicle Collisions–Crashes, NYC Open Data.

Dataset identifier: h9gi-nx95.

https://data.cityofnewyork.us/d/h9gi-nx95

The original CSV is not included in the repository due to its size. It can be downloaded directly from NYC Open Data.

The completed research uses a source snapshot containing 2,307,963 records. The snapshot's SHA-256 hash and other source information are recorded in `RUN_COMPLETE.json`.

The public dataset may be revised after the research snapshot was obtained. A newly downloaded version may therefore produce slightly different results.

## Reproducing the research

The complete analytical Jupyter notebook is included separately with the research submission.

To reproduce the analysis:

1. Download the Motor Vehicle Collisions–Crashes dataset as a CSV file.
2. Install Python, JupyterLab, Pandas, NumPy, SciPy, Matplotlib, scikit-learn, and PyProj.
3. Place the dataset at the source location configured in the notebook, or configure the `NYC_COLLISIONS_SOURCE` environment variable.
4. Select a new, empty research output directory using the notebook configuration or the `NYC_STORY_OUTPUT` environment variable.
5. Execute the notebook from beginning to end.
6. Review the validation results and completion manifest.

The default source location is:

```text
~/Downloads/NYC_Collisions/Motor_Vehicle_Collisions_Crashes.csv
```

The default research output directory is:

```text
~/Downloads/NYC_Collision_Data_Story_Complete/
```

The descriptive research and full-data logistic models use all eligible records. Matched-training algorithm comparisons use capped training populations of 150,000 records per fit.

The completed research run passed all 95 automated consistency checks.

## Limitations

The dataset represents reported collisions rather than all collisions occurring in New York City.

Missing geographic information, reporting practices, spatial aggregation, and unavailable traffic-exposure measures limit interpretation.

Collision frequency and injury share do not establish individual travel risk. Recorded contributing factors do not establish causal relationships. The classification models describe retrospective injury involvement rather than prospective pre-collision prediction.

## AI Use and Disclosure

ChatGPT (OpenAI) was used during this project to assist with initial research planning, background deep research, code debugging, and proofreading and organizing written materials and presentation slides.

My contributions included establishing the research objectives, selecting and obtaining the dataset, designing and conducting the statistical analysis in the Jupyter notebook, building and deploying the Streamlit application (`app.py` and the modules within `src/`), and creating the visualizations, presentation, and final paper.

Verification included running and validating all notebook and script outputs, comparing reported findings against exported research tables, testing the functionality of the Streamlit application, and reviewing all written materials and slides for accuracy. AI-assisted suggestions and edits were reviewed and revised throughout the project to ensure alignment with the research objectives. I take full responsibility for the final submitted work, its interpretation, and its conclusions.
