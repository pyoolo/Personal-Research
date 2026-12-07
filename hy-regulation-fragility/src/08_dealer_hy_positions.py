"""Merge NY Fed below-IG dealer net positions into one weekly series (pd.pkl)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd, glob, warnings; warnings.filterwarnings('ignore')
fr=[]
for f in glob.glob(str(RAW_NYFED/'nyfed_netpos_hy_*.xlsx')):
    d=pd.read_excel(f); d.columns=['date','series','v']; fr.append(d)
d=pd.concat(fr); d['date']=pd.to_datetime(d.date)
print(d.groupby('series').date.agg(['min','max','count']))
p=d.pivot_table(index='date',columns='series',values='v',aggfunc='last')
buckets=[c for c in p.columns if c!='PDPOSCSBND-BEL']
p['tot']=p['PDPOSCSBND-BEL'].fillna(p[buckets].sum(axis=1,min_count=len(buckets)))
print(p.tot.describe()); print(p.tot.resample('YE').mean().round())
p.to_pickle('pd.pkl')
