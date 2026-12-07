"""Asymmetric response of cash OAS to CDX moves, by regime (Table 7)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RESULTS  # noqa: E402  (also sets cwd to data/interim)
import json
import numpy as np
import pandas as pd
import statsmodels.api as sm

W = pd.read_pickle('W2.pkl')
W['dCDXHY'] = W.CDXHY.diff()
W['dCDXIG'] = W.CDXIG.diff()
out = []
for a, b, n in [('2012-09-01', '2015-06-30', 'R1'), ('2015-07-01', '2020-02-14', 'R2'), ('2020-02-15', '2026-12-31', 'R3')]:
    w = W.loc[a:b]
    for y, x, lab in [('dHY', 'dCDXHY', 'HY'), ('dIG', 'dCDXIG', 'IG')]:
        d = w[[y, x]].dropna().copy()
        d['up'] = np.maximum(d[x], 0)
        m = sm.OLS(d[y], sm.add_constant(d[[x, 'up']])).fit(cov_type='HAC', cov_kwds={'maxlags': 4})
        out.append(dict(regime=n, market=lab,
                        beta_tightening=round(m.params[x], 2),
                        beta_widening=round(m.params[x] + m.params['up'], 2),
                        t_asymmetry=round(m.tvalues['up'], 1), N=int(m.nobs)))
print(pd.DataFrame(out).to_string())
json.dump(out, open(RESULTS / '07_cash_cds_asymmetry.json', 'w'), indent=1)
