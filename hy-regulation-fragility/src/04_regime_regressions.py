"""Downside betas by regime, bank-capital sensitivity, US vs Europe (Fig. 1, Table 6)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd, numpy as np, statsmodels.api as sm, json, warnings; warnings.filterwarnings('ignore')
D=pd.read_pickle('D.pkl')
W=D.resample('W-FRI').last()
def reg(y,X,lags=4):
    d=pd.concat([y,X],axis=1).dropna()
    m=sm.OLS(d.iloc[:,0],sm.add_constant(d.iloc[:,1:])).fit(cov_type='HAC',cov_kwds={'maxlags':lags})
    return m
REG=[('2007-01-01','2010-12-31','R0 2007-10 (crisi, pre-regole)'),('2011-01-01','2015-06-30','R1 2011-mid15 (transizione)'),
     ('2015-07-01','2020-02-14','R2 Volcker+Basel III pieno'),('2020-02-15','2026-12-31','R3 2020-26 (backstop Fed)')]
W['r_spx']=np.log(W.SPX).diff()*100; W['r_bkx_ex']=np.log(W.BKX).diff()*100-W.r_spx
W['r_sx5e']=np.log(W.SX5E).diff()*100; W['r_sx7e_ex']=np.log(W.SX7E).diff()*100-W.r_sx5e
W['dlHY']=np.log(W['US HY OAS']).diff()*100; W['dlIG']=np.log(W['US IG corporate OAS']).diff()*100
W['dlEHY']=np.log(W['Pan-Euro HY OAS']).diff()*100
W['dHY']=W['US HY OAS'].diff(); W['dIG']=W['US IG corporate OAS'].diff()
W['dUST']=W.UST10.diff()*100; W['dBUND']=W.BUND10.diff()*100
W['dVIX']=W.VIX.diff(); W['dMOVE']=W.MOVE.diff(); W['dV2X']=W.V2X.diff()
W['neg']=np.minimum(W.r_spx,0)
W['dlWTI']=np.log(W.WTI.clip(lower=5)).diff()*100
out={}
# --- T1: elasticità HY e convessità (beta al ribasso) per regime
t1=[]
for a,b,n in REG:
    w=W.loc[a:b]
    m=reg(w.dlHY,w[['r_spx','neg','dUST','dlWTI']])
    mi=reg(w.dlIG,w[['r_spx','neg','dUST']])
    m2=reg(w.dHY,w[['r_spx','neg','dUST','dlWTI']])
    # code: settimane con SPX nel 5% peggiore dell'intero campione
    thr=W.r_spx.quantile(.05); tail=w[w.r_spx<=thr]
    t1.append(dict(regime=n,N=int(m.nobs),beta_up=round(m.params.r_spx,2),beta_down_extra=round(m.params.neg,2),t_down=round(m.tvalues.neg,1),
       beta_tot_down=round(m.params.r_spx+m.params.neg,2),IG_beta_tot_down=round(mi.params.r_spx+mi.params.neg,2),
       bp_beta_tot_down=round(m2.params.r_spx+m2.params.neg,1),R2=round(m.rsquared,2),
       n_tail=len(tail),tail_dHY_bp=round(tail.dHY.mean(),1),tail_dlHY=round(tail.dlHY.mean(),1),tail_spx=round(tail.r_spx.mean(),1),
       tail_HY_per_spx=round((tail.dlHY/(-tail.r_spx)).mean(),2), resid_sd=round(np.std(m.resid),2)))
out['T1_elasticita']=t1; print(pd.DataFrame(t1).to_string())
# test formale rottura: dummy post-2015 interagita (campione 2011-2026, esclude crisi)
w=W.loc['2011-01-01':].copy(); w['post']=(w.index>='2015-07-01').astype(float)
w['neg_post']=w.neg*w.post; w['spx_post']=w.r_spx*w.post
m=reg(w.dlHY,w[['r_spx','neg','spx_post','neg_post','post','dUST','dlWTI']])
out['T1_break_2015']=dict(neg_post=round(m.params.neg_post,2),t=round(m.tvalues.neg_post,2),spx_post=round(m.params.spx_post,2),t2=round(m.tvalues.spx_post,2),N=int(m.nobs))
print(out['T1_break_2015'])
# HY relativo a IG (componente specifica HY)
t1b=[]
for a,b,n in REG:
    w=W.loc[a:b]; y=w.dlHY-w.dlIG
    m=reg(y,w[['r_spx','neg','dUST','dlWTI']])
    t1b.append(dict(regime=n,beta_down_HYmenoIG=round(m.params.r_spx+m.params.neg,2),t=round((m.params.neg)/m.bse.neg,1)))
out['T1b_HY_vs_IG']=t1b; print(pd.DataFrame(t1b))
# --- T2: capitale bancario (proxy capitale intermediari)
t2=[]
for a,b,n in REG:
    w=W.loc[a:b]
    m=reg(w.dlHY,w[['r_spx','r_bkx_ex','dUST','dlWTI']])
    me=reg(w.dlEHY,w[['r_sx5e','r_sx7e_ex','dBUND']])
    t2.append(dict(regime=n,US_bank_ex=round(m.params.r_bkx_ex,2),t_US=round(m.tvalues.r_bkx_ex,1),EU_bank_ex=round(me.params.r_sx7e_ex,2),t_EU=round(me.tvalues.r_sx7e_ex,1)))
out['T2_banche']=t2; print(pd.DataFrame(t2).to_string())
# --- T3: USA vs Europa (Volcker solo USA): elasticità a equity locale
t3=[]
for a,b,n in REG:
    w=W.loc[a:b]
    mu=reg(w.dlHY,w[['r_spx','neg']]); 
    w2=w.copy(); w2['negE']=np.minimum(w2.r_sx5e,0)
    me=reg(w2.dlEHY,w2[['r_sx5e','negE']])
    t3.append(dict(regime=n,US_down=round(mu.params.r_spx+mu.params.neg,2),EU_down=round(me.params.r_sx5e+me.params.negE,2)))
out['T3_US_EU']=t3; print(pd.DataFrame(t3))
W.to_pickle('W.pkl'); json.dump(out,open(RESULTS/'04_regime_regressions.json','w'),indent=1)
