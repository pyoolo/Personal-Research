"""Figures 1-3 for the paper."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW_BBG, RAW_NYFED, RESULTS, FIGURES  # noqa: E402  (also sets cwd to data/interim)
import pandas as pd, numpy as np, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.size':9,'axes.spines.top':False,'axes.spines.right':False,
 'axes.edgecolor':'#6b6b6b','axes.labelcolor':'#333','xtick.color':'#333','ytick.color':'#333','pdf.fonttype':42})
BLUE='#2a6fdb'; GREY='#9a9a92'; REF='#7a7a7a'
# Fig 1
t1=json.load(open(RESULTS/'04_regime_regressions.json'))['T1_elasticita']
labs=['R0\n2007–10','R1\n2011–Jun 15','R2\nJul 15–Feb 20','R3\n2020–26']
hy=[-r['beta_tot_down'] for r in t1]; ig=[-r['IG_beta_tot_down'] for r in t1]
fig,ax=plt.subplots(figsize=(6.2,3.1)); x=np.arange(4); w=0.36
b1=ax.bar(x-w/2-0.01,hy,w,color=BLUE,label='US HY'); b2=ax.bar(x+w/2+0.01,ig,w,color=GREY,label='US IG')
for b in list(b1)+list(b2): ax.text(b.get_x()+b.get_width()/2,b.get_height()+0.04,f'{b.get_height():.2f}',ha='center',va='bottom',fontsize=8)
ax.set_xticks(x,labs); ax.set_ylabel('% spread change per 1% S&P 500 fall'); ax.set_ylim(0,2.35)
ax.yaxis.grid(True,color='#e6e6e6',lw=0.6); ax.set_axisbelow(True); ax.legend(frameon=False,loc='upper left')
fig.tight_layout(); fig.savefig(FIGURES/'fig_beta_regimes.pdf'); plt.close(fig)
# Fig 2
c=pd.read_csv('covid_daily.csv',index_col=0,parse_dates=True); c=c[c.index.dayofweek<5]
fig,ax=plt.subplots(figsize=(6.2,3.2))
ax.plot(c.index,c['US HY OAS'],color=BLUE,lw=1.8,label='US HY cash OAS')
ax.plot(c.index,c['CDXHY'],color=GREY,lw=1.4,label='CDX HY 5Y spread')
ev=[('2020-03-23','1'),('2020-04-01','2'),('2020-04-09','3'),('2020-05-12','4')]
for d,n in ev:
    ax.axvline(pd.Timestamp(d),color=REF,ls=(0,(3,3)),lw=0.8); ax.text(pd.Timestamp(d),1170,n,ha='center',fontsize=8,color='#333')
ax.set_ylim(200,1220); ax.set_ylabel('bp'); ax.yaxis.grid(True,color='#e6e6e6',lw=0.6); ax.set_axisbelow(True)
import matplotlib.dates as mdates; ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.legend(frameon=False,loc='lower right'); fig.tight_layout(); fig.savefig(FIGURES/'fig_covid_cash_cds.pdf'); plt.close(fig)
# Fig 3
w_=pd.read_csv('inv_weekly.csv',index_col=0,parse_dates=True).INV.dropna()/1000
m=w_.resample('ME').mean()
fig,ax=plt.subplots(figsize=(6.2,3.1))
ax.plot(m.index,m.values,color=GREY,lw=1.2,label='Monthly average')
for a,b in [('2013-04','2015-06'),('2015-07','2020-02'),('2020-03','2026-11')]:
    s=m.loc[a:b]; ax.hlines(s.mean(),s.index[0],s.index[-1],color=BLUE,lw=2.4)
    ax.text(s.index[0]+(s.index[-1]-s.index[0])/2,-2.75,f'mean {s.mean():.1f}',ha='center',color=BLUE,fontsize=8,fontweight='bold')
ax.axhline(0,color='#6b6b6b',lw=0.7); ax.axvline(pd.Timestamp('2015-07-21'),color=REF,ls=(0,(3,3)),lw=0.8)
ax.text(pd.Timestamp('2015-08-15'),8.3,'Volcker conformance (Jul 2015)',fontsize=8,color='#333')
ax.set_ylim(-3.2,9); ax.set_ylabel('USD bn'); ax.yaxis.grid(True,color='#e6e6e6',lw=0.6); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIGURES/'fig_dealer_inventory.pdf'); plt.close(fig)
print('ok')
