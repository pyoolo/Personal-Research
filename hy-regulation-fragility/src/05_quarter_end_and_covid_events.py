"""Quarter-end test and 2020 event study (Table 14)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd, numpy as np, statsmodels.api as sm, json, warnings; warnings.filterwarnings('ignore')
D=pd.read_pickle('D.pkl'); out={}
def reg(y,X,lags=5):
    d=pd.concat([y,X],axis=1).dropna()
    return sm.OLS(d.iloc[:,0],sm.add_constant(d.iloc[:,1:])).fit(cov_type='HAC',cov_kwds={'maxlags':lags})
# ---- T4 fine trimestre: ultimi 3 giorni lavorativi del trimestre
d=D.copy(); idx=d.index
qe=pd.Series(idx.to_period('Q'),index=idx)
pos=d.groupby(qe).cumcount(ascending=False)  # 0 = ultimo giorno del trimestre
d['QE']=(pos<=2).astype(float)
d['YE']=((pos<=2)&(idx.month==12)).astype(float)
res=[]
for v in ['HYG_PD','JNK_PD','LQD_PD','BKLN_PD','IHYG_PD','IEAC_PD','BASIS_HY','BASIS_IG']:
    s=d[v]; dev=s-s.rolling(40,min_periods=20).median().shift(5)   # scarto da mediana recente
    for a,b,n in [('2007-01-01','2014-12-31','pre-2015'),('2015-01-01','2026-12-31','2015-26')]:
        x=pd.concat([dev,d[['QE','YE']]],axis=1).loc[a:b].dropna()
        if len(x)<200: continue
        m=reg(x.iloc[:,0],x[['QE','YE']])
        res.append(dict(serie=v,periodo=n,QE=round(m.params.QE,3),t_QE=round(m.tvalues.QE,1),YE_extra=round(m.params.YE,3),t_YE=round(m.tvalues.YE,1),N=int(m.nobs)))
T4=pd.DataFrame(res); print(T4.to_string()); out['T4_quarter_end']=res
# ---- T8 event study Covid (cambi giornalieri)
ev={'2020-03-23':'Fed annuncia PMCCF/SMCCF (solo IG)','2020-04-01':'Esenzione SLR (Treasury e riserve)','2020-04-09':'SMCCF esteso a fallen angels ed ETF HY','2020-05-12':'Inizio acquisti di ETF'}
cols=['US HY OAS','US IG corporate OAS','Pan-Euro HY OAS','CDXHY','BASIS_HY','HYG_PD','JNK_PD','LQD_PD','BKLN_PD','SPX','VIX']
ch=D[cols].diff(); ch['SPX']=np.log(D.SPX).diff()*100
# cambi a 2 giorni (t-1 -> t+1)
rows=[]
for e,n in ev.items():
    t=pd.Timestamp(e); i=D.index.get_indexer([t])[0]
    r={'data':e,'evento':n}
    for c in cols:
        a=D[c].iloc[i-1]; b=D[c].iloc[i+1]
        r[c]=round((np.log(b/a)*100) if c=='SPX' else (b-a),2)
    rows.append(r)
T8=pd.DataFrame(rows); print(T8.to_string()); out['T8_eventi_2020']=rows
# serie giornaliera mar-giu 2020 per grafico
D.loc['2020-02-14':'2020-06-30',['US HY OAS','US IG corporate OAS','CDXHY','BASIS_HY','HYG_PD','LQD_PD','JNK_PD']].to_csv('covid_daily.csv')
json.dump(out,open(RESULTS/'05_quarter_end_and_covid_events.json','w'),indent=1)
