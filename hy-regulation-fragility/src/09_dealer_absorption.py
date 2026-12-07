"""Dealer positions by regime, in episodes, absorption of ETF flows (Tables 8-10)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd, numpy as np, statsmodels.api as sm, json, warnings; warnings.filterwarnings('ignore')
D=pd.read_pickle('D.pkl'); p=pd.read_pickle('pd.pkl')
Wd=D[D.index.dayofweek==2].copy()            # mercoledì, come i dati NY Fed
Wd=Wd.join(p[['tot']].rename(columns={'tot':'INV'}),how='left')
Wd=Wd.loc['2013-04-01':]
Wd['dINV']=Wd.INV.diff()
Wd['dHY']=Wd['US HY OAS'].diff(); Wd['dlHY']=np.log(Wd['US HY OAS']).diff()*100
Wd['r_spx']=np.log(Wd.SPX).diff()*100
fl=0
for s in ['HYG','JNK','USHY','SHYG','ANGL']:
    nav=Wd[s+'_AUM']/Wd[s+'_SH']; fl=fl+(Wd[s+'_SH'].diff()*nav.shift(1)).fillna(0)
Wd['FLOW']=fl     # $ milioni (AUM in $m)
Wd['stress']=(Wd.VIX.shift(1)>25).astype(float)
def reg(y,X):
    d=pd.concat([y,X],axis=1).dropna()
    return sm.OLS(d.iloc[:,0],sm.add_constant(d.iloc[:,1:])).fit(cov_type='HAC',cov_kwds={'maxlags':4})
out={}
REG=[('2013-04-01','2015-06-30','R1 apr13-giu15'),('2015-07-01','2020-02-14','R2'),('2020-02-15','2026-12-31','R3')]
lev=[];rg=[]
for a,b,n in REG:
    w=Wd.loc[a:b]
    lev.append(dict(regime=n,media=round(w.INV.mean()),mediana=round(w.INV.median()),p10=round(w.INV.quantile(.1)),sett_negative=int((w.INV<0).sum()),N=int(w.INV.notna().sum())))
    m=reg(w.dINV,w[['dHY','FLOW']])
    rg.append(dict(regime=n,dINV_per_100bp=round(m.params.dHY*100),t=round(m.tvalues.dHY,1),dINV_per_1bn_flow=round(m.params.FLOW*1000),t_f=round(m.tvalues.FLOW,1),N=int(m.nobs)))
out['livelli']=lev; out['assorbimento']=rg
print(pd.DataFrame(lev)); print(pd.DataFrame(rg))
# per anno
print(Wd.INV.resample('YE').agg(['mean','min']).round())
# episodi
eps={'Petrolio 2015-16':('2015-06-03','2016-02-11'),'Q4 2018':('2018-10-03','2019-01-03'),'Covid 2020':('2020-02-18','2020-03-23'),'Stretta Fed 2022':('2022-01-03','2022-07-05'),'SVB 2023':('2023-03-06','2023-03-24'),'Dazi 2025':('2025-03-24','2025-04-08')}
er=[]
for n,(a,b) in eps.items():
    a=pd.Timestamp(a); b=pd.Timestamp(b)
    i0=Wd.INV.loc[:a].dropna().iloc[-1]; i1=Wd.INV.loc[:b].dropna().iloc[-1]
    w=Wd.loc[a:b]
    after=Wd.INV.loc[b:b+pd.Timedelta(days=60)]
    er.append(dict(episodio=n,inv_inizio=int(i0),inv_picco=int(i1),dINV=int(i1-i0),min_nel_periodo=int(Wd.INV.loc[a:b+pd.Timedelta(days=7)].min()),flussi_ETF_cum=int(w.FLOW.sum()),max_2mesi_dopo=int(after.max())))
out['episodi']=er; print(pd.DataFrame(er).to_string())
# stress vs calmo: correlazione dINV-dHY
for a,b,n in REG:
    w=Wd.loc[a:b]; s=w[w.stress==1]
    if len(s)>5:
        m=reg(s.dINV,s[['dHY','FLOW']]); print(n,'stress',round(m.params.dHY*100),round(m.tvalues.dHY,1),len(s))
Wd[['INV','US HY OAS']].to_csv('inv_weekly.csv')
json.dump(out,open(RESULTS/'09_dealer_absorption.json','w'),indent=1)
