import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.data import BOROUGHS, read_data, verify, share, subset, aggregate, time_grid, geo_grid, hour_label
from src import charts as ch
st.set_page_config(page_title='NYC Collision Data Story', page_icon='🚦', layout='wide')

@st.cache_data(show_spinner=False)
def load():
    errors = verify()
    if errors:
        raise ValueError('Output integrity check failed: ' + ', '.join(errors))
    return read_data()
try:
    d = load()
except (OSError, ValueError, KeyError) as e:
    st.error(f'Unable to load research outputs: {e}')
    st.stop()
facts = d['facts']
years = tuple(facts['study_period'])
support = facts['min_supported_injury_denominator']
all_boroughs = BOROUGHS + ['UNKNOWN']

def chart(fig):
    if fig is None:
        st.info('No cells meet the selected criteria.')
    else:
        st.plotly_chart(fig, use_container_width=True, config={'displaylogo': False, 'scrollZoom': False})

def metrics(a):
    s = a.sum(numeric_only=True)
    cols = st.columns(4)
    cols[0].metric('Reported crashes', f'{s.crashes:,.0f}')
    cols[1].metric('Injury-involving crashes', f'{s.injury_crashes:,.0f}')
    cols[2].metric('Injury-involving share', f'{share(s.injury_crashes, s.valid_injury):.2f}%' if s.valid_injury else 'Not available')
    cols[3].metric('Coordinate coverage', f'{share(s.valid_coord, s.crashes):.2f}%' if s.crashes else 'Not available')
    st.caption(f'{s.valid_injury:,.0f} valid overall injury counts; {s.crashes - s.known_borough:,.0f} crashes with no recognized borough.')

def paired(a, func):
    c1, c2 = st.columns(2)
    with c1:
        chart(func(a, 'crashes'))
    with c2:
        chart(func(a, 'injury_pct'))

def time_view(t):
    c1, c2 = st.columns(2)
    with c1:
        chart(ch.heat(t, 'average', support))
    with c2:
        chart(ch.heat(t, 'injury_pct', support))
    if t.crashes.sum():
        f = t.loc[t.average.idxmax()]
        valid = t.loc[t.valid_injury.ge(support) & t.injury_pct.notna()]
        if not valid.empty:
            p = valid.loc[valid.injury_pct.idxmax()]
            st.write(f'**Highest frequency:** {hour_label(f)} ({f.average:.2f} crashes per occurrence; {f.injury_pct:.2f}% involved injury). **Highest supported injury share:** {hour_label(p)} ({p.injury_pct:.2f}% of {p.valid_injury:,} valid records; {p.average:.2f} crashes per occurrence).')
    st.caption(f'Frequency uses calendar weekday occurrences. Injury share uses valid injury counts; cells below {support} valid records are blank in the share heatmap. Neither is per-traveler risk.')

def factor_view(frame, coverage, metric='crashes', limit=10):
    a = aggregate(frame, ['factor'])
    if metric == 'injury_pct':
        a = a.loc[a.valid_injury.ge(support)]
    elif metric == 'fatal_pct':
        a = a.loc[a.valid_fatal.ge(support)]
    a = a.loc[a[metric].notna()].nlargest(limit, metric)
    if a.empty:
        st.info('No recorded factors meet the selected criteria.')
    else:
        chart(ch.factor_chart(a, metric))
    c = aggregate(coverage, ['factor_status'])
    if not c.empty:
        st.dataframe(c[['factor_status', 'crashes', 'injury_pct']].rename(columns={'factor_status': 'Factor recording status', 'crashes': 'Crashes', 'injury_pct': 'Injury share (%)'}), hide_index=True, use_container_width=True)
    st.caption('Each distinct recorded factor counts at most once per crash. A crash may have several factors, so factor counts cannot be added to obtain a citywide total. Unspecified and missing labels are tracked separately. Associations are not proven causes.')
    if metric != 'crashes':
        st.caption(f'Rankings require at least {support} valid outcome records for the selected measure.')

