"""Read the three Bloomberg workbooks into pickles (analisi.pkl, quant.pkl)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import openpyxl, os, pandas as pd, numpy as np
d=str(RAW_BBG)+'/'
f=[f for f in os.listdir(d) if 'Monitor' in f][0]
wb=openpyxl.load_workbook(d+f,read_only=True,data_only=True)
ws=wb['Analisi']
rows=list(ws.iter_rows(min_row=4,values_only=True))
hdr=rows[0]; data=rows[2:]
df=pd.DataFrame(data,columns=[h if h else f'c{i}' for i,h in enumerate(hdr)])
df=df[df['Data'].notna()].set_index('Data')
df=df.apply(pd.to_numeric,errors='coerce')
df.index=pd.to_datetime(df.index)
df.to_pickle('analisi.pkl')
# ETF flows from Quant
f=[f for f in os.listdir(d) if 'Quant' in f][0]
wb=openpyxl.load_workbook(d+f,read_only=True,data_only=True)
def blocks(name,fields_row=2):
    ws=wb[name]; R=list(ws.iter_rows(values_only=True))
    t=R[0]; fl=R[1]; out={}
    i=0
    while i<len(t):
        if t[i]:
            j=i+1; cols=[]
            while j<len(t) and fl[j]: cols.append((j,fl[j])); j+=1
            dates=[r[i] for r in R[2:]]
            for j2,fn in cols:
                s=pd.Series([r[j2] for r in R[2:]],index=dates)
                s=s[[isinstance(x,__import__('datetime').datetime) for x in s.index]]
                s=pd.to_numeric(s,errors='coerce').dropna()
                s.index=pd.to_datetime(s.index); s=s[~s.index.duplicated()]
                out[(t[i],fn)]=s.sort_index()
            i=j
        else: i+=1
    return out
q={}
for n in ['ETF_Flows','Vol','Cash_Indices','Equity','Macro_Daily','Macro_Monthly','CDS_Curve']:
    q[n]=blocks(n)
pd.to_pickle(q,'quant.pkl')
