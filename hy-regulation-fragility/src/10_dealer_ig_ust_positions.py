"""Build IG and Treasury dealer positions (pd_all.pkl)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd,glob,warnings;warnings.filterwarnings('ignore')
fr=[]
for f in glob.glob(str(RAW_NYFED/'nyfed_netpos_ig_*.xlsx'))+glob.glob(str(RAW_NYFED/'nyfed_netpos_ust-*.xlsx')):
    d=pd.read_excel(f); d.columns=['date','series','v']; fr.append(d)
d=pd.concat(fr); d['date']=pd.to_datetime(d.date)
p=d.pivot_table(index='date',columns='series',values='v',aggfunc='last')
ig=['PDPOSCSBND-L13','PDPOSCSBND-G13','PDPOSCSBND-G5L10','PDPOSCSBND-G10']
p['IG']=p[ig].sum(axis=1,min_count=2)
ust=[c for c in p.columns if c.startswith('PDPOSGS')]
p['UST']=p[ust].sum(axis=1,min_count=6)
hy=pd.read_pickle('pd.pkl').tot.rename('HY')
P=pd.concat([p[['IG','UST']],hy],axis=1)
P.to_pickle('pd_all.pkl')
print(P.loc['2014-11':'2015-02'].to_string()); print(P.loc['2021-11':'2022-02'].to_string())
print(P.resample('YE').mean().round())
