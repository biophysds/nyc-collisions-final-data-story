import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import streamlit as st
from pyproj import Transformer
from .data import DAYS, share

BLUE = '#24678d'
ORANGE = '#b95316'
GRAY = '#8795a0'

def show(fig):
    fig.update_layout(template='plotly_white', margin=dict(l=15,r=15,t=45,b=20), font=dict(size=13), legend_title_text='')
    st.plotly_chart(fig, use_container_width=True)

def line(frame, x, y, label, color=BLUE):
    fig = px.line(frame, x=x, y=y, markers=True, labels={x:x.replace('_',' ').title(),y:label}, color_discrete_sequence=[color])
    fig.update_yaxes(rangemode='tozero')
    show(fig)

def bars(frame, x, y, label, color=BLUE):
    fig = px.bar(frame, x=x, y=y, labels={x:x.replace('_',' ').title(),y:label}, color_discrete_sequence=[color])
    show(fig)

def heat(frame, field, title, color):
    grid = frame.pivot(index='weekday_num',columns='hour',values=field).reindex(index=range(7),columns=range(24))
    fig = go.Figure(go.Heatmap(z=grid.values,x=list(range(24)),y=DAYS,colorscale=color,colorbar=dict(title=title),hovertemplate='%{y}, %{x}:00<br>%{z:.2f}<extra></extra>'))
    fig.update_layout(title=title, xaxis_title='Hour (local time)', yaxis=dict(autorange='reversed'))
    show(fig)

def map_cells(frame, value, label, colorscale, numerator, denominator, size):
    # Grid coordinates are lower-left UTM corners, not crash locations.
    transformer = Transformer.from_crs('EPSG:32618', 'EPSG:4326', always_xy=True)
    x, y = frame.grid_x.to_numpy(), frame.grid_y.to_numpy()
    corners = [transformer.transform(x+dx,y+dy) for dx,dy in [(0,0),(size,0),(size,size),(0,size),(0,0)]]
    features = []
    for i in range(len(frame)):
        ring = [[float(lon[i]),float(lat[i])] for lon,lat in corners]
        features.append(dict(type='Feature',id=str(i),geometry=dict(type='Polygon',coordinates=[ring]),properties={}))
    geojson = dict(type='FeatureCollection',features=features)
    fig = go.Figure(go.Choroplethmapbox(geojson=geojson,locations=[str(i) for i in range(len(frame))],z=frame[value],colorscale=colorscale,marker=dict(opacity=.78,line=dict(width=.25,color='#666666')),colorbar=dict(title=label),customdata=frame[['crashes',numerator,denominator]].values,hovertemplate='Reported crashes: %{customdata[0]:,.0f}<br>Outcome crashes: %{customdata[1]:,.0f}<br>Valid outcome records: %{customdata[2]:,.0f}<br>'+label+': %{z:.2f}<extra></extra>'))
    fig.update_layout(mapbox=dict(style='carto-positron',center=dict(lat=40.705,lon=-73.96),zoom=9.5),height=480,title=label)
    show(fig)
