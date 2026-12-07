"""Identification: windows, unknown-date break, regulatory dates (Tables 15-16)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd,numpy as np,json,warnings;warnings.filterwarnings('ignore')
P=pd.read_pickle('pd_all.pkl'); D=pd.read_pickle('D.pkl')
out={}
# 1. livelli per regime normalizzati sulla media R1
R=[('2013-04-01','2015-06-30','R1'),('2015-07-01','2020-02-14','R2'),('2020-02-15','2026-12-31','R3')]
lv={k:[P[k].loc[a:b].mean() for a,b,_ in R] for k in ['HY','IG','UST']}
tab=[]
for k in ['HY','IG','UST']:
    tab.append(dict(serie=k,R1=round(lv[k][0]),R2=round(lv[k][1]),R3=round(lv[k][2]),R2_su_R1=round(lv[k][1]/lv[k][0],2),R3_su_R1=round(lv[k][2]/lv[k][0],2)))
print(pd.DataFrame(tab)); out['livelli']=tab
# finestra stretta attorno a luglio 2015: media gen-giu 2014 (prima del petrolio), lug-dic 2014 (petrolio, pre-Volcker), gen-giu 2015, lug 2015-giu 2016
W=[('2013-07-01','2014-06-30','lug13-giu14 (prima del petrolio)'),('2014-07-01','2014-12-31','lug-dic14 (petrolio -50%)'),('2015-01-01','2015-07-20','gen-lug15 (vigilia Volcker)'),('2015-07-21','2016-06-30','lug15-giu16 (dopo Volcker)'),('2016-07-01','2017-12-31','lug16-dic17 (petrolio in ripresa)')]
t2=[]
for a,b,n in W:
    t2.append(dict(periodo=n,HY=round(P.HY.loc[a:b].mean()),IG=round(P.IG.loc[a:b].mean()),UST=round(P.UST.loc[a:b].mean()),WTI=round(D.WTI.loc[a:b].mean(),1),HY_OAS=round(D['US HY OAS'].loc[a:b].mean())))
print(pd.DataFrame(t2).to_string()); out['finestre']=t2
# 2. rottura strutturale (cambio di media) a data ignota, 2013-04 .. 2019-12, trimming 15%, su medie mensili
def brk(s):
    s=s.dropna(); n=len(s); tr=int(.15*n); best=None; ssr0=((s-s.mean())**2).sum(); res=[]
    for i in range(tr,n-tr):
        a,b=s.iloc[:i],s.iloc[i:]; ssr=((a-a.mean())**2).sum()+((b-b.mean())**2).sum()
        F=(ssr0-ssr)/(ssr/(n-2)); res.append((s.index[i],F,a.mean(),b.mean()))
    r=max(res,key=lambda x:x[1]); 
    # intervallo: date con F >= 90% del max
    Fs=pd.Series({x[0]:x[1] for x in res})
    return dict(data=r[0].strftime('%Y-%m'),supF=round(r[1],1),prima=round(r[2]),dopo=round(r[3]),date_F_entro_80pct=f"{Fs[Fs>=.8*r[1]].index.min():%Y-%m} / {Fs[Fs>=.8*r[1]].index.max():%Y-%m}"),Fs
bb={}
for k in ['HY','IG','UST']:
    m=P[k].loc['2013-04':'2019-12'].resample('ME').mean()
    r,Fs=brk(m); bb[k]=r; Fs.to_csv(RESULTS/f'11_breakF_{k}.csv')
    # F a date chiave
    for dd in ['2014-06-30','2014-12-31','2015-07-31']:
        r['F_'+dd[:7]]=round(Fs.asof(pd.Timestamp(dd)),1)
print(pd.DataFrame(bb).T.to_string()); out['rottura']=bb
# break anche controllando per WTI e OAS: residui di regressione di HY su WTI e HY OAS (mensili)
import statsmodels.api as sm
m=pd.concat([P.HY.resample('ME').mean(),D.WTI.resample('ME').mean(),D['US HY OAS'].resample('ME').mean()],axis=1,keys=['HY','WTI','OAS']).loc['2013-04':'2019-12'].dropna()
best=[]
for i in range(int(.15*len(m)),len(m)-int(.15*len(m))):
    X=sm.add_constant(pd.DataFrame({'WTI':m.WTI,'OAS':m.OAS,'post':(np.arange(len(m))>=i).astype(float)},index=m.index))
    f=sm.OLS(m.HY,X).fit(); best.append((m.index[i],f.tvalues['post'],f.params['post']))
b=min(best,key=lambda x:x[1])
out['rottura_con_controlli']=dict(data=b[0].strftime('%Y-%m'),t=round(b[1],1),salto=round(b[2]))
print('con controlli WTI e OAS:',out['rottura_con_controlli'])
# 3. date regolamentari: media 26 settimane prima/dopo
ev=[('2013-12-10','Volcker: regola finale'),('2015-07-21','Volcker: fine adeguamento'),('2018-01-01','eSLR in vigore'),('2020-01-01','Volcker 2.0 (allentamento)'),('2020-04-01','Esenzione SLR (allentamento)'),('2021-03-31','Fine esenzione SLR (stretta)'),('2026-04-01','Ricalibrazione eSLR (allentamento)')]
t3=[]
for dt,n in ev:
    t=pd.Timestamp(dt); 
    r={'data':dt,'evento':n}
    for k in ['HY','IG','UST']:
        a=P[k].loc[t-pd.Timedelta(weeks=26):t-pd.Timedelta(days=1)].mean(); b=P[k].loc[t:t+pd.Timedelta(weeks=26)].mean()
        r[k]=round(b-a)
    r['dHY_OAS']=round((D['US HY OAS'].loc[t:t+pd.Timedelta(weeks=26)].mean()-D['US HY OAS'].loc[t-pd.Timedelta(weeks=26):t].mean()))
    r['sett_dopo']=int(P.HY.loc[t:t+pd.Timedelta(weeks=26)].count())
    t3.append(r)
print(pd.DataFrame(t3).to_string()); out['eventi_reg']=t3
json.dump(out,open(RESULTS/'11_identification.json','w'),indent=1,default=str)

# ---- Break tests controlling for oil and HY spreads (HAC), at selected dates
ctrl = {}
mm = pd.concat([P.HY.resample('ME').mean(), P.IG.resample('ME').mean(),
                D.WTI.resample('ME').mean(), D['US HY OAS'].resample('ME').mean()],
               axis=1, keys=['HY', 'IG', 'WTI', 'OAS']).loc['2013-04':'2019-12'].dropna()
for y in ['HY', 'IG']:
    for cname, cols in [('OAS', ['OAS']), ('WTI+OAS', ['WTI', 'OAS'])]:
        res = []
        for i in range(int(.15 * len(mm)), len(mm) - int(.15 * len(mm))):
            X = mm[cols].copy(); X['post'] = (np.arange(len(mm)) >= i).astype(float)
            f = sm.OLS(mm[y], sm.add_constant(X)).fit(cov_type='HAC', cov_kwds={'maxlags': 3})
            res.append((mm.index[i].strftime('%Y-%m'), round(f.tvalues['post'], 1), round(f.params['post'])))
        r = pd.DataFrame(res, columns=['d', 't', 'b']).set_index('d')
        ctrl[f'{y}|{cname}'] = dict(best=r.t.idxmin(), t_best=r.t.min(), jump_best=int(r.b[r.t.idxmin()]),
                                    at_2014_07=r.loc['2014-07'].tolist(), at_2015_07=r.loc['2015-07'].tolist(),
                                    at_2018_01=r.loc['2018-01'].tolist())
        print(y, cname, ctrl[f'{y}|{cname}'])
out['break_with_controls_HAC'] = ctrl
json.dump(out, open(RESULTS / '11_identification.json', 'w'), indent=1, default=str)
