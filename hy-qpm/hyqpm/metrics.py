"""Performance measurement and tests (Chapters 1 and 2)."""
from __future__ import annotations

import numpy as np
from scipy import stats


def sharpe(r, periods=12):
    r = np.asarray(r)
    return np.sqrt(periods) * r.mean() / r.std(ddof=1)


def describe(r, periods=12):
    """Annualised mean, volatility, Sharpe ratio and higher moments."""
    r = np.asarray(r)
    T = len(r)
    s = stats.skew(r)
    k = stats.kurtosis(r, fisher=False)
    jb = T * (s**2 / 6 + (k - 3) ** 2 / 24)
    wealth = np.cumprod(1 + r)
    mdd = np.max(1 - wealth / np.maximum.accumulate(wealth))
    q = np.quantile(r, 0.05)
    return {
        "mean": periods * r.mean(),
        "vol": np.sqrt(periods) * r.std(ddof=1),
        "sharpe": sharpe(r, periods),
        "se_mean": np.sqrt(periods) * r.std(ddof=1) / np.sqrt(T / periods),
        "skew": s,
        "kurt": k,
        "jb": jb,
        "jb_p": 1 - stats.chi2.cdf(jb, 2),
        "var5": -q,
        "cvar5": -r[r <= q].mean(),
        "mdd": mdd,
    }


def lo_multiplier(r, q=12, lags=None):
    """Lo (2002) multiplier eta(q) to annualise a monthly Sharpe ratio."""
    r = np.asarray(r)
    lags = lags or q - 1
    rho = [np.corrcoef(r[k:], r[:-k])[0, 1] for k in range(1, lags + 1)]
    denom = q + 2 * sum((q - k) * rho[k - 1] for k in range(1, q))
    return q / np.sqrt(denom)


def se_sharpe(r):
    """Delta-method standard error of the (per-period) Sharpe ratio."""
    r = np.asarray(r)
    sr = r.mean() / r.std(ddof=1)
    return np.sqrt((1 + 0.5 * sr**2) / len(r))


def jkm_stat(a, b):
    """Jobson-Korkie (1981) test with the Memmel (2003) correction."""
    a, b = np.asarray(a), np.asarray(b)
    T = len(a)
    sa, sb = a.mean() / a.std(ddof=1), b.mean() / b.std(ddof=1)
    rho = np.corrcoef(a, b)[0, 1]
    v = (2 - 2 * rho + 0.5 * (sa**2 + sb**2 - 2 * sa * sb * rho**2)) / T
    return (sa - sb) / np.sqrt(v), sa - sb, np.sqrt(v)


def jkm_test(a, b):
    z, d, se = jkm_stat(a, b)
    return {"diff_monthly": d, "z": z, "p": 2 * (1 - stats.norm.cdf(abs(z)))}


def bootstrap_sharpe_test(a, b, B=2000, block=None, seed=0):
    """Circular block bootstrap test of H0: SR_a = SR_b.

    Pairs (a_t, b_t) are resampled in circular blocks (keeps correlation and
    serial dependence); the statistic is studentised with the JKM standard
    error and centred at the sample difference, in the spirit of
    Ledoit and Wolf (2008).
    """
    a, b = np.asarray(a), np.asarray(b)
    T = len(a)
    block = block or max(2, int(round(T ** (1 / 3))))
    rng = np.random.default_rng(seed)
    z_obs, d_obs, _ = jkm_stat(a, b)
    n_blocks = int(np.ceil(T / block))
    count = 0
    for _ in range(B):
        starts = rng.integers(0, T, n_blocks)
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel()[:T] % T
        _, d_b, se_b = jkm_stat(a[idx], b[idx])
        if abs((d_b - d_obs) / se_b) >= abs(z_obs):
            count += 1
    return {"z": z_obs, "p": (1 + count) / (B + 1), "block": block}


def turnover(W, R):
    """Average turnover sum_n |w_{t+1,n} - w_{t+,n}| with drifted weights.

    W: (T, N) weights chosen at t, applied to returns R (T, N) of t+1.
    Weights are on risky assets; the remainder sits in cash.
    """
    W, R = np.asarray(W), np.asarray(R)
    rp = 1 + (W * R).sum(1)
    W_plus = W * (1 + R) / rp[:, None]
    return np.abs(W[1:] - W_plus[:-1]).sum(1)
