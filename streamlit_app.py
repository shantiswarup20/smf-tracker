import streamlit as st
st.set_page_config(page_title='SMF Tracker',layout='wide')
st.title('SMF Tracker')
mode=st.radio('View',['Daily score matrix','Green-streak investment research'],horizontal=True,index=1 if st.query_params.get('view')=='greens' else 0)
if mode=='Daily score matrix':
    from public_matrix_ui import render
else:
    from green_position_ui import render
render()
