from pathlib import Path
import json
import hashlib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
BOROUGHS = ['BRONX', 'BROOKLYN', 'MANHATTAN', 'QUEENS', 'STATEN ISLAND', 'UNKNOWN']
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
OUTCOMES = {
    'Overall': ('injury_crashes', 'valid_injury', 'people_injured'),
    'Pedestrian': ('pedestrian_crashes', 'valid_pedestrian', 'pedestrian_injured'),
    'Cyclist': ('cyclist_crashes', 'valid_cyclist', 'cyclist_injured'),
    'Motorist': ('motorist_crashes', 'valid_motorist', 'motorist_injured'),
    'Pedestrian or cyclist': ('road_user_crashes', 'valid_road_user', None),
}

@st.cache_data(show_spinner=False)
def table(name, folder='tables'):
    return pd.read_csv(OUT / folder / (name + '.csv'))

def evidence(name):
    return table(name, 'evidence')

@st.cache_data(show_spinner=False)
def manifest():
    return json.loads((ROOT / 'RUN_COMPLETE.json').read_text(encoding='utf-8'))

@st.cache_data(show_spinner=False)
def verify():
    m = manifest()
    return all((ROOT / f['path']).is_file() and hashlib.sha256((ROOT / f['path']).read_bytes()).hexdigest() == f['sha256'] for f in m['files'])

def subset(frame, years, boroughs):
    return frame.loc[frame.year.between(*years) & frame.borough.isin(boroughs)].copy()

def aggregate(frame, keys, columns):
    return frame.groupby(keys, as_index=False, observed=True)[list(dict.fromkeys(columns))].sum()

def share(n, d):
    return 100 * n / d.where(d > 0)

def figure(name):
    index = evidence('figure_index').set_index('figure')
    st.image(str(OUT / 'figures' / (name + '.png')), use_container_width=True)
    st.caption(index.loc[name, 'caption'])

def download(frame, name, label='Download displayed table (CSV)'):
    st.download_button(label, frame.to_csv(index=False).encode(), name + '.csv', 'text/csv', key='download_'+name)


def outcome_label(kind):
    return {'Overall':'any recorded injury','Pedestrian':'pedestrian injuries',
            'Cyclist':'cyclist injuries','Motorist':'motorist injuries',
            'Pedestrian or cyclist':'pedestrian or cyclist injuries'}[kind]


def outcome_help(kind):
    return ('The percentage uses all selected collision records with valid counts for '+
            outcome_label(kind)+', not just collisions involving that road-user group. '
            'It does not measure the likelihood of injury per trip.')


def readable(frame):
    labels = {'crashes':'Reported collisions','valid_injury':'Valid overall injury records',
              'injury_crashes':'Collisions involving injury','injury_pct':'Injury share (%)',
              'injury_share':'Injury share (%)','average_crashes':'Average collisions per weekday/hour',
              'road_user_crashes':'Collisions involving pedestrian or cyclist injury',
              'valid_road_user':'Valid combined injury records','borough':'Recorded borough',
              'roc_auc':'ROC-AUC','f1':'F1-score','brier':'Brier score','train_n':'Training records',
              'eval_n':'Evaluation records','test_n':'Evaluation records'}
    return frame.rename(columns={c:labels.get(c,c.replace('_',' ').capitalize()) for c in frame.columns})
