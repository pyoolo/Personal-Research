"""Build the clean daily panel D.pkl (spreads in bp, basis, ETF premia, flows, controls)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd, numpy as np
df=pd.read_pickle('analisi.pkl'); q=pd.read_pickle('quant.pkl')
D=pd.DataFrame(index=df.index)
for k in ['US HY OAS','US IG corporate OAS','Pan-Euro HY OAS','Euro IG corporate OAS']:
    D[k]=df[k]*100   # in workbook sono in punti percentuali
D['CDXHY']=df['CDX HY 5Y (spread)']; D['CDXIG']=df['CDX IG 5Y']; D['XOVER']=df['iTraxx Crossover 5Y']
D['BASIS_HY']=D['US HY OAS']-D['CDXHY']; D['BASIS_IG']=D['US IG corporate OAS']-D['CDXIG']
for k,n in [('HYG premio/sconto su NAV','HYG_PD'),('JNK premio/sconto su NAV','JNK_PD'),('LQD premio/sconto su NAV','LQD_PD'),('BKLN premio/sconto su NAV','BKLN_PD')]:
    D[n]=df[k]
D['IHYG_PD']=(df['IHYG (Euro HY)']/df['IHYG (Euro HY) NAV']-1)*100
D['IEAC_PD']=(df['IEAC (Euro IG)']/df['IEAC (Euro IG) NAV']-1)*100
for k,n in [('VIX','VIX'),('VSTOXX','V2X'),('MOVE (vol Treasury)','MOVE'),('Credit VIX HY (CDX)','VIXHY'),('S&P 500','SPX'),('Euro Stoxx 50','SX5E'),('UST 10Y yield','UST10'),('Bund 10Y yield','BUND10'),("WTI (peso energia nell'HY)",'WTI'),('Bloomberg US Financial Conditions','BFCI'),('US HY total return','HYTR'),('US IG total return','IGTR'),('Pan-Euro HY total return','EHYTR')]:
    D[n]=df[k]
def s(sh,t,f='PX_LAST'): return q[sh][(t,f)]
D['BKX']=s('Equity','BKX Index'); D['SX7E']=s('Equity','SX7E Index'); D['RTY']=s('Equity','RTY Index')
D['UST_TR']=s('Cash_Indices','LUATTRUU Index'); D['EUT_TR']=s('Cash_Indices','LEATTREU Index')
# flussi ETF HY USA: Δshares * NAV
fl=[]
for t in ['HYG US Equity','JNK US Equity','USHY US Equity','SHYG US Equity','ANGL US Equity']:
    sh=s('ETF_Flows',t,'EQY_SH_OUT'); nav=s('ETF_Flows',t,'FUND_NET_ASSET_VAL')
    x=pd.concat([sh,nav],axis=1,keys=['sh','nav']).reindex(D.index).ffill(limit=5)
    D[t.split()[0]+'_AUM']=x.sh*x.nav
    D[t.split()[0]+'_SH']=x.sh
for t in ['LQD US Equity','BKLN US Equity','IHYG LN Equity']:
    sh=s('ETF_Flows',t,'EQY_SH_OUT'); nav=s('ETF_Flows',t,'FUND_NET_ASSET_VAL')
    x=pd.concat([sh,nav],axis=1,keys=['sh','nav']).reindex(D.index).ffill(limit=5)
    D[t.split()[0]+'_AUM']=x.sh*x.nav; D[t.split()[0]+'_SH']=x.sh
D=D[D.index.dayofweek<5]
D.to_pickle('D.pkl')
print('panel', D.shape, D.index.min().date(), D.index.max().date())
