"""Stress-episode statistics (Table 5)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd, numpy as np, statsmodels.api as sm, json, warnings; warnings.filterwarnings('ignore')
D=pd.read_pickle('D.pkl')
R={}
# ---------- 1. Episodi di stress ----------
eps={'Crisi Lehman (2008)':('2008-08-15','2008-12-31'),'Crisi euro/flash crash (2010)':('2010-04-15','2010-07-15'),
'Downgrade USA/euro (2011)':('2011-07-01','2011-10-31'),'Taper tantrum (2013)':('2013-05-01','2013-07-31'),
'Petrolio (2015-16)':('2015-05-01','2016-02-29'),'Q4 2018':('2018-10-01','2019-01-15'),'Covid (2020)':('2020-02-14','2020-04-30'),
'Stretta Fed (2022)':('2022-01-01','2022-10-31'),'SVB (2023)':('2023-03-01','2023-04-15'),'Dazi (2025)':('2025-03-15','2025-05-15')}
rows=[]
for n,(a,b) in eps.items():
    w=D.loc[a:b]; hy=w['US HY OAS'].dropna()
    pk=hy.idxmax(); st=hy.loc[:pk].idxmin()
    seg=D.loc[st:pk]
    dspx=(D['SPX'].asof(pk)/D['SPX'].asof(st)-1)*100
    dhy=hy[pk]-hy[st]; dig=D['US IG corporate OAS'].asof(pk)-D['US IG corporate OAS'].asof(st)
    dehy=D['Pan-Euro HY OAS'].asof(pk)-D['Pan-Euro HY OAS'].asof(st)
    dvix=D['VIX'].asof(pk)-D['VIX'].asof(st)
    # recupero: giorni per riassorbire metà dell'allargamento
    after=D['US HY OAS'].loc[pk:].dropna(); half=hy[pk]-dhy/2
    rec=after[after<=half]; drec=(rec.index[0]-pk).days if len(rec) else np.nan
    # rendimento HY in eccesso sui Treasury nei 3 mesi dopo il picco
    t3=pk+pd.Timedelta(days=91)
    ex3=((D['HYTR'].asof(t3)/D['HYTR'].asof(pk))-(D['UST_TR'].asof(t3)/D['UST_TR'].asof(pk)))*100
    rows.append(dict(episodio=n,inizio=st.date().isoformat(),picco=pk.date().isoformat(),giorni=(pk-st).days,
        dHY=round(dhy),dIG=round(dig),dEHY=round(dehy),dSPX=round(dspx,1),dVIX=round(dvix,1),
        HY_per_1pc_SPX=round(-dhy/dspx,1) if dspx<-1 else np.nan, HY_su_IG=round(dhy/dig,2) if dig>0 else np.nan,
        min_HYG_PD=round(seg['HYG_PD'].min(),2), min_LQD_PD=round(seg['LQD_PD'].min(),2),
        dBasisHY=round(seg['BASIS_HY'].iloc[-1]-seg['BASIS_HY'].iloc[0]) if seg['BASIS_HY'].notna().sum()>2 else np.nan,
        giorni_meta_recupero=drec, exret_3m_dopo_picco=round(ex3,1)))
E=pd.DataFrame(rows); R['episodi']=E.to_dict('records'); print(E.to_string())
E.to_csv(RESULTS/'03_episodes.csv',index=False)
json.dump(R,open(RESULTS/'03_episodes.json','w'),default=str,indent=1)