def severity_view(frame):
    a = aggregate(frame, ['year'])
    if a.empty:
        return
    totals = a.sum(numeric_only=True)
    c = st.columns(3)
    c[0].metric('Fatal collisions', f'{totals.fatal_crashes:,.0f}')
    c[1].metric('People killed', f'{totals.people_killed:,.0f}')
    c[2].metric('Multiple-injury crashes', f'{totals.multiple_injuries:,.0f}')
    chart(ch.severity(a))
    chart(ch.style(px.line(a, x='year', y='fatal_crashes', markers=True, color_discrete_sequence=['#773d3d'], labels={'year': 'Year', 'fatal_crashes': 'Fatal collisions'}, title='Fatal collisions by year')))
    st.caption(f'Fatal collisions take precedence over nonfatal injuries in the outcome classification; {totals.severity_3:,.0f} crashes have unknown casualty outcome. These are recorded outcomes, not clinical injury severity grades. The main injury share counts injuries independently of fatalities.')

def maps(frame, coverage, comparison='injury_pct'):
    a = geo_grid(frame)
    s = coverage.sum(numeric_only=True)
    st.caption(f'{s.valid_coord:,.0f} of {s.crashes:,.0f} selected crashes passed the coordinate screen ({share(s.valid_coord, s.crashes):.2f}%).')
    if a.empty:
        st.info('No mappable crashes in this selection.')
        return
    c1, c2 = st.columns(2)
    label, den = {'injury_pct': ('Injury-involving share (%)', 'valid_injury'), 'road_user_pct': ('Pedestrian or cyclist injury share (%)', 'valid_road_user'), 'road_user_crashes': ('Pedestrian or cyclist injury crashes', None), 'pedestrian_crashes': ('Pedestrian injury crashes', None), 'cyclist_crashes': ('Cyclist injury crashes', None)}[comparison]
    with c1:
        chart(ch.map_chart(a, 'crashes', 'All reported crashes'))
    with c2:
        chart(ch.map_chart(a, comparison, label, den, support))
    eligible = a.loc[a[den].ge(support)] if den else a
    eligible = eligible.loc[eligible[comparison].notna()]
    if not eligible.empty:
        hi = a.loc[a.crashes.idxmax()]
        other = eligible.loc[eligible[comparison].idxmax()]
        st.write(f'**Highest-volume cell:** ({hi.lat_cell:.2f}, {hi.lon_cell:.2f}), {hi.crashes:,.0f} crashes. **Highest displayed {label.lower()}:** ({other.lat_cell:.2f}, {other.lon_cell:.2f}), {other[comparison]:,.2f}' + ('%.' if den else ' crashes.'))
        fields = ['lat_cell', 'lon_cell', 'crashes'] + ([den] if den else []) + [comparison]
        with st.expander('Top 10 cells for selected comparison'):
            st.dataframe(eligible.nlargest(10, comparison)[fields], hide_index=True, use_container_width=True)
    st.caption('Points represent rounded 0.01° grid cells, not intersections. Coordinate bounds are a rectangular plausibility screen, not official borough boundaries. Percentages compare outcomes among reported crashes in cells, not exposure-adjusted risk. ' + (f'At least {support} valid records are required for a share; low-support cells are excluded from that map.' if den else 'Pedestrian and cyclist categories overlap; the combined category counts each collision once.'))

