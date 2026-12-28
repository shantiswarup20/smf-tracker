from pathlib import Path
import streamlit as st

st.set_page_config(page_title='SMF Tracker', layout='wide')
st.title('SMF Tracker')
views = {'daily': 'Daily score matrix', 'greens': 'Green-streak investment research',
         'research': 'Research library'}
mode = st.radio('View', list(views.values()), horizontal=True,
                index=list(views.values()).index(views.get(st.query_params.get('view'), views['daily'])))
if mode == views['daily']:
    from public_matrix_ui import render
    render()
elif mode == views['greens']:
    from green_position_ui import render
    render()
else:
    editions = {'3': 'V3.0 · The first 63 sessions and the 20-stock limit',
                '2': 'V2.1 · Five greens, three different markets',
                '1': 'V1.0 · What separated a 50% gain from a 20% fall?'}
    version = st.selectbox('Research edition', list(editions), format_func=editions.get,
                           index={'1': 2, '2': 1}.get(st.query_params.get('version'), 0))
    if st.query_params.get('version') != version or st.query_params.get('view') != 'research':
        st.query_params.update(view='research', version=version)
    name = {'1':'smf_v1_0.html', '2':'smf_v2_1.html', '3':'smf_v3_0.html'}[version]
    report = Path(__file__).with_name(name).read_bytes()
    if version == '1':
        st.warning('Archived only. Missing exclusion reasons reduced this original sample. Use V2.1 or V3.0 for corrected research.')
    st.caption('V3.0 and V2.1 use reconstructed historical membership. V1.0 used a fixed list. The results cover different samples.')
    st.download_button('Download this edition for offline reading', report, file_name=name,
                       mime='text/html', on_click='ignore')
    # Keep linked headings in the same frame, including on mobile.
    navigation = """<script>document.addEventListener('click',function(e){
    const a=e.target.closest('a'); if(!a)return;
    const ref=a.getAttribute('href') || '';
    if(ref.startsWith('#')){const dst=document.getElementById(ref.slice(1));
    if(dst){e.preventDefault();dst.scrollIntoView({block:'start'});}}
    else if(ref.startsWith('https://')){a.target='_blank';a.rel='noopener noreferrer'}
    });</script>"""
    doc = (report.decode().replace('</body>', navigation + '</body>') if b'</body>' in report
         else report.decode() + navigation)
    if hasattr(st, 'iframe'):
        st.iframe(doc, height=850)
    else:
        from streamlit.components.v1 import html
        html(doc, height=850, scrolling=True)
