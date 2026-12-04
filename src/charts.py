import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from .data import DAYS
BLUE, ORANGE, GRAY, TEAL = ('#24678d', '#b95316', '#8795a0', '#087e8b')

def style(fig, height=360):
    fig.update_layout(template='plotly_white', height=height, margin=dict(l=12, r=12, t=42, b=16), font=dict(size=13), legend=dict(orientation='h', y=-0.2), hoverlabel=dict(namelength=-1))
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    return fig

def annual(a, metric):
    count = metric == 'crashes'
    label = 'Reported crashes' if count else 'Injury-involving share (%)'
    fig = px.line(a, x='year', y=metric, markers=True, custom_data=['crashes', 'injury_crashes', 'valid_injury'], color_discrete_sequence=[BLUE if count else ORANGE], labels={'year': 'Year', metric: label}, title=label)
    fig.update_traces(hovertemplate='%{x}<br>' + ('%{y:,.0f} crashes' if count else '%{y:.2f}%<br>%{customdata[1]:,} of %{customdata[2]:,} valid records') + '<extra></extra>')
    if len(a):
        peak = a.loc[a[metric].idxmax()] if a[metric].notna().any() else None
        if peak is not None:
            fig.add_annotation(x=peak.year, y=peak[metric], text=f'Peak: {int(peak.year)}', showarrow=True, ax=0, ay=-28)
    fig.update_yaxes(rangemode='tozero', ticksuffix='' if count else '%')
    fig.update_xaxes(dtick=1)
    return style(fig)

def composition(a):
    fig = go.Figure()
    for c, n, color in [('no_injury_crashes', 'No recorded injury', BLUE), ('injury_crashes', 'At least one injury', ORANGE), ('unknown_injury', 'Unknown injury status', GRAY)]:
        fig.add_bar(x=a.year, y=a[c], name=n, marker_color=color, hovertemplate='%{x}: %{y:,}<extra>' + n + '</extra>')
    fig.update_layout(barmode='stack', yaxis_title='Reported crashes', xaxis_title='Year')
    fig.update_xaxes(dtick=1)
    return style(fig, 390)

def borough(a, metric):
    a = a.sort_values('crashes', ascending=True)
    count = metric == 'crashes'
    label = 'Reported crashes' if count else 'Injury-involving share (%)'
    fig = px.bar(a, x=metric, y='borough', orientation='h', custom_data=['crashes', 'injury_crashes', 'valid_injury'], color_discrete_sequence=[BLUE if count else ORANGE], labels={metric: label, 'borough': ''}, title=label)
    fig.update_traces(hovertemplate='%{y}<br>' + ('%{x:,} crashes' if count else '%{x:.2f}%<br>%{customdata[1]:,} of %{customdata[2]:,} valid records') + '<extra></extra>')
    fig.update_traces(texttemplate='%{x:,.0f}' if count else '%{x:.2f}%', textposition='outside', cliponaxis=False)
    fig.update_xaxes(range=[0, float(a[metric].max()) * 1.22] if a[metric].notna().any() else None, ticksuffix='' if count else '%')
    return style(fig, 350)

def heat(a, metric, support=100):
    a = a.sort_values(['weekday_num', 'hour']).copy()
    rate = metric == 'injury_pct'
    vals = a[metric].where(a.valid_injury >= support) if rate else a[metric]
    z = vals.to_numpy().reshape(7, 24)
    custom = np.stack([a[c].to_numpy().reshape(7, 24) for c in ['crashes', 'injury_crashes', 'valid_injury', 'occurrences']], axis=-1)
    fig = go.Figure(go.Heatmap(z=z, x=list(range(24)), y=DAYS, customdata=custom, colorscale='Oranges' if rate else 'Blues', colorbar=dict(title='%' if rate else 'Crashes'), hoverongaps=False, hovertemplate='%{y}, %{x}:00<br>' + ('%{z:.2f}% injury share' if rate else '%{z:.2f} crashes / occurrence') + '<br>Crashes: %{customdata[0]:,}<br>Injury crashes: %{customdata[1]:,}<br>Valid injury: %{customdata[2]:,}<br>Calendar days: %{customdata[3]}<extra></extra>'))
    fig.update_layout(title='Injury involvement' if rate else 'Average crashes per weekday/hour', xaxis_title='Hour of day (local)', yaxis_autorange='reversed')
    fig.update_xaxes(dtick=2)
    if vals.notna().any():
        peak = a.loc[vals.idxmax()]
        fig.add_trace(go.Scatter(x=[peak.hour], y=[peak.weekday], mode='markers', marker=dict(symbol='square-open', size=16, color='#222222', line=dict(width=2)), showlegend=False, hoverinfo='skip'))
    return style(fig, 355)

def map_chart(a, metric, label, denominator=None, support=100):
    a = a.copy()
    if denominator:
        a = a.loc[a[denominator] >= support]
    a = a.loc[a[metric].notna()]
    if a.empty:
        return None
    fields = [c for c in ['crashes', 'valid_injury', 'injury_crashes', 'valid_road_user', 'road_user_crashes', 'pedestrian_crashes', 'cyclist_crashes'] if c in a]
    args = dict(data_frame=a, lat='lat_cell', lon='lon_cell', color=metric, hover_data={**{c: True for c in fields}, 'lat_cell': ':.2f', 'lon_cell': ':.2f'}, color_continuous_scale='Oranges' if denominator else 'Blues', zoom=9, center={'lat': 40.71, 'lon': -73.96}, labels={metric: label}, title=label)
    if hasattr(px, 'scatter_map'):
        fig = px.scatter_map(**args, map_style='open-street-map')
    else:
        fig = px.scatter_mapbox(**args, mapbox_style='open-street-map')
    fig.update_traces(marker=dict(size=9, opacity=0.82))
    fig.update_coloraxes(colorbar=dict(title='%' if denominator else 'Crashes'), cmin=0)
    return style(fig, 480)

def factor_chart(a, metric):
    a = a.sort_values(metric).copy()
    a['factor'] = a['factor'].str.title()
    fig = px.bar(a, x=metric, y='factor', orientation='h', color_discrete_sequence=[BLUE if metric == 'crashes' else ORANGE], hover_data=['crashes', 'valid_injury', 'injury_crashes', 'valid_fatal', 'fatal_crashes'], labels={'factor': '', 'crashes': 'Reported crashes', 'injury_pct': 'Injury share (%)', 'fatal_pct': 'Fatal collision share (%)'})
    fig.update_traces(texttemplate='%{x:,.0f}' if metric == 'crashes' else '%{x:.2f}%', textposition='auto')
    fig.update_layout(height=max(370, 90 + 37 * len(a)), margin=dict(l=12, r=22, t=42, b=20))
    return style(fig, max(370, 90 + 37 * len(a)))

def severity(a):
    fig = go.Figure()
    for c, n, color in [('severity_2', 'No injury or death', BLUE), ('severity_1', 'Nonfatal injury', ORANGE), ('severity_0', 'Fatal collision', '#773d3d'), ('severity_3', 'Unknown', GRAY)]:
        fig.add_bar(x=a.year, y=a[c], name=n, marker_color=color)
    fig.update_layout(barmode='stack', yaxis_title='Reported crashes', xaxis_title='Year')
    fig.update_xaxes(dtick=1)
    return style(fig, 370)