def models(details=False):
    m = d['model_metrics'].copy()
    m['label'] = m['model'].map({'Training prevalence baseline': 'Baseline', 'Context only': 'Time & borough', 'Context + recorded factors and vehicles': 'Factors & vehicles'})
    st.write(f'Trained on {int(m.train_n.iloc[0]):,} labeled crashes from 2017–2023; tested on {int(m.test_n.iloc[0]):,} from 2024–2025. Injury and fatality outcome counts were not used as predictors.')
    if details:
        c1, c2 = st.columns(2)
    else:
        c1, c2 = (st.container(), st.container())
    with c1:
        f = px.bar(m, x='label', y='roc_auc', color='label', text_auto='.3f', labels={'label': '', 'roc_auc': 'ROC-AUC'}, color_discrete_sequence=[ch.GRAY, ch.BLUE, ch.ORANGE], title='Ability to distinguish injury involvement')
        f.update_layout(showlegend=False)
        f.update_yaxes(range=[0, 1])
        f.add_hline(y=0.5, line_dash='dash', line_color=ch.GRAY)
        chart(ch.style(f))
    if details:
        with c2:
            f = px.bar(m, x='label', y='recall', color='label', text_auto='.1%', labels={'label': '', 'recall': 'Injury recall'}, color_discrete_sequence=[ch.GRAY, ch.BLUE, ch.ORANGE], title='Share of actual injury crashes identified')
            f.update_layout(showlegend=False)
            f.update_yaxes(range=[0, 1], tickformat='.0%')
            chart(ch.style(f))
    best = m.iloc[-1]
    st.write(f'Time and borough alone offered little ability to distinguish injury involvement. Adding recorded factors and vehicle types raised ROC-AUC from {m.roc_auc.iloc[1]:.3f} to {best.roc_auc:.3f}. At the evaluated threshold the expanded model still missed {int(best.fn):,} of {int(best.fn + best.tp):,} injury crashes ({1 - best.recall:.1%}).')
    st.caption(f'Injury prevalence shifted from {best.train_prevalence:.2%} in training to {best.test_prevalence:.2%} in testing. Models are retrospective associations conditional on a reported crash, not a pre-crash risk tool. ROC-AUC measures ranking ability, not accuracy.')
    if details:
        st.subheader('Model evaluation (fixed full study)')
        st.dataframe(m[['label', 'roc_auc', 'average_precision', 'accuracy', 'balanced_accuracy', 'precision', 'recall', 'f1', 'brier', 'log_loss']], hide_index=True, use_container_width=True)
        choice = st.selectbox('Confusion matrix model', list(m.label), index=2)
        r = m.loc[m.label.eq(choice)].iloc[0]
        f = go.Figure(go.Heatmap(z=[[r.tn, r.fp], [r.fn, r.tp]], x=['Predicted no injury', 'Predicted injury'], y=['Actual no injury', 'Actual injury'], colorscale='Blues', text=[[f'{r.tn:,}', f'{r.fp:,}'], [f'{r.fn:,}', f'{r.tp:,}']], texttemplate='%{text}', showscale=False))
        f.update_yaxes(autorange='reversed')
        chart(ch.style(f, 320))
        cal = d['model_calibration']
        f = px.line(cal, x='predicted', y='observed', color='model', markers=True, labels={'predicted': 'Mean predicted probability', 'observed': 'Observed injury fraction'}, title='Calibration on held-out years')
        f.add_shape(type='line', x0=0, y0=0, x1=1, y1=1, line=dict(dash='dash', color=ch.GRAY))
        f.update_xaxes(range=[0, 1])
        f.update_yaxes(range=[0, 1])
        chart(ch.style(f, 400))
        st.subheader('Feature associations')
        co = d['model_coefficients']
        name = st.selectbox('Coefficient model', co.model.unique(), index=len(co.model.unique()) - 1)
        co = co.loc[co.model.eq(name) & co.train_n.ge(support)].copy()
        feature = st.selectbox('Feature', sorted(co.feature.unique()))
        co = co.loc[co.feature.eq(feature)].copy()
        st.caption('Odds ratios are relative to the listed training reference category, holding the other encoded features fixed. They are descriptive model associations, not causal effects or absolute probabilities. Categories shown have at least 100 training records.')
        st.dataframe(co[['category', 'reference', 'train_n', 'odds_ratio']].sort_values('odds_ratio', ascending=False), hide_index=True, use_container_width=True)

