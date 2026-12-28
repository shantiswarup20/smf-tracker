from pathlib import Path
import streamlit as st

st.set_page_config(page_title='SMF Tracker', layout='wide')
st.title('SMF Tracker')
if st.query_params.get('view') in ('research','greens'):
    st.warning('Green-streak results are being corrected. A missing exclusion reason incorrectly removed some eligible signals. Please wait for V2.1 before using the results.')
views = {'daily': 'Daily score matrix', 'greens': 'Green-streak investment research',
         'research': 'Research library'}
mode = st.radio('View', list(views.values()), horizontal=True,
                index=list(views.values()).index(views.get(st.query_params.get('view'), views['daily'])))
if mode == views['daily']:
    from public_matrix_ui import render
    render()
elif mode == views['greens']:
    st.warning('Recalculation in progress. The old research sample is incomplete.')
    from green_position_ui import render
    render()
else:
    st.warning('V2.0 has been withdrawn for a signal-count correction. V1.0 is retained as an incomplete historical reference.')
    editions = {
                '1': 'V1.0 · What separated a 50% gain from a 20% fall?'}
    version = st.selectbox('Research edition', list(editions), format_func=editions.get,
                           index=0)
    if st.query_params.get('version') != version or st.query_params.get('view') != 'research':
        st.query_params.update(view='research', version=version)
    name = f'smf_v{version}_0.html'
    report = Path(__file__).with_name(name).read_bytes()
    st.caption('V2.0 uses reconstructed historical membership. V1.0 used a fixed list. The results cover different samples.')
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
