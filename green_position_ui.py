"""Research browser using derived position files; does not need the market database."""
import datetime as dt
import json
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import streamlit as st
from green_categories import CATEGORIES,members
OUT = Path(__file__).resolve().parent


def render():
    st.subheader('Green-streak investment research')
    # Deliberately first, so a category cannot disappear below a long preamble.
    left,right=st.columns(2)
    category=left.selectbox('Stock category',CATEGORIES,index=3,key='position_category')
    threshold=right.selectbox('At least this many consecutive green sessions',[5,6],key='position_threshold')
    st.caption('One uninterrupted run counts once. Eight green days give one signal in the five-day study, and one in the separate six-day study. Entry is the next market session opening price.')
    try:ids,meta=members(category)
    except ValueError as exc:st.error(str(exc));return
    if category!='All NSE':
        st.warning(f"Current {category} members observed {meta['observed_on']}; their earlier histories are shown. This is not verified historical index membership and favours companies still in today’s list.")
    if not (OUT/'summary.json').exists():
        st.error('Research files are unavailable.')
        return
    summary=json.loads((OUT/'summary.json').read_text())
    a,b,c=st.columns(3)
    months=a.selectbox('Holding period, calendar months',[1,2,3,6,12],index=4)
    variant=b.selectbox('Later separate streak while already held',['Original purchase only','Add 50% on later streaks'])
    measurement=c.selectbox('Return curve',['At holding-period close','Highest wealth within holding period','Worst fall from money invested'])
    search=st.text_input('Search stock or security identity',key='position_search').strip()
    d1,d2=st.columns(2)
    first_date=d1.date_input('First signal date',value=dt.date(2005,1,3),key='position_from')
    last_date=d2.date_input('Last signal date',value=dt.date.fromisoformat(summary['source_cutoff']),key='position_to')
    if first_date>last_date:st.error('First date must not be after last date.');return
    st.caption(f"Data through {summary['source_cutoff']}. The original exit date stays fixed after an addition. Each addition is half the original purchase amount, not half the growing position. Dividends are held as cash; no fees, tax or guaranteed fills.")
    st.info('Known explicit splits, bonuses and cash dividend entitlements are handled. Ambiguous company actions, missing history and unresolved identities stay visible but are excluded from completed-return curves. Raw SMF signal windows crossing share changes are excluded; this is not yet a fully adjusted 20-year study.')
    path=OUT/'positions.parquet'
    def connect():
        con=duckdb.connect(':memory:');con.execute('SET threads=2');con.register('category_members',ids)
        con.read_parquet(str(path)).create_view('positions')
        return con
    where='threshold=? AND horizon_months=? AND variant=? AND signal_date BETWEEN ? AND ?';params=[threshold,months,variant,first_date,last_date]
    if category!='All NSE':where+=' AND security_id IN (SELECT security_id FROM category_members)'
    if search:where+=' AND (contains(lower(symbol),lower(?)) OR contains(lower(security_id),lower(?)))';params += [search,search]
    with connect() as con:
        counts=con.execute('SELECT status,count(*) holdings FROM positions WHERE '+where+' GROUP BY 1 ORDER BY 2 DESC',params).df()
        total=int(counts.holdings.sum());available=int(counts.loc[counts.status.eq('AVAILABLE'),'holdings'].sum())
        metrics=con.execute('SELECT count(DISTINCT security_id),sum(qualifying_streaks),sum(additions) FROM positions WHERE '+where,params).fetchone()
    a,b,c,d=st.columns(4);a.metric('Separate holdings',total);b.metric('Completed usable holdings',available);c.metric('Securities',metrics[0]);d.metric('Additional purchases',int(metrics[2] or 0))
    st.caption(f"{int(metrics[1] or 0):,} separate qualifying streaks grouped into these holdings. Both variants use the same holding groups. Each threshold and holding period is a separate study; do not add their counts together.")
    with st.expander('Unavailable results and reasons',expanded=available==0):st.dataframe(counts,hide_index=True,width='stretch')
    column={'At holding-period close':'close_return_pct','Highest wealth within holding period':'peak_return_pct','Worst fall from money invested':'worst_fall_pct'}[measurement]
    with connect() as con:
        dist=con.execute(f'SELECT cast(floor({column}/5)*5 AS INTEGER) lower_bound,count(*) holdings FROM positions WHERE '+where+f" AND status='AVAILABLE' AND isfinite({column}) GROUP BY 1 ORDER BY 1",params).df()
        reached=con.execute('SELECT '+column+' AS measured_return FROM positions WHERE '+where+" AND status='AVAILABLE' AND isfinite("+column+')',params).df()
    if not dist.empty:
        # Complete zero bins so the curve never joins across omitted ranges.
        bins=np.arange(int(dist.lower_bound.min()),int(dist.lower_bound.max())+5,5)
        curve=dist.set_index('lower_bound').reindex(bins,fill_value=0).rename_axis('Return bracket starts at %')
        st.subheader('How many holdings fell into each 5% bracket?')
        st.line_chart(curve.holdings)
        table=curve.reset_index();table['Bracket']=[f'[{n}%, {n+5}%)' for n in bins]
        table['Share %']=table.holdings/available*100
        st.dataframe(table[['Bracket','holdings','Share %']],hide_index=True,width='stretch')
        st.download_button('Download return buckets',table.assign(category=category,threshold=threshold,horizon_months=months,variant=variant,measurement=measurement).to_csv(index=False),'green_position_buckets.csv','text/csv')
        if measurement!='Worst fall from money invested':
            levels=[0,5,10,15,20,25,30,40,50,75,100,150,200]
            reach=pd.DataFrame({'Gain at least %':levels,'Holdings':[int(reached.measured_return.ge(n).sum()) for n in levels]})
            reach['Share %']=reach.Holdings/available*100
            st.subheader('How many finished above each gain level?' if measurement=='At holding-period close' else 'How many reached each gain level?')
            st.line_chart(reach.set_index('Gain at least %').Holdings);st.dataframe(reach,hide_index=True,width='stretch')
    st.caption('Highest wealth uses each day’s high; it is not an exit you could have known in advance. Worst fall uses each day’s low, relative to money contributed by that date. Closing-wealth drawdown is a separate close-to-close measure. Available-only curves may favour survivors; inspect the excluded counts.')
    order=st.selectbox('Sort holdings by',['signal_date','symbol','close_return_pct','peak_return_pct','worst_fall_pct','additions'])
    ascending=st.checkbox('Ascending order',value=False,key='position_sort_ascending')
    page=st.number_input('Holdings page, 100 rows',min_value=1,max_value=max(1,(total+99)//100),value=1,key='position_page')
    sql='SELECT * FROM positions WHERE '+where+' ORDER BY '+order+(' ASC' if ascending else ' DESC')+' NULLS LAST,security_id,entry_date'
    with connect() as con:detail=con.execute(sql+' LIMIT 100 OFFSET ?',params+[(page-1)*100]).df()
    st.dataframe(detail,hide_index=True,width='stretch',column_config={'symbol':st.column_config.TextColumn('Stock',pinned=True)})
    if st.button('Prepare filtered holdings download'):
        with connect() as con:export=con.execute(sql,params).df()
        st.download_button('Download all filtered holdings',export.to_csv(index=False),'green_holdings.csv','text/csv')
    if not detail.empty:
        chosen=st.selectbox('Inspect purchases for a holding',detail.position_id.tolist())
        with duckdb.connect(':memory:') as con:
            trades=con.execute('SELECT * FROM read_parquet(?) WHERE position_id=? AND variant=? ORDER BY entry_date',[str(OUT/'tickets.parquet'),chosen,variant]).df()
        st.caption('Contribution 1 means the original purchase amount; 0.5 means half of it. For an original ₹10,000 purchase, each addition is ₹5,000. Shares are hypothetical fractions, so these returns scale to other purchase amounts.')
        st.dataframe(trades,hide_index=True,width='stretch')
    with st.expander('Signals excluded before opening or adding to a holding'):
        clause='threshold=? AND horizon_months=? AND signal_date BETWEEN ? AND ?';args=[threshold,months,first_date,last_date]
        if category!='All NSE':clause+=' AND security_id IN (SELECT security_id FROM category_members)'
        if search:clause+=' AND (contains(lower(symbol),lower(?)) OR contains(lower(security_id),lower(?)))';args += [search,search]
        with connect() as con:
            excluded=con.execute('SELECT reason,count(*) signals FROM read_parquet(?) WHERE '+clause+' GROUP BY 1',[str(OUT/'excluded_signals.parquet'),*args]).df()
        st.dataframe(excluded,hide_index=True,width='stretch')
        st.caption('These raw-score windows crossed a share change or an unexplained price-reference reset. They are left out until the SMF inputs can be adjusted reliably, rather than treating a split as a trading signal.')
    with st.expander('Exact rules and current limitations'):st.json(summary)
