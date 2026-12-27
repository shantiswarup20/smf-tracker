"""Read-only browser for the existing bounded daily score export; no SMF recalculation."""
import datetime as dt
import json
from pathlib import Path
import pandas as pd
import streamlit as st
DATA = Path(__file__).resolve().parent


def render():
    path=DATA/'score_matrix.json'
    if not path.exists():st.info('The published score export is not available.');return
    @st.cache_data(show_spinner=False,max_entries=2)
    def load(path,mtime):return json.loads(Path(path).read_text())
    doc=load(str(path),path.stat().st_mtime_ns)
    frame=pd.DataFrame(doc['rows'],columns=doc['headers'])
    categories=['All NSE','Nifty 50','Nifty 100','Nifty 200','Nifty 500','F&O stocks']
    a,b,c=st.columns(3)
    category=a.selectbox('Stock category',categories,key='public_matrix_category')
    dates=sorted(doc['dates']);lo=dt.date.fromisoformat(dates[0]);hi=dt.date.fromisoformat(dates[-1])
    start=b.date_input('From',value=lo,min_value=lo,max_value=hi,key='public_matrix_from')
    end=c.date_input('Through',value=hi,min_value=lo,max_value=hi,key='public_matrix_to')
    if start>end:st.error('From must precede Through.');return
    chosen=[d for d in reversed(dates) if str(start)<=d<=str(end)]
    if not chosen:st.info('No trading sessions in this range.');return
    flag=category
    frame=frame[frame[flag].isin(['Yes',True])]
    search=st.text_input('Search stock or company',key='public_matrix_search').strip()
    if search:frame=frame[frame.Symbol.str.contains(search,case=False,regex=False)|frame.Company.str.contains(search,case=False,regex=False)]
    a,b=st.columns(2)
    sort=a.selectbox('Sort by',['Symbol','Latest EOD (INR)',*chosen],index=2,key='public_matrix_sort')
    ascending=b.checkbox('Ascending',value=False,key='public_matrix_ascending')
    frame=frame.sort_values(sort,ascending=ascending,na_position='last')
    st.caption(f"{len(frame):,} stocks · {len(chosen)} dates · latest EOD {doc['latest_eod_date']} · lists observed {doc['membership_observed_on']}. Screen: latest price ≥ ₹10, market cap ≥ ₹100 crore, no SME; missing market cap hidden. Lists are current, not historical membership.")
    st.caption('This is a dated export, not a live exchange feed. Each viewer filters independently. Only the latest exported year is hosted here; complete history stays in the local database.')
    page=st.number_input('Page, 100 stocks',min_value=1,max_value=max(1,(len(frame)+99)//100),value=1,key='public_matrix_page')
    cols=['Symbol','Latest EOD (INR)','Company',*chosen]
    shown=frame[cols].iloc[(page-1)*100:page*100]
    def colour(v):
        if pd.isna(v):return ''
        return 'background-color:'+('#e5e7eb' if v<=2 else '#93c5fd' if v<=3.4 else '#4ade80' if v<=6 else '#fb923c')+';color:#111827'
    st.dataframe(shown.style.map(colour,subset=chosen).format({d:'{:.2f}' for d in ['Latest EOD (INR)',*chosen]},na_rep=''),hide_index=True,width='stretch',height=700,column_config={'Symbol':st.column_config.TextColumn('Stock',pinned=True),'Latest EOD (INR)':st.column_config.NumberColumn('Latest EOD ₹',pinned=True,format='%.2f')})
    st.download_button('Download filtered scores',frame[cols].to_csv(index=False),'smf_scores.csv','text/csv')