def story():
    annual = aggregate(d['annual'], ['year']).sort_values('year')
    borough = aggregate(d['annual'].loc[d['annual'].borough.isin(BOROUGHS)], ['borough'])
    hours = time_grid(d['hourly'], d['calendar'], years)
    first, last = (annual.iloc[0], annual.iloc[-1])
    decline = first.crashes - last.crashes
    noninjury = first.no_injury_crashes - last.no_injury_crashes
    injury = first.injury_crashes - last.injury_crashes
    st.header('Fewer crashes. A greater share involving injuries.')
    st.write('Would a decline in reported collisions also mean a decline in the percentage involving injuries? NYC collision records tell a more complicated story.')
    left, middle, right = st.columns(3)
    left.metric('Reported collisions, 2017–2025', f"{facts['retained_crashes']:,}")
    middle.metric('Change in annual crash count', f'{-decline / first.crashes:.1%}')
    right.metric('Injury share, 2017 → 2025', f'{first.injury_pct:.2f}% → {last.injury_pct:.2f}%')
    st.caption('Injury share counts crashes with at least one injury among crashes with valid overall injury counts. It is not risk per trip.')
    st.divider()
    st.header('1. The apparent contradiction')
    paired(annual, ch.annual)
    st.write(f"2018 had the most reported collisions ({facts['peak_count_year']['crashes']:,.0f}), while 2024 had the highest injury share ({facts['peak_share_year']['injury_pct']:.2f}%). The two peaks occurred six years apart.")
    st.header('2. What changed inside the total?')
    chart(ch.composition(annual))
    left, right = st.columns(2)
    left.metric('Fewer crashes without recorded injuries', f'{noninjury:,.0f}')
    right.metric('Fewer crashes involving injuries', f'{injury:,.0f}')
    st.write(f'Crashes without recorded injuries accounted for {noninjury / decline:.1%} of the net decline. Injury-involving crashes also fell, but the denominator fell much faster. This explains the change in the percentage, not why reporting or traffic patterns changed.')
    st.divider()
    st.header('3. Does the pattern hold across times and boroughs?')
    st.subheader('Two different peaks in the week')
    time_view(hours)
    st.subheader('Borough rankings')
    paired(borough, ch.borough)
    st.write(f"Brooklyn leads both measures among recognized boroughs. Queens has more reported crashes than the Bronx, yet the Bronx has a higher injury share. {facts['unknown_borough_pct']:.2f}% of records have no recognized borough and are excluded from these rankings, but not from citywide totals.")
    st.divider()
    st.header('4. Which collision characteristics are associated with injuries?')
    factors = aggregate(d['factors'], ['factor'])
    supported = factors.loc[factors.valid_injury.ge(support)]
    left, right = st.columns(2)
    with left:
        chart(ch.factor_chart(factors.nlargest(6, 'crashes'), 'crashes'))
    with right:
        chart(ch.factor_chart(supported.nlargest(6, 'injury_pct'), 'injury_pct'))
    st.caption(f'Factor categories can overlap. Injury-share rankings require {support} valid records. Recorded contributing factors do not establish causation.')
    outcomes = d['severity'].sum(numeric_only=True)
    left, right = st.columns(2)
    left.metric('Recorded fatal collisions', f'{outcomes.fatal_crashes:,.0f}')
    right.metric('Crashes involving multiple injuries', f'{outcomes.multiple_injuries:,.0f}')
    st.caption('Fatal and nonfatal casualty outcomes are explored separately in the dashboard; the dataset does not contain clinical severity grades.')
    st.subheader('Can collision characteristics help distinguish injury involvement?')
    models()
    st.divider()
    st.header('5. The same distinction appears on the map')
    maps(d['geo'], d['coverage'])
    st.write('Compare the locations with the most reported crashes against those with the highest injury share. These are different measures, even within the same geographic grid.')
    st.header('What can we conclude?')
    st.write('**Frequency and injury involvement answer different questions.** They sometimes agree, but the annual, hourly and geographic comparisons show why they cannot be used interchangeably. Without traffic, pedestrian and cycling exposure data, neither measure establishes how dangerous a trip or location is.')
    st.write('Use Explore It Yourself to compare a particular borough, year range, contributing factor or road-user outcome.')

