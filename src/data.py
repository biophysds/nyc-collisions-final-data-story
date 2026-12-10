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

def download(frame, name):
    st.download_button('Download displayed table (CSV)', frame.to_csv(index=False).encode(), name + '.csv', 'text/csv', key='download_'+name)
