import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pyproj import Transformer
import streamlit as st
from .data import DAYS

BLUE = '#24678d'
ORANGE = '#b95316'
GRAY = '#8795a0'


def show(fig, key=None):
    fig.update_layout(template='plotly_white', margin=dict(l=15, r=20, t=45, b=25),
                      font=dict(size=15, color='#223344'), legend_title_text='',
                      hoverlabel=dict(namelength=-1))
    st.plotly_chart(fig, use_container_width=True, key=key, config={'displaylogo': False})


def line(frame, x, y, label, color=BLUE, key=None, peak=False):
    fig = px.line(frame, x=x, y=y, markers=True,
                  labels={x:x.replace('_',' ').title(), y:label}, color_discrete_sequence=[color])
    fig.update_yaxes(rangemode='tozero')
    if peak and frame[y].notna().any():
        r = frame.loc[frame[y].idxmax()]
        value = f'{r[y]:.2f}%' if '%' in label else f'{r[y]:,.0f}'
        fig.add_annotation(x=r[x], y=r[y], text=f'Peak: {r[x]} · {value}', showarrow=True, ay=-30)
    if x == 'year':
        fig.update_xaxes(dtick=1)
    show(fig, key)


def paired_bars(frame, category, count, pct, count_label, pct_label, numerator, denominator, key):
    a = frame.copy()
    labels = a[category].astype(str).tolist()
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=.1,
                        subplot_titles=(count_label, pct_label))
    custom = a[[numerator, denominator]].to_numpy()
    for col, field, color, fmt in [(1,count,BLUE,',.0f'),(2,pct,ORANGE,'.2f')]:
        texts = [f'{v:,.0f}' if col==1 else f'{v:.2f}%' for v in a[field]]
        texts = [t if t not in ['nan','nan%'] else 'Not available' for t in texts]
        fig.add_trace(go.Bar(x=a[field], y=labels, orientation='h', marker_color=color,
                          text=texts, textposition='outside', cliponaxis=False,
                          customdata=custom,
                          hovertemplate='%{y}<br>'+('Count: %{x:,.0f}' if col==1 else 'Percentage: %{x:.2f}%')+
                          '<br>Outcome collisions: %{customdata[0]:,.0f}<br>Valid outcome records: %{customdata[1]:,.0f}<extra></extra>'),row=1,col=col)
        maxval = a[field].max()
        fig.update_xaxes(range=[0, maxval*1.27 if maxval>0 else 1], row=1,col=col,
                         ticksuffix='%' if col==2 else '')
    fig.update_yaxes(categoryorder='array', categoryarray=labels, autorange='reversed')
    fig.update_layout(showlegend=False, height=max(330, 105+40*len(a)), margin=dict(l=10,r=35,t=45,b=25))
    show(fig,key)


def heat(frame, field, title, color, key=None, numerator='injury_crashes', denominator='valid_injury'):
    def grid(name):
        return frame.pivot(index='weekday_num',columns='hour',values=name).reindex(index=range(7),columns=range(24)).values
    values = grid(field)
    custom = np.stack([grid('crashes'), grid(numerator), grid(denominator), grid('average_crashes')],axis=-1)
    hours = [f'{h:02d}:00–{h:02d}:59' for h in range(24)]
    fmt = '%{z:.2f}%' if field in ('injury_share','injury_pct_supported') else '%{z:.2f}'
    fig = go.Figure(go.Heatmap(z=values,x=hours,y=DAYS,colorscale=color,zmin=0,customdata=custom,
                     colorbar=dict(title='%' if 'share' in field or 'pct' in field else 'Average'),
                     hovertemplate='%{y}, %{x}<br>'+title+': '+fmt+'<br>Reported collisions: %{customdata[0]:,.0f}<br>Outcome collisions: %{customdata[1]:,.0f}<br>Valid outcome records: %{customdata[2]:,.0f}<br>Average collisions: %{customdata[3]:.2f}<extra></extra>'))
    if np.isfinite(values).any():
        i,j=np.unravel_index(np.nanargmax(values),values.shape)
        fig.add_trace(go.Scatter(x=[hours[j]],y=[DAYS[i]],mode='markers',marker=dict(symbol='square-open',size=18,color='#172a38',line=dict(width=2)),hoverinfo='skip',showlegend=False))
    fig.update_layout(title=title,height=330,xaxis_title='Hour (local time)',yaxis=dict(autorange='reversed'))
    fig.update_xaxes(tickmode='array',tickvals=hours[::3],ticktext=[f'{h:02d}:00' for h in range(0,24,3)])
    show(fig,key)


def map_cells(frame, value, label, colorscale, numerator, denominator, size, key=None):
    transformer = Transformer.from_crs('EPSG:32618', 'EPSG:4326', always_xy=True)
    x,y=frame.grid_x.to_numpy(),frame.grid_y.to_numpy()
    corners=[transformer.transform(x+dx,y+dy) for dx,dy in [(0,0),(size,0),(size,size),(0,size),(0,0)]]
    features=[]
    for i in range(len(frame)):
        ring=[[float(lon[i]),float(lat[i])] for lon,lat in corners]
        features.append(dict(type='Feature',id=str(i),geometry=dict(type='Polygon',coordinates=[ring]),properties={}))
    geojson=dict(type='FeatureCollection',features=features)
    # The Mapbox trace is retained for compatibility with the project's Plotly range.
    suffix='%' if value=='injury_share' else ''
    fig=go.Figure(go.Choroplethmapbox(geojson=geojson,locations=[str(i) for i in range(len(frame))],z=frame[value],zmin=0,colorscale=colorscale,
        marker=dict(opacity=.8,line=dict(width=.25,color='#666666')),colorbar=dict(title='%' if suffix else 'Count'),
        customdata=frame[['crashes',numerator,denominator]].values,
        hovertemplate='Reported collisions: %{customdata[0]:,.0f}<br>Selected injury collisions: %{customdata[1]:,.0f}<br>Valid injury records: %{customdata[2]:,.0f}<br>'+label+': %{z:,.2f}'+suffix+'<extra></extra>'))
    fig.update_layout(mapbox=dict(style='carto-positron',center=dict(lat=40.705,lon=-73.96),zoom=9.4),height=480,title=label)
    show(fig,key)
