from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BOROUGHS = ['BRONX', 'BROOKLYN', 'MANHATTAN', 'QUEENS', 'STATEN ISLAND']
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
TABLES = dict(annual='app_annual_borough.csv', hourly='app_hourly_borough.csv', calendar='app_calendar.csv', coverage='app_coverage_by_year_borough.csv', factors='app_factors_by_year_borough.csv', factor_coverage='app_factor_coverage.csv', road='app_map_by_year_borough.csv', geo='app_map_comparison.csv', severity='app_severity_by_year_borough.csv')


def read_data(root=ROOT):
    root = Path(root)
    data = {k: pd.read_csv(root / 'outputs/tables' / v) for k,v in TABLES.items()}
    for k in ['model_metrics','model_calibration','model_coefficients','data_quality','validation_checks','intermediate_report_comparison']:
        data[k] = pd.read_csv(root / 'outputs/evidence' / (k+'.csv'))
    data['facts'] = json.loads((root / 'outputs/evidence/story_facts.json').read_text(encoding='utf-8'))
    data['manifest'] = json.loads((root / 'RUN_COMPLETE.json').read_text(encoding='utf-8'))
    return data


def verify(root=ROOT):
    root = Path(root)
    manifest = json.loads((root / 'RUN_COMPLETE.json').read_text(encoding='utf-8'))
    errors = []
    for f in manifest['files']:
        p = root / f['path']
        if not p.is_file() or p.stat().st_size != f['bytes'] or hashlib.sha256(p.read_bytes()).hexdigest() != f['sha256']:
            errors.append(f['path'])
    return errors


def share(n,d):
    if np.isscalar(d):
        return 100*n/d if d>0 else np.nan
    return 100*n/d.where(d>0)


def subset(frame, years, boroughs):
    return frame.loc[frame.year.between(*years) & frame.borough.isin(boroughs)].copy()


def aggregate(frame, keys):
    counts = [c for c in frame.select_dtypes(include='number') if c not in keys and c not in ['year','weekday_num','hour','lat_cell','lon_cell'] and not c.endswith('_pct')]
    result = frame.groupby(keys, as_index=False, dropna=False)[counts].sum()
    for num,den,label in [('injury_crashes','valid_injury','injury_pct'),('fatal_crashes','valid_fatal','fatal_pct'),('road_user_crashes','valid_road_user','road_user_pct')]:
        if num in result and den in result:
            result[label] = share(result[num],result[den])
    return result


def time_grid(hourly, calendar, years):
    full = pd.MultiIndex.from_product([range(7),range(24)],names=['weekday_num','hour']).to_frame(index=False)
    a = aggregate(hourly,['weekday_num','hour'])
    a = full.merge(a,how='left',on=['weekday_num','hour'])
    for c in ['crashes','injury_crashes','valid_injury']:
        a[c] = a[c].fillna(0).astype(int)
    a['injury_pct'] = share(a.injury_crashes,a.valid_injury)
    days = calendar.loc[calendar.year.between(*years)].groupby('weekday_num').occurrences.sum()
    a['occurrences'] = a.weekday_num.map(days)
    a['average'] = a.crashes / a.occurrences
    a['weekday'] = a.weekday_num.map(dict(enumerate(DAYS)))
    return a


def geo_grid(frame):
    return aggregate(frame,['lat_cell','lon_cell'])


def hour_label(row):
    return f'{row.weekday}, {int(row.hour):02d}:00–{int(row.hour):02d}:59'
