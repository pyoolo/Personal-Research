"""
Simulated universe of US high-yield corporate bonds.

The design is deliberately simple and fully transparent, so that every
statistical problem studied in the Quantitative Portfolio Management course
appears for a known economic reason:

* Bonds live in "slots". Each slot has a fixed rating (BB, B, CCC), sector
  (10 sectors) and liquidity class (liquid / illiquid). When a bond defaults
  or is retired (called, matured), a new bond with a new id takes its place.
  This is what creates survivorship bias (Chapter 1).
* The log spread of bond i is u_it = u~_it + kappa * l_t, where
    - l_t = log of market volatility, an AR(1)  -> stochastic volatility and
      spread widening in crises,
    - u~_it is an AR(1) that loads on a strong credit factor m_t, a weak
      sector factor g_{j,t} and an idiosyncratic shock.
* Excess return over Treasuries in month t:
      r_it = s_{i,t-1}/12 - D_i (s_it - s_{i,t-1}) + alpha_i      (no default)
      r_it = -LGD                                                 (default)
  The monthly default probability rises with the spread and with volatility,
  which gives negative skewness and fat tails (Chapter 1).
* Mean reversion of u~ creates a value premium, the spread a carry premium,
  and high expected losses on CCC bonds a "defensive" (low-risk) premium
  (Chapter 6).
* The expected return of the market does not rise one for one with its
  variance, so volatility timing has value (Chapter 7).
* Small bond-level alphas (a liquidity premium for illiquid bonds, priced
  weak sector factors) are rewards for unsystematic risk (Chapter 8).

All quantities are monthly. Returns are excess returns (decimals).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

RATINGS = ["BB", "B", "CCC"]


@dataclass
class SimParams:
    seed: int = 20261216
    T: int = 360                      # months kept (30 years)
    burn_in: int = 120                # months discarded
    n_sectors: int = 10
    # slots per (sector, liquidity) combination for each rating -> 600 bonds
    slots_per_rating: tuple = (14, 12, 4)
    # spreads (annual) and spread durations by rating
    spread_bar: tuple = (0.025, 0.045, 0.090)
    duration_mean: tuple = (4.5, 3.8, 3.0)
    # default: annual default probability at u = 0, loss given default
    pd_annual: tuple = (0.005, 0.025, 0.100)
    pd_spread_elasticity: float = 0.8
    pd_vol_elasticity: float = 0.7
    lgd: float = 0.60
    retire_prob: float = 1 / 84       # calls / maturities per month
    # spread dynamics
    rho_u: float = 0.97
    sigma_u: float = 0.065
    load_mkt: float = 0.85            # loading of log-spread shocks on m_t
    load_sector: float = 0.30         # loading on the (weak) sector factor
    kappa_vol: float = 0.20           # spreads widen with log volatility
    # stochastic volatility of the credit factor
    phi_vol: float = 0.92
    sigma_eta: float = 0.15
    vol_spread_corr: float = 0.45     # volatility rises when spreads widen
    days: int = 21
    # unsystematic rewards (monthly)
    alpha_illiquid: float = 0.00025    # liquidity premium of illiquid bonds
    alpha_sd: float = 0.00012         # bond-specific alpha
    sector_premium_sd: float = 0.00035 # premium per unit sector exposure
    # equity market (for Chapter 3)
    eq_mean: float = 0.0055
    eq_vol: float = 0.040
    eq_corr: float = 0.75
    # transaction costs: proportional half-spread by rating (one way)
    half_spread: tuple = (0.0025, 0.0040, 0.0080)
    illiquid_cost_mult: float = 1.5


@dataclass
class SimData:
    params: SimParams
    # slot attributes (N,)
    rating: np.ndarray
    sector: np.ndarray
    illiquid: np.ndarray
    # panels (T, N): characteristics observed at the END of month t,
    # returns earned DURING month t
    bond_id: np.ndarray
    spread: np.ndarray
    duration: np.ndarray
    size: np.ndarray
    ret: np.ndarray
    default: np.ndarray
    exit: np.ndarray           # default or retirement at the end of month t
    cost: np.ndarray           # one-way proportional cost at the end of month t
    true_alpha: np.ndarray
    # time series (T,)
    sigma: np.ndarray          # true volatility of the credit factor
    rv: np.ndarray             # realised variance from 21 daily shocks
    equity: np.ndarray         # equity market excess return
    sector_premium: np.ndarray = field(default=None)

    @property
    def T(self):
        return self.ret.shape[0]

    @property
    def N(self):
        return self.ret.shape[1]


def simulate(p: SimParams | None = None) -> SimData:
    p = p or SimParams()
    # separate streams: the macro path (volatility, credit and equity shocks)
    # does not change when bond-level parameters change
    rng_macro = np.random.default_rng(p.seed)
    rng = np.random.default_rng(p.seed + 1)

    # ------------------------------------------------------------------ slots
    rating, sector, illiq = [], [], []
    for j in range(p.n_sectors):
        for liq in (0, 1):
            for r, n in enumerate(p.slots_per_rating):
                rating += [r] * n
                sector += [j] * n
                illiq += [liq] * n
    rating = np.array(rating)
    sector = np.array(sector)
    illiq = np.array(illiq)
    N = len(rating)

    s_bar = np.array(p.spread_bar)[rating]
    pd_bar = np.array(p.pd_annual)[rating] / 12
    load_idio = np.sqrt(1 - p.load_mkt**2 - p.load_sector**2)
    sd_u_stat = p.sigma_u / np.sqrt(1 - p.rho_u**2)
    sector_prem = rng.normal(0, p.sector_premium_sd, p.n_sectors)
    base_cost = np.array(p.half_spread)[rating] * np.where(illiq == 1, p.illiquid_cost_mult, 1.0)

    def new_bonds(idx):
        """Characteristics of new bonds placed in slots idx."""
        k = len(idx)
        ut = rng.normal(0, sd_u_stat, k)
        dur = np.clip(np.array(p.duration_mean)[rating[idx]] + rng.normal(0, 0.6, k), 1.5, 7.0)
        mu_size = np.where(illiq[idx] == 1, np.log(250.0), np.log(800.0))
        size = np.exp(mu_size + rng.normal(0, 0.4, k))
        alpha = p.alpha_illiquid * illiq[idx] + rng.normal(0, p.alpha_sd, k)
        return ut, dur, size, alpha

    TT = p.T + p.burn_in
    out = {k: np.zeros((TT, N)) for k in ["spread", "duration", "size", "ret", "cost", "alpha"]}
    out["bond_id"] = np.zeros((TT, N), dtype=np.int64)
    out["default"] = np.zeros((TT, N), dtype=bool)
    out["exit"] = np.zeros((TT, N), dtype=bool)
    sigma = np.zeros(TT)
    rv = np.zeros(TT)
    m_series = np.zeros(TT)
    equity = np.zeros(TT)

    # initial state
    u_tilde, dur, size, alpha = new_bonds(np.arange(N))
    ids = np.arange(N)
    next_id = N
    ell = 0.0
    s_prev = s_bar * np.exp(u_tilde + p.kappa_vol * ell)

    for t in range(TT):
        # --- volatility and daily credit shocks
        eta = rng_macro.normal(0, p.sigma_eta)
        ell = p.phi_vol * ell + eta
        sig = np.exp(ell)
        c = p.vol_spread_corr
        z = rng_macro.normal(0, 1, p.days)
        x_day = sig * (c * (eta / p.sigma_eta) / p.days + np.sqrt(1 - c**2) * z / np.sqrt(p.days))
        m = x_day.sum()
        rv[t] = np.sum(x_day**2)
        sigma[t] = sig
        m_series[t] = m

        # --- spread shocks
        g = np.sqrt(sig) * rng_macro.normal(0, 1, p.n_sectors)
        e = np.sqrt(sig) * rng.normal(0, 1, N)
        shock = p.sigma_u * (p.load_mkt * m + p.load_sector * g[sector] + load_idio * e)
        u_tilde = p.rho_u * u_tilde + shock
        u = u_tilde + p.kappa_vol * ell
        s_now = s_bar * np.exp(u)

        # --- defaults (probability set by last month's spread and current vol)
        u_prev = np.log(s_prev / s_bar)
        pd_m = np.clip(pd_bar * np.exp(p.pd_spread_elasticity * u_prev + p.pd_vol_elasticity * ell), 0, 0.5)
        dflt = rng.random(N) < pd_m

        r = s_prev / 12 - dur * (s_now - s_prev) + alpha + p.load_sector * sector_prem[sector]
        r = np.where(dflt, -p.lgd + rng.normal(0, 0.05, N), r)

        out["ret"][t] = r
        out["default"][t] = dflt
        out["alpha"][t] = alpha + p.load_sector * sector_prem[sector]

        # --- equity market, correlated with the credit factor
        eq_sd = p.eq_vol * sig**0.6 / np.exp(0.5 * 0.6**2 * p.sigma_eta**2 / (1 - p.phi_vol**2))
        equity[t] = p.eq_mean + eq_sd * (-p.eq_corr * m / sig + np.sqrt(1 - p.eq_corr**2) * rng_macro.normal())

        # --- exits and replacements at the end of the month
        retire = (~dflt) & (rng.random(N) < p.retire_prob)
        ex = dflt | retire
        out["exit"][t] = ex
        if ex.any():
            idx = np.where(ex)[0]
            ut_new, dur_new, size_new, a_new = new_bonds(idx)
            u_tilde[idx] = ut_new
            dur[idx] = dur_new
            size[idx] = size_new
            alpha[idx] = a_new
            ids[idx] = np.arange(next_id, next_id + len(idx))
            next_id += len(idx)
            s_now = s_bar * np.exp(u_tilde + p.kappa_vol * ell)

        # characteristics at the end of month t (of the bonds now in the slots)
        out["spread"][t] = s_now
        out["duration"][t] = dur
        out["size"][t] = size
        out["bond_id"][t] = ids
        out["cost"][t] = base_cost * np.clip(sig, 0.5, 3.0)
        s_prev = s_now

    b = p.burn_in
    return SimData(
        params=p, rating=rating, sector=sector, illiquid=illiq,
        bond_id=out["bond_id"][b:], spread=out["spread"][b:], duration=out["duration"][b:],
        size=out["size"][b:], ret=out["ret"][b:], default=out["default"][b:],
        exit=out["exit"][b:], cost=out["cost"][b:], true_alpha=out["alpha"][b:],
        sigma=sigma[b:], rv=rv[b:], equity=equity[b:], sector_premium=sector_prem,
    )


def to_long(d: SimData) -> pd.DataFrame:
    """Tidy (long) panel: one row per bond-month, as in Chapter 1.

    `ret` is the return earned during month t by the bond that sat in the
    slot at the end of month t-1; characteristics are end of month t.
    """
    T, N = d.ret.shape
    dates = pd.period_range("1995-01", periods=T, freq="M").to_timestamp("M")
    prev_id = np.vstack([np.full((1, N), -1), d.bond_id[:-1]])
    return pd.DataFrame({
        "date": np.repeat(dates, N),
        "slot": np.tile(np.arange(N), T),
        "bond_id_held": prev_id.ravel(),
        "bond_id_end": d.bond_id.ravel(),
        "rating": np.tile(np.array(RATINGS)[d.rating], T),
        "sector": np.tile(d.sector, T),
        "illiquid": np.tile(d.illiquid, T),
        "ret_excess": d.ret.ravel(),
        "default": d.default.ravel(),
        "exit": d.exit.ravel(),
        "spread": d.spread.ravel(),
        "duration": d.duration.ravel(),
        "size_musd": d.size.ravel(),
        "cost_half_spread": d.cost.ravel(),
    })


def time_series(d: SimData) -> pd.DataFrame:
    dates = pd.period_range("1995-01", periods=d.T, freq="M").to_timestamp("M")
    return pd.DataFrame({"date": dates, "sigma_true": d.sigma, "rv_credit": d.rv,
                         "equity_excess": d.equity})
