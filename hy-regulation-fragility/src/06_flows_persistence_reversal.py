"""ETF flows, persistence in stress, reversal, volatility (Tables 11-13)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd, numpy as np, statsmodels.api as sm, json, warnings; warnings.filterwarnings('ignore')
W=pd.read_pickle('W.pkl'); out={}
def reg(y,X,lags=4):
    d=pd.concat([y,X],axis=1).dropna()
    return sm.OLS(d.iloc[:,0],sm.add_constant(d.iloc[:,1:])).fit(cov_type='HAC',cov_kwds={'maxlags':lags})
REG=[('2007-01-01','2010-12-31','R0'),('2011-01-01','2015-06-30','R1'),('2015-07-01','2020-02-14','R2'),('2020-02-15','2026-12-31','R3')]
W['stress']=(W.VIX.shift(1)>25).astype(float)
W['L_dlHY']=W.dlHY.shift(1); W['L_dlHY_st']=W.L_dlHY*W.stress
# T5 persistenza: autocorrelazione condizionata allo stress (spirali di deleveraging)
t5=[]
for a,b,n in REG:
    w=W.loc[a:b]
    m=reg(w.dlHY,w[['L_dlHY','L_dlHY_st','stress','r_spx']])
    t5.append(dict(regime=n,rho_calmo=round(m.params.L_dlHY,2),rho_stress_extra=round(m.params.L_dlHY_st,2),t=round(m.tvalues.L_dlHY_st,1),sett_stress=int(w.stress.sum())))
out['T5_persistenza']=t5; print(pd.DataFrame(t5))
# T6 overshoot/reversal: dopo settimane con ΔHY nel 5% peggiore, variazione cumulata nelle 4 e 13 settimane successive
thr=W.dlHY.quantile(.95); t6=[]
W['f4']=np.log(W['US HY OAS'].shift(-4)/W['US HY OAS'])*100
W['f13']=np.log(W['US HY OAS'].shift(-13)/W['US HY OAS'])*100
W['f4ig']=np.log(W['US IG corporate OAS'].shift(-4)/W['US IG corporate OAS'])*100
W['f13ig']=np.log(W['US IG corporate OAS'].shift(-13)/W['US IG corporate OAS'])*100
W['ex13']=(np.log(W.HYTR.shift(-13)/W.HYTR)-np.log(W.UST_TR.shift(-13)/W.UST_TR))*100
for a,b,n in REG:
    w=W.loc[a:b]; e=w[w.dlHY>=thr]
    t6.append(dict(regime=n,eventi=len(e),shock_medio=round(e.dlHY.mean(),1),dopo4=round(e.f4.mean(),1),dopo13=round(e.f13.mean(),1),IG_dopo13=round(e.f13ig.mean(),1),HY_exret13=round(e.ex13.mean(),1),
                   uncond_exret13=round(w.ex13.mean(),1)))
out['T6_reversal']=t6; print(pd.DataFrame(t6))
# T7 canale volatilità/margini: ΔVIX e ΔMOVE ritardati prevedono ΔHY? e la vol di credito (VIXHY)
W['L_dVIX']=W.dVIX.shift(1); W['L_dMOVE']=W.dMOVE.shift(1); W['L_rspx']=W.r_spx.shift(1)
W['dVIXHY']=np.log(W.VIXHY).diff()*100; W['L_dVIXHY']=W.dVIXHY.shift(1)
t7=[]
for a,b,n in REG:
    w=W.loc[a:b]
    m=reg(w.dlHY,w[['r_spx','dUST','L_rspx','L_dVIX','L_dMOVE','L_dlHY']])
    t7.append(dict(regime=n,L_dVIX=round(m.params.L_dVIX,2),t_VIX=round(m.tvalues.L_dVIX,1),L_dMOVE=round(m.params.L_dMOVE,3),t_MOVE=round(m.tvalues.L_dMOVE,1)))
out['T7_vol']=t7; print(pd.DataFrame(t7))
# T7b flussi ETF HY (HYG+JNK+USHY+SHYG+ANGL): flusso netto % AUM
sh=['HYG','JNK','USHY','SHYG','ANGL']
flow=0; aum=0
for s in sh:
    nav=W[s+'_AUM']/W[s+'_SH']
    f=(W[s+'_SH'].diff()*nav.shift(1)).fillna(0); flow=flow+f; aum=aum+W[s+'_AUM'].shift(1).fillna(0)
W['flowHY']=flow/aum*100
W.loc[W.index<'2008-06-01','flowHY']=np.nan
W['L_flow']=W.flowHY.shift(1); W['flow_st']=W.flowHY*W.stress; W['L_flow_st']=W.L_flow*W.stress
W['dPD']=W.HYG_PD.diff()
t7b=[]
for a,b,n in [('2008-06-01','2015-06-30','2008-mid15'),('2015-07-01','2026-12-31','mid15-2026')]:
    w=W.loc[a:b]
    m=reg(w.dlHY,w[['r_spx','dUST','flowHY','flow_st','L_flow','L_flow_st','stress']])
    m2=reg(w.flowHY,w[['L_dVIX','L_rspx','L_dlHY','L_flow']])
    m3=reg(w.dPD,w[['flowHY','r_spx']])
    t7b.append(dict(periodo=n,impatto_flow=round(m.params.flowHY,2),t=round(m.tvalues.flowHY,1),extra_stress=round(m.params.flow_st,2),t_st=round(m.tvalues.flow_st,1),
      ritardato=round(m.params.L_flow,2),t_L=round(m.tvalues.L_flow,1),ritardato_stress=round(m.params.L_flow_st,2),t_Lst=round(m.tvalues.L_flow_st,1),
      VIX_prevede_flow=round(m2.params.L_dVIX,3),t_vf=round(m2.tvalues.L_dVIX,1),flow_su_sconto=round(m3.params.flowHY,2),t_fs=round(m3.tvalues.flowHY,1),sd_flow=round(w.flowHY.std(),2)))
out['T7b_flussi']=t7b; print(pd.DataFrame(t7b).T)
W.to_pickle('W2.pkl'); json.dump(out,open(RESULTS/'06_flows_persistence_reversal.json','w'),indent=1)