def explore():
    st.header('Explore It Yourself')
    st.write('Select a time period and borough coverage. All descriptive views below recalculate from original counts; the model evaluation remains fixed to its original held-out years.')
    with st.sidebar:
        if st.button('Reset exploration filters'):
            for k in ['year_filter', 'scope_filter', 'borough_filter', 'factor_metric', 'factor_limit', 'map_metric', 'explore_topic']:
                st.session_state.pop(k, None)
        yr = st.slider('Year range', years[0], years[1], years, key='year_filter')
        scope = st.radio('Borough coverage', ['All records', 'Five known boroughs', 'Select boroughs', 'Unknown borough only'], key='scope_filter')
        allowed = all_boroughs if scope == 'All records' else BOROUGHS if scope == 'Five known boroughs' else ['UNKNOWN'] if scope == 'Unknown borough only' else st.multiselect('Boroughs', BOROUGHS, default=['BROOKLYN'], key='borough_filter')
    if not allowed:
        st.info('Select at least one borough.')
        return
    a = subset(d['annual'], yr, allowed)
    if a.empty:
        st.info('No crashes match these filters.')
        return
    st.caption(f'{yr[0]}–{yr[1]} · {scope}' + (': ' + ', '.join(allowed).title() if scope == 'Select boroughs' else ''))
    metrics(a)
    view = st.radio('Explore by topic', ['Annual & borough', 'Weekday & hour', 'Factors & outcomes', 'Geography', 'Model evaluation'], horizontal=True, key='explore_topic')
    if view == 'Annual & borough':
        yearly = aggregate(a, ['year'])
        paired(yearly, ch.annual)
        chart(ch.composition(yearly))
        b = aggregate(a.loc[a.borough.isin(BOROUGHS)], ['borough'])
        if not b.empty:
            paired(b, ch.borough)
            trends = aggregate(a.loc[a.borough.isin(BOROUGHS)], ['year', 'borough'])
            chart(ch.style(px.line(trends, x='year', y='injury_pct', color='borough', markers=True, labels={'year': 'Year', 'injury_pct': 'Injury share (%)', 'borough': 'Borough'}, title='Borough injury share over time')))
        else:
            st.info('No recognized boroughs in this selection; borough rankings are unavailable.')
        st.download_button('Download filtered annual summary', yearly.to_csv(index=False).encode('utf-8'), 'selected_annual.csv', 'text/csv')
    elif view == 'Weekday & hour':
        t = time_grid(subset(d['hourly'], yr, allowed), d['calendar'], yr)
        time_view(t)
        st.download_button('Download filtered weekday/hour summary', t.to_csv(index=False).encode('utf-8'), 'selected_hours.csv', 'text/csv')
    elif view == 'Factors & outcomes':
        measure = st.radio('Rank factors by', ['Reported crashes', 'Injury share', 'Fatal collision share'], horizontal=True, key='factor_metric')
        limit = st.slider('Number of factors', 5, 20, 10, key='factor_limit')
        factor_view(subset(d['factors'], yr, allowed), subset(d['factor_coverage'], yr, allowed), {'Reported crashes': 'crashes', 'Injury share': 'injury_pct', 'Fatal collision share': 'fatal_pct'}[measure], limit)
        severity_view(subset(d['severity'], yr, allowed))
    elif view == 'Geography':
        measures = {'Injury-involving share': 'injury_pct', 'Pedestrian or cyclist injury share': 'road_user_pct', 'Pedestrian or cyclist injury count': 'road_user_crashes', 'Pedestrian injury count': 'pedestrian_crashes', 'Cyclist injury count': 'cyclist_crashes'}
        selected = st.selectbox('Compare collision volume against', list(measures), key='map_metric')
        geography = subset(d['geo'], yr, allowed)
        coverage = subset(d['coverage'], yr, allowed)
        maps(geography, coverage, measures[selected])
        st.download_button('Download selected map cell summary', geo_grid(geography).to_csv(index=False).encode('utf-8'), 'selected_map_cells.csv', 'text/csv')
    elif view == 'Model evaluation':
        st.info('Full-study model evaluation. Year and borough filters do not retrain or change the held-out model results.')
        models(True)

