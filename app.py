import streamlit as st
from src import story, explore, methods
from src.data import verify

st.set_page_config(page_title='New York City Collision Data Story',layout='wide',initial_sidebar_state='expanded')
PAGES = story.SLUGS + ['explore','methods']
LABELS = story.CHAPTERS + ['Explore it yourself','Data and methods']

def navigate(page):
    st.query_params['chapter'] = page
    st.session_state['chapter_menu'] = page

def menu_changed():
    st.query_params['chapter'] = st.session_state['chapter_menu']

page=st.query_params.get('chapter','introduction')
if page not in PAGES: page='introduction'
if st.session_state.get('chapter_menu') != page:
    st.session_state['chapter_menu']=page
st.sidebar.caption('Brandon Imhof · SUNY Old Westbury · CS7510')
st.sidebar.markdown('### Guided story')
st.sidebar.radio('Navigate',PAGES,format_func=lambda p:(f'{PAGES.index(p)+1:02d}. ' if p in story.SLUGS else '')+LABELS[PAGES.index(p)],key='chapter_menu',on_change=menu_changed,label_visibility='collapsed')
st.sidebar.caption('Choose a chapter or use the Previous / Next buttons. Share the current URL to link directly to this chapter.')
st.title('New York City Collision Data Story')
st.caption('Crash Frequency and Injury Involvement in New York City, 2017–2025')
if not verify():
    st.error('The research archive does not match its completion manifest.');st.stop()
if page in story.SLUGS:
    i=story.SLUGS.index(page);story.render(i);st.divider();left,right=st.columns(2)
    if i>0:left.button('← Previous: '+story.CHAPTERS[i-1],on_click=navigate,args=(PAGES[i-1],))
    right.button('Next: '+LABELS[i+1]+' →',on_click=navigate,args=(PAGES[i+1],),type='primary')
elif page=='explore':explore.render()
else:methods.render()
st.divider();st.caption('NYPD Motor Vehicle Collisions–Crashes · NYC Open Data · Study period 2017–2025')
