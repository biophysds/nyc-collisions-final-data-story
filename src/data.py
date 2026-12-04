from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BOROUGHS = ['BRONX', 'BROOKLYN', 'MANHATTAN', 'QUEENS', 'STATEN ISLAND']
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
TABLES = {
    'annual': 'app_annual_borough.csv',
    'hourly': 'app_hourly_borough.csv',
    'calendar': 'app_calendar.csv',
    'coverage': 'app_coverage_by_year_borough.csv',
    'factors': 'app_factors_by_year_borough.csv',
    'factor_coverage': 'app_factor_coverage.csv',
    'road': 'app_map_by_year_borough.csv',
    'geo': 'app_map_comparison.csv',
    'severity': 'app_severity_by_year_borough.csv',
}


def read_data(root=ROOT):
    root = Path(root)
    data = {key: pd.read_csv(root / 'outputs/tables' / name)
            for key, name in TABLES.items()}
    evidence = root / 'outputs/evidence'
    for name in ('model_metrics', 'model_calibration', 'model_coefficients',
                 'data_quality', 'validation_checks', 'intermediate_report_comparison'):
        data[name] = pd.read_csv(evidence / f'{name}.csv')
    data['facts'] = json.loads((evidence / 'story_facts.json').read_text(encoding='utf-8'))
    data['manifest'] = json.loads((root / 'RUN_COMPLETE.json').read_text(encoding='utf-8'))
    return data


def verify(root=ROOT):
    root = Path(root)
    manifest = json.loads((root / 'RUN_COMPLETE.json').read_text(encoding='utf-8'))
    errors = []
    for entry in manifest['files']:
        path = root / entry['path']
        if not path.is_file():
            errors.append(entry['path'])
            continue
        if (path.stat().st_size != entry['bytes'] or
                hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']):
            errors.append(entry['path'])
    return errors


def share(numerator, denominator):
    if np.isscalar(denominator):
        return 100 * numerator / denominator if denominator > 0 else np.nan
    return 100 * numerator / denominator.where(denominator > 0)


def subset(frame, years, boroughs):
    mask = frame['year'].between(*years) & frame['borough'].isin(boroughs)
    return frame.loc[mask].copy()


def aggregate(frame, keys):
    dimensions = {'year', 'weekday_num', 'hour', 'lat_cell', 'lon_cell', *keys}
    counts = [name for name in frame.select_dtypes(include='number')
              if name not in dimensions and not name.endswith('_pct')]
    result = frame.groupby(keys, as_index=False, dropna=False)[counts].sum()
    rates = [('injury_crashes', 'valid_injury', 'injury_pct'),
             ('fatal_crashes', 'valid_fatal', 'fatal_pct'),
             ('road_user_crashes', 'valid_road_user', 'road_user_pct')]
    for numerator, denominator, name in rates:
        if numerator in result and denominator in result:
            result[name] = share(result[numerator], result[denominator])
    return result


def time_grid(hourly, calendar, years):
    index = pd.MultiIndex.from_product([range(7), range(24)], names=['weekday_num', 'hour'])
    full = index.to_frame(index=False)
    grid = full.merge(aggregate(hourly, ['weekday_num', 'hour']),
                      how='left', on=['weekday_num', 'hour'])
    for name in ('crashes', 'injury_crashes', 'valid_injury'):
        grid[name] = grid[name].fillna(0).astype(int)
    grid['injury_pct'] = share(grid['injury_crashes'], grid['valid_injury'])
    days = calendar.loc[calendar['year'].between(*years)]
    occurrences = days.groupby('weekday_num')['occurrences'].sum()
    grid['occurrences'] = grid['weekday_num'].map(occurrences)
    grid['average'] = grid['crashes'] / grid['occurrences']
    grid['weekday'] = grid['weekday_num'].map(dict(enumerate(DAYS)))
    return grid


def geo_grid(frame):
    return aggregate(frame, ['lat_cell', 'lon_cell'])


def hour_label(row):
    hour = int(row.hour)
    return f'{row.weekday}, {hour:02d}:00–{hour:02d}:59'
