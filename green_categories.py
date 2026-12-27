"""Current constituent cohorts for browsing, never historical membership evidence."""
import json
from pathlib import Path
import pandas as pd
CATEGORIES=['All NSE','Nifty 50','Nifty 100','Nifty 200','Nifty 500']
SOURCE=Path(__file__).resolve().with_name('dashboard.json')

def members(category,path=SOURCE):
    if category not in CATEGORIES:raise ValueError('Unknown stock category')
    path=Path(path)
    if category=='All NSE':return pd.DataFrame({'security_id':pd.Series([],dtype='string')}),{'basis':'ALL_STORED_EQ','observed_on':None,'members':None}
    if not path.exists():raise ValueError('Current category evidence unavailable; no All NSE fallback')
    doc=json.loads(path.read_text());headers=doc['headers']
    if category not in headers or 'ISIN' not in headers:raise ValueError('Category identity fields unavailable')
    flag=headers.index(category);identity=headers.index('ISIN');selected=[];missing=0
    for row in doc['rows']:
        if row[flag] is not True and row[flag]!='Yes':continue
        value=row[identity]
        if isinstance(value,str) and value.strip():selected.append(value.strip())
        else:missing+=1
    ids=sorted(set(selected))
    return pd.DataFrame({'security_id':pd.Series(ids,dtype='string')}),{'basis':'CURRENT_CONSTITUENT_COHORT_NOT_HISTORICAL_MEMBERSHIP','observed_on':doc.get('membership_observed_on'),'members':len(ids),'members_without_identity':missing}
