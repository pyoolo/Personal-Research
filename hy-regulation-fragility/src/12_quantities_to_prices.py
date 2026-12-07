"""Dealer inventories and prices (Table 17)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd,numpy as np,statsmodels.api as sm,json,warnings;warnings.filterwarnings('ignore')
D=pd.read_pickle('D.pkl'); P=pd.read_pickle('pd_all.pkl')
W=D[D.index.dayofweek==2].copy().join(P,how='left').loc['2013-04-01':]
W['dlHY']=np.log(W['US HY OAS']).diff()*100; W['dlIG']=np.log(W['US IG corporate OAS']).diff()*100
W['r_spx']=np.log(W.SPX).diff()*100; W['dUST']=W.UST10.diff()*100; W['dVIX']=W.VIX.diff()
fl=0;aum=0
for s in ['HYG','JNK','USHY','SHYG','ANGL']:
    nav=W[s+'_AUM']/W[s+'_SH']; fl=fl+(W[s+'_SH'].diff()*nav.shift(1)).fillna(0); aum=aum+W[s+'_AUM'].shift(1).fillna(0)
W['flow']=fl/aum*100; W['out']=-np.minimum(W.flow,0)   # deflusso in % attivi (positivo)
W['INV13']=W.HY.rolling(13,min_periods=8).mean().shift(1)   # capacità recente, nota prima della settimana
W['low']=(W.INV13<W.INV13.median()).astype(float)
W['dINV']=W.HY.diff()/1000   # mld
W['dBAS']=W.BASIS_HY.diff(); W['dCDX']=W.CDXHY.diff(); W['dPD']=W.HYG_PD.diff()
W['stress']=(W.VIX.shift(1)>25).astype(float)
def reg(y,X):
    d=pd.concat([y,X],axis=1).dropna()
    return sm.OLS(d.iloc[:,0],sm.add_constant(d.iloc[:,1:])).fit(cov_type='HAC',cov_kwds={'maxlags':4})
out={}
# A. impatto dei deflussi sullo spread HY, condizionato alla capacità dei dealer
W['out_low']=W.out*W.low
m=reg(W.dlHY,W[['out','out_low','low','r_spx','dUST']])
out['A']=dict(out=round(m.params.out,2),t=round(m.tvalues.out,1),out_low=round(m.params.out_low,2),t2=round(m.tvalues.out_low,1),N=int(m.nobs),mediana_INV13=round(W.INV13.median()))
# variante continua: inventario in mld
W['out_inv']=W.out*(W.INV13/1000)
m2=reg(W.dlHY,W[['out','out_inv','INV13','r_spx','dUST']])
out['A_cont']=dict(out=round(m2.params.out,2),out_x_inv=round(m2.params.out_inv,2),t=round(m2.tvalues.out_inv,1))
# lo stesso per IG come placebo (IG non dipende dagli ETF HY)
W['dlIG_']=W.dlIG
m3=reg(W.dlIG,W[['out','out_low','low','r_spx','dUST']])
out['A_placebo_IG']=dict(out=round(m3.params.out,2),out_low=round(m3.params.out_low,2),t2=round(m3.tvalues.out_low,1))
# B. base cash-CDS e vendite dei dealer
m4=reg(W.dBAS,W[['dINV','dCDX','r_spx']])
out['B']=dict(bp_base_per_1mld_venduto=round(-m4.params.dINV,1),t=round(m4.tvalues.dINV,1),N=int(m4.nobs))
# B2 in stress
s=W[W.stress==1]; m5=reg(s.dBAS,s[['dINV','dCDX','r_spx']])
out['B_stress']=dict(bp=round(-m5.params.dINV,1),t=round(m5.tvalues.dINV,1),N=int(m5.nobs))
# C. sconto HYG e vendite dei dealer (Pan-Zeng)
m6=reg(W.dPD,W[['dINV','r_spx','dlHY']])
out['C']=dict(punti_PD_per_1mld=round(m6.params.dINV,3),t=round(m6.tvalues.dINV,1))
# D. le vendite dei dealer anticipano allargamenti la settimana dopo?
W['L_dINV']=W.dINV.shift(1); W['L_dlHY']=W.dlHY.shift(1)
m7=reg(W.dlHY,W[['L_dINV','L_dlHY','r_spx','dUST']])
out['D']=dict(L_dINV=round(m7.params.L_dINV,2),t=round(m7.tvalues.L_dINV,1))
for k,v in out.items(): print(k,v)
# tabella descrittiva: impatto per gruppi
for g,n in [(0,'alta'),(1,'bassa')]:
    w=W[W.low==g]; mm=reg(w.dlHY,w[['out','r_spx','dUST']]); print(n,round(mm.params.out,2),round(mm.tvalues.out,1),int(mm.nobs))
json.dump(out,open(RESULTS/'12_quantities_to_prices.json','w'),indent=1)
print('--- robustezza per periodo')
for a,b in [('2013-04-01','2020-02-14'),('2020-02-15','2026-12-31')]:
    w=W.loc[a:b]
    m7=reg(w.dlHY,w[['L_dINV','L_dlHY','r_spx','dUST']]); m4=reg(w.dBAS,w[['dINV','dCDX','r_spx']]); m6=reg(w.dPD,w[['dINV','r_spx','dlHY']])
    print(a[:4],'D',round(m7.params.L_dINV,2),round(m7.tvalues.L_dINV,1),'B',round(m4.params.dINV,1),round(m4.tvalues.dINV,1),'C',round(m6.params.dINV,3),round(m6.tvalues.dINV,1),int(m7.nobs))
# D senza la settimana covid
w=W.drop(W.loc['2020-03-01':'2020-04-30'].index)
m7=reg(w.dlHY,w[['L_dINV','L_dlHY','r_spx','dUST']]); print('D senza mar-apr 2020',round(m7.params.L_dINV,2),round(m7.tvalues.L_dINV,1))
m4=reg(w.dBAS,w[['dINV','dCDX','r_spx']]); print('B senza mar-apr 2020',round(m4.params.dINV,1),round(m4.tvalues.dINV,1))
