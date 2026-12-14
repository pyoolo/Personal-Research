"""Test assets, characteristics and factor portfolios built from the bond panel.

Timing convention (no look-ahead): everything indexed t is known at the end
of month t; weights chosen at t earn the returns of month t+1, i.e.
`d.ret[t + 1]`.
"""
from __future__ import annotations

import numpy as np

from .simulate import SimData


def cell_ids(d: SimData, by=("sector", "illiquid", "rating")):
    """Integer id of the portfolio each slot belongs to."""
    key = np.zeros(d.N, dtype=int)
    for name in by:
        v = getattr(d, name)
        key = key * (v.max() + 1) + v
    _, ids = np.unique(key, return_inverse=True)
    return ids


def cell_panel(d: SimData, ids):
    """Equal-weighted returns, size-weights and average costs of portfolios.

    Returns R (T, M): return of each portfolio in month t;
            S (T, M): total size at the end of month t;
            C (T, M): average one-way cost at the end of month t.
    """
    M = ids.max() + 1
    G = np.zeros((d.N, M))
    G[np.arange(d.N), ids] = 1
    n = G.sum(0)
    R = d.ret @ G / n
    S = d.size @ G
    C = d.cost @ G / n
    return R, S, C


def value_signal(d: SimData):
    """log spread relative to the median spread of the same rating (u-hat)."""
    out = np.zeros_like(d.spread)
    for r in range(3):
        m = d.rating == r
        ls = np.log(d.spread[:, m])
        out[:, m] = ls - np.median(ls, axis=1, keepdims=True)
    return out


def momentum_signal(d: SimData, window=6):
    """Cumulative return of the bond now in the slot over the last `window`
    months; NaN if the bond is younger than that."""
    T, N = d.ret.shape
    held = np.vstack([np.full((1, N), -1), d.bond_id[:-1]])   # bond earning ret[t]
    mom = np.full((T, N), np.nan)
    for t in range(window, T):
        same = np.all(held[t - window + 1:t + 1] == d.bond_id[t][None, :], axis=0)
        cum = d.ret[t - window + 1:t + 1].sum(0)
        mom[t, same] = cum[same]
    return mom


def standardise(X):
    """Cross-sectional standardisation each month (mean 0, std 1); NaN -> 0."""
    mu = np.nanmean(X, axis=1, keepdims=True)
    sd = np.nanstd(X, axis=1, keepdims=True)
    Z = (X - mu) / sd
    return np.nan_to_num(Z, nan=0.0)


def characteristics(d: SimData):
    """Standardised characteristics used by the parametric policy (T, N, K)."""
    carry = standardise(np.log(d.spread))
    value = standardise(value_signal(d))
    quality = standardise(-np.tile(d.rating.astype(float), (d.T, 1)) +
                          1e-6 * np.random.default_rng(0).normal(size=(d.T, d.N)))
    mom = standardise(momentum_signal(d))
    names = ["carry", "value", "quality", "momentum"]
    return np.stack([carry, value, quality, mom], axis=2), names


def long_short(signal_row, frac=1 / 3):
    """+1/n_top on the top fraction, -1/n_bottom on the bottom fraction."""
    x = np.zeros_like(signal_row)
    ok = ~np.isnan(signal_row)
    if ok.sum() < 10:
        return x
    s = signal_row[ok]
    lo, hi = np.quantile(s, [frac, 1 - frac])
    top = ok & (signal_row >= hi)
    bot = ok & (signal_row <= lo)
    x[top] = 1 / top.sum()
    x[bot] = -1 / bot.sum()
    return x


def factor_weights(d: SimData):
    """Bond-level weights x_k[t] (T, N, K) of the five credit factors.

    MKT: equal-weighted index (long only). CARRY: high minus low spread.
    VALUE: high minus low spread relative to rating peers.
    DEF: BB minus CCC (defensive / quality). MOM: 6-month winners minus losers.
    """
    T, N = d.ret.shape
    val = value_signal(d)
    mom = momentum_signal(d)
    W = np.zeros((T, N, 5))
    bb, ccc = d.rating == 0, d.rating == 2
    for t in range(T):
        W[t, :, 0] = 1 / N
        W[t, :, 1] = long_short(np.log(d.spread[t]))
        W[t, :, 2] = long_short(val[t])
        W[t, bb, 3] = 1 / bb.sum()
        W[t, ccc, 3] = -1 / ccc.sum()
        W[t, :, 4] = long_short(mom[t])
    return W, ["MKT", "CARRY", "VALUE", "DEF", "MOM"]


def factor_returns(d: SimData, W):
    """F[t+1, k] = x_k[t]' r[t+1]; first row is NaN."""
    F = np.full((d.T, W.shape[2]), np.nan)
    F[1:] = np.einsum("tnk,tn->tk", W[:-1], d.ret[1:])
    return F


def bond_costs(d: SimData, W_bond):
    """Monthly cost of trading from drifted weights to new weights.

    W_bond: (T, N) weights chosen at the end of each month t. A bond that
    exits (default, call) leaves the portfolio: its new replacement must be
    bought, so its drifted weight is set to zero.
    Returns (turnover[t], cost[t]) for rebalancing at the end of month t.
    """
    T, N = W_bond.shape
    to = np.zeros(T)
    tc = np.zeros(T)
    for t in range(1, T):
        w_plus = W_bond[t - 1] * (1 + d.ret[t])
        w_plus[d.exit[t]] = 0.0
        trade = np.abs(W_bond[t] - w_plus)
        to[t] = trade.sum()
        tc[t] = (d.cost[t] * trade).sum()
    return to, tc