def methods():
    st.header('Data & Methods')
    st.markdown('[NYPD Motor Vehicle Collisions–Crashes, NYC Open Data](' + facts['source_url'] + ')')
    st.write(f"{facts['source_rows']:,} source rows were read and {facts['retained_crashes']:,} eligible collisions from 2017–2025 were retained. No row sampling was used. The analysis selected 18 of the 29 source fields and checked duplicate IDs, dates, times, injury counts, boroughs and coordinates.")
    st.subheader('What the measurements mean')
    st.latex('\\mathrm{Injury\\ share}=100\\times\\frac{\\mathrm{crashes\\ with\\ at\\ least\\ one\\ injury}}{\\mathrm{crashes\\ with\\ valid\\ injury\\ counts}}')
    st.write('An injury-involving crash counts once, even when several people are injured. Hourly frequency is divided by the number of calendar occurrences of each weekday. Fatal collisions are distinguished from nonfatal injury crashes in the casualty outcome analysis.')
    st.subheader('Missing information')
    a, b, c = st.columns(3)
    a.metric('Missing borough', f"{facts['unknown_borough_pct']:.2f}%")
    b.metric('Usable coordinates', f"{facts['coordinate_coverage_pct']:.2f}%")
    c.metric('Missing overall injury count', f"{facts['retained_crashes'] - facts['valid_injury']:,}")
    st.write('Unknown borough records remain in citywide summaries. Invalid injury counts are excluded from injury-share denominators. Unusable coordinates are excluded from maps only. Unusual injury counts and subgroup discrepancies are flagged rather than automatically discarded.')
    known = d['annual'].assign(status=np.where(d['annual'].borough.eq('UNKNOWN'), 'Unknown borough', 'Known borough'))
    known = aggregate(known, ['year', 'status'])
    chart(ch.style(px.line(known, x='year', y='injury_pct', color='status', markers=True, labels={'year': 'Year', 'injury_pct': 'Injury share (%)', 'status': 'Borough recording'}, title='Injury share by borough recording status')))
    st.subheader('Geographic comparisons')
    st.write(f'Coordinates are screened using a broad rectangular NYC bounding box, then rounded to 0.01° cells. These are not official neighborhood boundaries or intersections. Shares with fewer than {support} valid records are excluded from the comparative maps and hourly rankings.')
    st.subheader('Classification')
    st.write('The models classify injury involvement conditional on a reported crash. A training-prevalence baseline is compared with logistic regression using borough, weekday and hour, then an expanded model including recorded contributing factors and vehicle types. Training uses 2017–2023; evaluation uses 2024–2025. Encoders are fitted on training records only. Direct injury and fatality counts are excluded from predictors. The expanded model uses retrospective information and is not a pre-crash prediction tool.')
    st.subheader('Limitations')
    st.write('The dataset does not capture every incident or provide traffic exposure. Reporting practices and traffic composition may change over time. Counts and shares cannot establish individual travel risk or causal effects. Recorded casualty outcomes do not measure clinical injury severity.')
    with st.expander('Data quality and validation'):
        st.dataframe(d['data_quality'], hide_index=True, use_container_width=True)
        st.caption(f"{facts['validation_checks_passed']} notebook validation checks passed.")
        st.dataframe(d['validation_checks'], hide_index=True, use_container_width=True)
        st.download_button('Download validation summary', d['validation_checks'].to_csv(index=False).encode('utf-8'), 'validation_checks.csv', 'text/csv')
st.title('New York City Collision Data Story')
st.caption('Crash Frequency and Injury Involvement in New York City, 2017–2025')
st.sidebar.caption('Brandon Imhof · SUNY Old Westbury · CS7510')
page = st.sidebar.radio('Navigate', ['The Story', 'Explore It Yourself', 'Data & Methods'])
if page == 'The Story':
    story()
elif page == 'Explore It Yourself':
    explore()
else:
    methods()
st.divider()
st.caption('Source: NYPD Motor Vehicle Collisions–Crashes, NYC Open Data. Counts and injury shares are not exposure-adjusted risk.')
