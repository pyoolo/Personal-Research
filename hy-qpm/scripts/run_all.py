"""Reproduce every table, figure and number of the paper.

    python scripts/run_all.py            # under a minute

Outputs: data/*.csv(.gz), results/tables/*.tex, results/figures/*.pdf,
results/numbers.json (every number quoted in the text of the paper).
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore", category=RuntimeWarning)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hyqpm import metrics as mt                     # noqa: E402
from hyqpm import portfolios as pf                  # noqa: E402
from hyqpm import universe as un                    # noqa: E402
from hyqpm.simulate import SimParams, simulate, time_series, to_long  # noqa: E402

FIG = ROOT / "results" / "figures"
TAB = ROOT / "results" / "tables"
DATA = ROOT / "data"
for p in (FIG, TAB, DATA):
    p.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 150, "savefig.bbox": "tight", "font.family": "serif"})
GREYS = ["0.0", "0.35", "0.6", "0.8"]
NUM: dict = {}
T_EST = 120
GAMMA = 5.0
TE_TARGET = 0.03 / np.sqrt(12)      # 3% a year: active-risk budget of the PPP
VOL_TARGET = 0.10 / np.sqrt(12)     # 10% a year: scale of the factor portfolios (Ch. 7)
SQ12 = np.sqrt(12)


def save_num(key, value, nd=3):
    NUM[key] = round(float(value), nd)


def fmt(x, nd=2):
    if isinstance(x, str):
        return x
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    return f"{x:.{nd}f}"


def write_table(name, header, rows, nd=2, align=None):
    align = align or "l" + "r" * (len(header) - 1)
    lines = [r"\begin{tabular}{" + align + "}", r"\toprule", " & ".join(header) + r" \\", r"\midrule"]
    for r in rows:
        if r == "midrule":
            lines.append(r"\midrule")
            continue
        cells = [fmt(c, nd) if not isinstance(c, tuple) else fmt(c[0], c[1]) for c in r]
        lines.append(" & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / f"{name}.tex").write_text("\n".join(lines) + "\n")


def cell_backtest(weight_fn, R, C, exit_frac, t0=T_EST, cash=True):
    """Rolling backtest on test assets. weight_fn(t) uses data up to t only.

    Weights chosen at the end of month t earn R[t+1]. Costs: trading from the
    drifted weights, plus re-buying exited bonds inside each test portfolio.
    """
    T, M = R.shape
    W = np.zeros((T, M))
    for t in range(t0 - 1, T - 1):
        W[t] = weight_fn(t)
    gross = np.full(T, np.nan)
    net = np.full(T, np.nan)
    to = np.full(T, np.nan)
    for t in range(t0 - 1, T - 1):
        rp = W[t] @ R[t + 1]
        gross[t + 1] = rp
        # trading at the end of month t+1 (from drifted weights to W[t+1])
        if t + 1 < T - 1:
            w_plus = W[t] * (1 + R[t + 1]) / (1 + rp)
            trade = np.abs(W[t + 1] - w_plus)
            to[t + 1] = trade.sum()
            internal = 2 * np.abs(W[t + 1]) * exit_frac[t + 1]
            tc = (C[t + 1] * (trade + internal)).sum()
        else:
            tc = 0.0
        net[t + 1] = rp - (tc if not np.isnan(tc) else 0)
    ok = ~np.isnan(gross)
    # cost of the initial purchase is ignored (same for every strategy)
    return gross[ok], net[ok], np.nanmean(to), W


def summarise(name, g, n, to, bench_net=None):
    out = {"name": name, "sr_gross": mt.sharpe(g), "sr_net": mt.sharpe(n),
           "vol": SQ12 * n.std(ddof=1), "turnover": to}
    if bench_net is not None:
        out["p_jkm"] = mt.jkm_test(n, bench_net)["p"]
        out["p_boot"] = mt.bootstrap_sharpe_test(n, bench_net, B=1000)["p"]
    return out


# =========================================================================
print("Simulating the sample (30 years, 600 bonds) ...")
d = simulate()
print("Simulating a long population sample (400 years) for 'known' moments ...")
pop = simulate(SimParams(seed=7, T=4800))

# ----- save data
long = to_long(d)
long.to_csv(DATA / "hy_bond_panel.csv.gz", index=False, compression="gzip")
ts = time_series(d)
dates = ts["date"]

ids60 = un.cell_ids(d)                                     # sector x liquidity x rating
ids30 = un.cell_ids(d, by=("sector", "rating"))            # sector x rating
R60, S60, C60 = un.cell_panel(d, ids60)
R30, S30, C30 = un.cell_panel(d, ids30)
G60 = np.zeros((d.N, 60)); G60[np.arange(d.N), ids60] = 1
G30 = np.zeros((d.N, 30)); G30[np.arange(d.N), ids30] = 1
exit60 = d.exit @ G60 / G60.sum(0)
exit30 = d.exit @ G30 / G30.sum(0)
lab60 = [f"S{j}_{'ILQ' if l else 'LIQ'}_{r}" for j in range(10) for l in (0, 1) for r in ("BB", "B", "CCC")]
pd.DataFrame(R60, columns=lab60).assign(date=dates).to_csv(DATA / "test_assets_60.csv", index=False)

Wf, fnames = un.factor_weights(d)
F = un.factor_returns(d, Wf)
ts = ts.join(pd.DataFrame(F, columns=fnames))
ts.to_csv(DATA / "factors_and_state.csv", index=False)
idx = d.ret.mean(1)                                        # equal-weighted HY index
NUM["T_months"] = d.T
NUM["N_bonds"] = d.N
NUM["n_bonds_ever"] = int(d.bond_id.max() + 1)
NUM["n_defaults"] = int(d.default.sum())

# =========================================================================
print("Chapter 1: data")
rows = []
desc = {}
series = {"HY index (equal weight)": idx}
for r, nm in enumerate(["BB", "B", "CCC"]):
    series[f"{nm} bonds"] = d.ret[:, d.rating == r].mean(1)
series["Equity market"] = d.equity
for k, s in series.items():
    st = mt.describe(s)
    desc[k] = st
    rows.append([k, 100 * st["mean"], 100 * st["vol"], st["sharpe"], st["skew"], st["kurt"],
                 (st["jb"], 0), 100 * st["cvar5"], 100 * st["mdd"]])
write_table("tab_ch1_descriptive",
            ["Series", "Mean (\\%)", "Vol (\\%)", "SR", "Skew", "Kurt", "JB", "CVaR$_{5\\%}$ (\\%)", "MDD (\\%)"], rows)
st = desc["HY index (equal weight)"]
for k in ["mean", "vol", "sharpe", "skew", "kurt", "jb", "se_mean", "mdd"]:
    save_num(f"ch1_idx_{k}", st[k])
for r, nm in enumerate(["BB", "B", "CCC"]):
    save_num(f"ch1_default_rate_{nm}", 12 * d.default[:, d.rating == r].mean())
    save_num(f"ch1_sr_{nm}", desc[f"{nm} bonds"]["sharpe"])
save_num("ch1_ci_low", 100 * (st["mean"] - 1.96 * st["se_mean"]), 2)
save_num("ch1_ci_high", 100 * (st["mean"] + 1.96 * st["se_mean"]), 2)

# survivorship: rebuild the index from bonds alive at the end of the sample
held = np.vstack([np.full((1, d.N), -1), d.bond_id[:-1]])
alive_end = set(d.bond_id[-1])
surv_mask = np.isin(held, list(alive_end))
surv_idx = np.array([d.ret[t, surv_mask[t]].mean() if surv_mask[t].any() else np.nan for t in range(d.T)])
ok = ~np.isnan(surv_idx)
save_num("ch1_surv_mean", 100 * 12 * np.nanmean(surv_idx[ok]), 2)
save_num("ch1_full_mean_same", 100 * 12 * idx[ok].mean(), 2)
save_num("ch1_surv_bias", 100 * 12 * (np.nanmean(surv_idx[ok]) - idx[ok].mean()), 2)
save_num("ch1_surv_first_month", int(np.argmax(ok)), 0)

# conditioning of the covariance matrix
Vb = np.cov(d.ret[-T_EST:], rowvar=False)
save_num("ch1_rank_bonds", np.linalg.matrix_rank(Vb), 0)
V60s = np.cov(R60[-T_EST:], rowvar=False)
ev = np.linalg.eigvalsh(V60s)
save_num("ch1_cond60", ev.max() / ev.min(), 0)

# Figure 1
fig, ax = plt.subplots(1, 3, figsize=(10, 2.8))
x = np.linspace(idx.min(), idx.max(), 200)
ax[0].hist(100 * idx, bins=50, density=True, color="0.75", edgecolor="0.4", lw=0.4)
ax[0].plot(100 * x, stats.norm.pdf(x, idx.mean(), idx.std()) / 100, "k--", lw=1, label="Normal")
ax[0].set_xlabel("monthly excess return (%)"); ax[0].set_title("HY index: fat left tail"); ax[0].legend(frameon=False)
yrs = 1995 + np.arange(d.T) / 12
for r, nm in enumerate(["BB", "B", "CCC"]):
    ax[1].plot(yrs, 100 * np.median(d.spread[:, d.rating == r], axis=1), color=GREYS[r], lw=1, label=nm)
ax[1].set_title("median spread (%)"); ax[1].legend(frameon=False)
ax[2].plot(yrs, d.sigma, color="0.6", lw=0.8, label="true $\\sigma_t$")
ax[2].plot(yrs, np.sqrt(d.rv), color="k", lw=0.6, label="$\\sqrt{RV_t}$ (21 days)")
ax[2].set_title("credit-factor volatility"); ax[2].legend(frameon=False)
fig.savefig(FIG / "fig1_data.pdf"); plt.close(fig)

# =========================================================================
print("Chapter 2: performance measurement")
phi = 0.4
nav = np.zeros(d.T)
for t in range(d.T):
    nav[t] = (1 - phi) * idx[t] + (phi * nav[t - 1] if t else 0)
for nm, s in [("true", idx), ("nav", nav)]:
    save_num(f"ch2_{nm}_ac1", np.corrcoef(s[1:], s[:-1])[0, 1])
    save_num(f"ch2_{nm}_sr_sqrt12", mt.sharpe(s))
    save_num(f"ch2_{nm}_lo_mult", mt.lo_multiplier(s))
    save_num(f"ch2_{nm}_sr_lo", s.mean() / s.std(ddof=1) * mt.lo_multiplier(s))
    save_num(f"ch2_{nm}_vol", 100 * SQ12 * s.std(ddof=1), 2)
save_num("ch2_se_sr_annual", SQ12 * mt.se_sharpe(idx))

# =========================================================================
print("Chapter 3: mean-variance with known inputs (population)")
pidx = pop.ret.mean(1)
P2 = np.column_stack([pop.equity, pidx])
mu2, V2 = P2.mean(0), np.cov(P2, rowvar=False)
sr_e, sr_h = mu2 / np.sqrt(np.diag(V2)) * SQ12
rho = V2[0, 1] / np.sqrt(V2[0, 0] * V2[1, 1])
w_tan, sr_tan = pf.tangency(mu2, V2)
w6040 = np.array([0.6, 0.4])
rs = pf.risk_shares(w6040, V2)
save_num("ch3_sr_eq", sr_e); save_num("ch3_sr_hy", sr_h); save_num("ch3_rho", rho)
save_num("ch3_threshold", rho * sr_e); save_num("ch3_w_tan_eq", w_tan[0]); save_num("ch3_w_tan_hy", w_tan[1])
save_num("ch3_sr_tan", sr_tan * SQ12); save_num("ch3_risk_eq_6040", rs[0]); save_num("ch3_risk_hy_6040", rs[1])
save_num("ch3_mu_eq", 100 * 12 * mu2[0], 2); save_num("ch3_mu_hy", 100 * 12 * mu2[1], 2)
save_num("ch3_vol_eq", 100 * SQ12 * np.sqrt(V2[0, 0]), 2); save_num("ch3_vol_hy", 100 * SQ12 * np.sqrt(V2[1, 1]), 2)
# same exercise with the 30-year sample
s2 = np.column_stack([d.equity, idx])
w_tan_s, sr_tan_s = pf.tangency(s2.mean(0), np.cov(s2, rowvar=False))
save_num("ch3_sample_w_tan_hy", w_tan_s[1]); save_num("ch3_sample_sr_tan", sr_tan_s * SQ12)
# rolling 10-year estimates of the tangency weight
roll_w = []
for t in range(T_EST, d.T + 1):
    m_, V_ = s2[t - T_EST:t].mean(0), np.cov(s2[t - T_EST:t], rowvar=False)
    roll_w.append(pf.tangency(m_, V_)[0][1])
roll_w = np.array(roll_w)
save_num("ch3_roll_w_min", roll_w.min()); save_num("ch3_roll_w_max", roll_w.max())

# Figure 3: frontier with equity, HY, and the three rating buckets (population)
P5 = np.column_stack([pop.equity] + [pop.ret[:, pop.rating == r].mean(1) for r in range(3)])
mu5, V5 = 12 * P5.mean(0), 12 * np.cov(P5, rowvar=False)
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
one = np.ones(4); Vi = np.linalg.inv(V5)
a1, a2, a3 = mu5 @ Vi @ mu5, mu5 @ Vi @ one, one @ Vi @ one; D = a1 * a3 - a2**2
mus = np.linspace(a2 / a3 - 0.02, 0.12, 200)
sig = np.sqrt((a3 * mus**2 - 2 * a2 * mus + a1) / D)
ax[0].plot(100 * sig, 100 * mus, "k-", lw=1.2, label="frontier (excess returns)")
wt, srt = pf.tangency(mu5, V5)
xs = np.linspace(0, 100 * sig.max(), 10)
ax[0].plot(xs, srt * xs, "k--", lw=0.8, label=f"CML, slope {srt:.2f}")
for i, nm in enumerate(["Equity", "BB", "B", "CCC"]):
    ax[0].plot(100 * np.sqrt(V5[i, i]), 100 * mu5[i], "o", color="0.3", ms=4)
    ax[0].annotate(nm, (100 * np.sqrt(V5[i, i]), 100 * mu5[i]), xytext=(4, -3), textcoords="offset points")
ax[0].set_xlabel("volatility (%)"); ax[0].set_ylabel("expected excess return (%)")
ax[0].set_title("Known inputs (400-year population)"); ax[0].legend(frameon=False, loc="upper left")
ax[0].set_xlim(0, 16); ax[0].set_ylim(-1, 9)
ax[1].plot(yrs[T_EST - 1:], roll_w, "k-", lw=1)
ax[1].axhline(w_tan[1], color="0.5", ls="--", lw=1, label="true tangency weight")
ax[1].set_title("HY weight in the equity+HY tangency,\nrolling 10-year estimates"); ax[1].legend(frameon=False)
fig.savefig(FIG / "fig3_frontier.pdf"); plt.close(fig)
NUM["ch3_tan5"] = {nm: round(float(w), 3) for nm, w in zip(["Equity", "BB", "B", "CCC"], wt)}
save_num("ch3_sr_tan5", srt)

# =========================================================================
print("Chapter 4: estimation error on 60 test portfolios")
f_ew60 = R60.mean(1)


def w_ew(t):
    return np.ones(60) / 60


def w_mv(t):
    X = R60[t - T_EST + 1:t + 1]
    return pf.mv_weights(X.mean(0), np.cov(X, rowvar=False), GAMMA)


def w_gmv(t):
    return pf.gmv(np.cov(R60[t - T_EST + 1:t + 1], rowvar=False))


prev = {"w": None}


def w_gmv_c(t):
    w = pf.gmv_long_only(np.cov(R60[t - T_EST + 1:t + 1], rowvar=False), prev["w"])
    prev["w"] = w
    return w


def w_gmv_lw(t):
    return pf.gmv(pf.ledoit_wolf(R60[t - T_EST + 1:t + 1]))


def w_gmv_1f(t):
    X = R60[t - T_EST + 1:t + 1]
    return pf.gmv(pf.one_factor_cov(X, X.mean(1)))


def w_mv_lw(t):
    X = R60[t - T_EST + 1:t + 1]
    return pf.mv_weights(X.mean(0), pf.ledoit_wolf(X), GAMMA)


strategies = [("1/N", w_ew), ("MV, sample", w_mv), ("MV, Ledoit--Wolf $V$", w_mv_lw),
              ("GMV, sample", w_gmv), ("GMV, long only", w_gmv_c), ("GMV, Ledoit--Wolf", w_gmv_lw),
              ("GMV, one-factor $V$", w_gmv_1f)]
res4 = {}
for nm, fn in strategies:
    g, n, to, W = cell_backtest(fn, R60, C60, exit60)
    res4[nm] = (g, n, to, W)
bench = res4["1/N"][1]
rows = []
for nm in res4:
    g, n, to, W = res4[nm]
    s = summarise(nm, g, n, to, None if nm == "1/N" else bench)
    lev = np.abs(W[T_EST - 1:-1]).sum(1).mean()
    rows.append([nm, s["sr_gross"], s["sr_net"], 100 * s["vol"], (lev, 2), (100 * to, 1),
                 s.get("p_jkm", "--") if nm != "1/N" else "--", s.get("p_boot", "--") if nm != "1/N" else "--"])
    key = nm.split(",")[0].replace("/", "").replace(" ", "") + "_" + "".join(c for c in nm.split(",")[-1] if c.isalnum())
    NUM[f"ch4_{key}"] = {k: round(float(v), 3) for k, v in s.items() if k != "name"}
write_table("tab_ch4_estimation_error",
            ["Strategy", "SR gross", "SR net", "Vol (\\%)", "Gross lev.", "Turnover (\\%)", "$p_{JKM}$", "$p_{boot}$"], rows)
save_num("ch4_oos_months", len(bench), 0)

# =========================================================================
print("Chapter 5: Black-Litterman on 30 sector x rating portfolios")
TAU = 1 / T_EST
SR_MKT = 0.5 / SQ12
# true expected returns by rating from the population
pid30 = un.cell_ids(pop, by=("sector", "rating"))
pR30, _, _ = un.cell_panel(pop, pid30)
rating30 = np.array([r for j in range(10) for r in range(3)])
true_rating_mu = np.array([pR30[:, rating30 == r].mean() for r in range(3)])
for r, nm in enumerate(["BB", "B", "CCC"]):
    save_num(f"ch5_true_mu_{nm}", 100 * 12 * true_rating_mu[r], 2)
P_view = np.zeros(30)
P_view[rating30 == 1] = 1 / 10
P_view[rating30 == 2] = -1 / 10
q_true = true_rating_mu[1] - true_rating_mu[2]
q_wrong = -0.02 / 12                                       # "CCC beats B by 2% a year"
save_num("ch5_q_true", 100 * 12 * q_true, 2)
save_num("ch5_q_wrong", 100 * 12 * q_wrong, 2)


def bl_fn(view, scale=1.0):
    def f(t):
        X = R30[t - T_EST + 1:t + 1]
        Sigma = np.cov(X, rowvar=False)
        w_mkt = S30[t] / S30[t].sum()
        if view is None:
            P, q = None, None
        else:
            P, q = P_view[None, :], np.array([view])
        return pf.black_litterman(Sigma, w_mkt, SR_MKT, P, q, TAU, scale)[3]
    return f


capm_diff = []
for t in range(T_EST - 1, d.T - 1):
    X = R30[t - T_EST + 1:t + 1]
    Sg = np.cov(X, rowvar=False)
    wm = S30[t] / S30[t].sum()
    mc = pf.black_litterman(Sg, wm, SR_MKT, None, None, TAU)[0]
    capm_diff.append(P_view @ mc)
save_num("ch5_capm_diff_mean", 100 * 12 * np.mean(capm_diff), 2)


def w_mkt30(t):
    return S30[t] / S30[t].sum()


def w_mv30(t):
    X = R30[t - T_EST + 1:t + 1]
    Sigma = np.cov(X, rowvar=False)
    w_mkt = S30[t] / S30[t].sum()
    gamma = SR_MKT / np.sqrt(w_mkt @ Sigma @ w_mkt)
    return pf.mv_weights(X.mean(0), Sigma, gamma)


bl_strats = [("Market (size weights)", w_mkt30), ("MV, sample means", w_mv30),
             ("BL, no view", bl_fn(None)), ("BL, correct view", bl_fn(q_true)),
             ("BL, wrong view", bl_fn(q_wrong)), ("BL, wrong view, $\\Omega/10$", bl_fn(q_wrong, 0.1)),
             ("BL, correct view, $\\Omega/10$", bl_fn(q_true, 0.1))]
res5 = {}
for nm, fn in bl_strats:
    res5[nm] = cell_backtest(fn, R30, C30, exit30)
bm5 = res5["Market (size weights)"][1]
rows = []
for nm in res5:
    g, n, to, W = res5[nm]
    nob = nm.startswith("Market") or nm == "BL, no view"
    s = summarise(nm, g, n, to, None if nob else bm5)
    rows.append([nm, s["sr_gross"], s["sr_net"], 100 * s["vol"], (100 * to, 1),
                 "--" if nob else s["p_jkm"]])
    NUM["ch5_" + "".join(c for c in nm if c.isalnum())] = {k: round(float(v), 3) for k, v in s.items() if k != "name"}
write_table("tab_ch5_bl", ["Strategy", "SR gross", "SR net", "Vol (\\%)", "Turnover (\\%)", "$p_{JKM}$ vs market"], rows)

# snapshot at the last date, aggregated by rating (Figure 5)
t = d.T - 2
X = R30[t - T_EST + 1:t + 1]
Sigma = np.cov(X, rowvar=False)
w_mkt = S30[t] / S30[t].sum()
mu_capm, mu_bl, _, w_bl, g_mkt = pf.black_litterman(Sigma, w_mkt, SR_MKT, P_view[None, :], np.array([q_true]), TAU)
w_mv_last = pf.mv_weights(X.mean(0), Sigma, g_mkt)
save_num("ch5_gamma_last", g_mkt)
agg = lambda v: np.array([v[rating30 == r].sum() for r in range(3)])
aggm = lambda v: np.array([v[rating30 == r].mean() for r in range(3)])
snap = {"w_mkt/(1+tau)": agg(w_mkt) / (1 + TAU), "w_BL": agg(w_bl), "w_MV": agg(w_mv_last),
        "mu_sample": 1200 * aggm(X.mean(0)), "mu_capm": 1200 * aggm(mu_capm), "mu_BL": 1200 * aggm(mu_bl)}
rows = [[nm] + [snap[k][r] if k.startswith("mu") else 100 * snap[k][r] for k in snap] for r, nm in enumerate(["BB", "B", "CCC"])]
write_table("tab_ch5_snapshot", ["Rating", "$w_{mkt}/(1+\\tau)$", "$w_{BL}$", "$w_{MV}$", "$\\mu_{sample}$", "$\\mu_{capm}$", "$\\mu_{BL}$"], rows)
save_num("ch5_wmv_gross", np.abs(w_mv_last).sum())
save_num("ch5_wbl_gross", np.abs(w_bl).sum())

# =========================================================================
print("Chapter 6: factors and parametric portfolio policies")
Fv = F[1:]
rows = []
for k, nm in enumerate(fnames):
    f = Fv[:, k]
    tstat = f.mean() / f.std(ddof=1) * np.sqrt(len(f))
    to, tc = un.bond_costs(d, Wf[:, :, k])
    rows.append([nm, 100 * 12 * f.mean(), 100 * SQ12 * f.std(ddof=1), mt.sharpe(f), tstat,
                 np.corrcoef(f, Fv[:, 0])[0, 1], (100 * to[1:].mean(), 1), 100 * 12 * tc[1:].mean()])
    save_num(f"ch6_sr_{nm}", mt.sharpe(f)); save_num(f"ch6_t_{nm}", tstat)
    save_num(f"ch6_mean_{nm}", 100 * 12 * f.mean(), 2); save_num(f"ch6_tc_{nm}", 100 * 12 * tc[1:].mean(), 2)
write_table("tab_ch6_factors", ["Factor", "Mean (\\%)", "Vol (\\%)", "SR", "$t$", "Corr. MKT", "Turnover (\\%)", "Cost (\\%/yr)"], rows)

Xc, cnames = un.characteristics(d)
N = d.N
r_b = d.ret.mean(1)                                       # benchmark 1/N, month t
r_c = np.full((d.T, Xc.shape[2]), np.nan)
r_c[1:] = np.einsum("tnk,tn->tk", Xc[:-1], d.ret[1:]) / N
thetas = np.full((d.T, Xc.shape[2]), np.nan)
W_ppp = np.zeros((d.T, N))
W_ppp3 = np.zeros((d.T, N))
thetas3 = np.full((d.T, 3), np.nan)
for t in range(T_EST, d.T):
    th = pf.ppp_theta_active(r_c[1:t + 1], TE_TARGET)
    thetas[t] = th
    W_ppp[t] = 1 / N + Xc[t] @ th / N
    th3 = pf.ppp_theta_active(r_c[1:t + 1, :3], TE_TARGET)
    thetas3[t] = th3
    W_ppp3[t] = 1 / N + Xc[t, :, :3] @ th3 / N
W_ew = np.full((d.T, N), 1 / N)
out6 = {}
for nm, W in [("1/N", W_ew), ("PPP, 4 characteristics", W_ppp), ("PPP, without momentum", W_ppp3)]:
    g = np.einsum("tn,tn->t", W[T_EST:-1], d.ret[T_EST + 1:])
    to, tc = un.bond_costs(d, W)
    n = g - tc[T_EST + 1:]
    out6[nm] = (g, n, to[T_EST + 1:].mean())
rows = []
for nm, (g, n, to) in out6.items():
    s = summarise(nm, g, n, to, None if nm == "1/N" else out6["1/N"][1])
    rows.append([nm, s["sr_gross"], s["sr_net"], 100 * s["vol"], (100 * to, 1),
                 "--" if nm == "1/N" else s["p_jkm"], "--" if nm == "1/N" else s["p_boot"]])
    NUM["ch6_" + "".join(c for c in nm if c.isalnum())] = {k: round(float(v), 3) for k, v in s.items() if k != "name"}
write_table("tab_ch6_ppp", ["Policy", "SR gross", "SR net", "Vol (\\%)", "Turnover (\\%)", "$p_{JKM}$", "$p_{boot}$"], rows)
# absolute-utility BSV rule with gamma = 5 for comparison (last date)
th_bsv = pf.ppp_theta(r_c[1:], r_b[1:], GAMMA)
for k, nm in enumerate(cnames):
    save_num(f"ch6_theta_bsv_{nm}", th_bsv[k], 2)
te_real = [np.std(np.einsum("tn,tn->t", W_ppp[T_EST:-1] - 1 / N, d.ret[T_EST + 1:])) * SQ12]
save_num("ch6_te_realised", 100 * te_real[0], 2)
for k, nm in enumerate(cnames):
    save_num(f"ch6_theta_last_{nm}", thetas[-1, k], 2)
    save_num(f"ch6_theta_first_{nm}", thetas[T_EST, k], 2)
# parameter count
NUM["ch6_params"] = {"sample": d.N * (d.N + 3) // 2, "one_factor": 3 * d.N + 2,
                     "five_factor": 2 * d.N + 2 * 5 + d.N * 5, "ppp": 4}

fig, ax = plt.subplots(1, 2, figsize=(9, 3))
for k, nm in enumerate(cnames):
    ax[0].plot(yrs[T_EST:], thetas[T_EST:, k], color=GREYS[k], lw=1.2, ls=["-", "-", "--", ":"][k], label=nm)
ax[0].axhline(0, color="k", lw=0.5); ax[0].set_title("PPP coefficients $\\theta$ (expanding window)")
ax[0].legend(frameon=False, ncol=2, loc="center left")
for k, nm in enumerate(fnames[1:], start=1):
    ax[1].plot(yrs[1:], np.cumsum(Fv[:, k]), color=GREYS[min(k - 1, 3)], lw=1, ls=["-", "-", "--", ":"][k - 1], label=nm)
ax[1].set_title("cumulative long--short factor returns"); ax[1].legend(frameon=False, ncol=2)
fig.savefig(FIG / "fig6_ppp.pdf"); plt.close(fig)

# =========================================================================
print("Chapter 7: volatility timing")
rv = d.rv
rows = []
mm = {}
for k, nm in enumerate(fnames):
    f = F[1:, k]
    s_lag = rv[:-1]                                   # RV of month t scales f_{t+1}
    fs = f / s_lag
    fs = fs * f.std() / fs.std()
    beta = np.cov(fs, f)[0, 1] / f.var(ddof=1)
    resid = fs - beta * f
    a = resid.mean()
    se_a = stats.linregress(f, fs).intercept_stderr
    AR = SQ12 * a / resid.std(ddof=1)
    sr_f = mt.sharpe(f)
    comb_is = np.sqrt(sr_f**2 + AR**2)
    # real-time combination of f and f_sigma (expanding window, Cederburg et al.)
    oos, oos_f = [], []
    for t in range(T_EST, len(f)):
        Y = np.column_stack([f[:t], fs[:t]])
        w = np.linalg.solve(np.cov(Y, rowvar=False), Y.mean(0))
        w = w / np.abs(w).sum()
        oos.append(w @ np.array([f[t], fs[t]]))
        oos_f.append(f[t])
    oos, oos_f = np.array(oos), np.array(oos_f)
    rows.append([nm, sr_f, 100 * 12 * a, a / se_a, AR, comb_is, mt.sharpe(oos_f), mt.sharpe(oos), mt.sharpe(fs)])
    mm[nm] = dict(sr_f=sr_f, alpha=100 * 12 * a, t=a / se_a, AR=AR, comb=comb_is, oos_f=mt.sharpe(oos_f),
                  oos_comb=mt.sharpe(oos), sr_fs=mt.sharpe(fs))
NUM["ch7_mm"] = {k: {kk: round(float(vv), 3) for kk, vv in v.items()} for k, v in mm.items()}
write_table("tab_ch7_mm", ["Factor", "SR$_f$", "$\\alpha$ (\\%)", "$t(\\alpha)$", "AR", "$\\sqrt{SR_f^2+AR^2}$",
                           "SR$_f$ OOS", "Comb. OOS", "SR$(f^\\sigma)$"], rows)

# DMU: unconditional vs conditional multifactor MV with bond-level costs
sig_t = np.sqrt(rv)
Fn = F.copy()
res7 = {}
for label, cond in [("UMV", False), ("CMV", True)]:
    W_bond = np.zeros((d.T, d.N))
    W_fac = np.zeros((d.T, d.N, 5))
    th_hist = np.full((d.T, 5), np.nan)
    for t in range(T_EST, d.T - 1):
        Fh = Fn[1:t + 1]                               # factor returns months 1..t
        sl = sig_t[0:t]                                # sigma known at month 0..t-1
        sbar = sl.mean()
        if cond:
            Xh = np.column_stack([Fh, Fh / (sl[:, None] / sbar)])
            c = pf.mv_nonneg(Xh, GAMMA)
            c = c * VOL_TARGET / np.sqrt(c @ np.cov(Xh, rowvar=False) @ c)
            th = c[:5] + c[5:] / (sig_t[t] / sbar)
        else:
            c = pf.mv_nonneg(Fh, GAMMA)
            th = c * VOL_TARGET / np.sqrt(c @ np.cov(Fh, rowvar=False) @ c)
        th_hist[t] = th
        W_fac[t] = Wf[t] * th[None, :]
        W_bond[t] = W_fac[t].sum(1)
    g = np.einsum("tn,tn->t", W_bond[T_EST:-1], d.ret[T_EST + 1:])
    to_net, tc_net = un.bond_costs(d, W_bond)
    tc_sep = np.zeros(d.T)
    for k in range(5):
        tc_sep += un.bond_costs(d, W_fac[:, :, k])[1]
    sl_ = slice(T_EST + 1, d.T)
    n_net = g - tc_net[sl_]
    n_sep = g - tc_sep[sl_]
    n_half = g - 0.5 * tc_net[sl_]
    res7[label] = dict(g=g, n_net=n_net, n_sep=n_sep, n_half=n_half, tc_net=tc_net[sl_].mean(), tc_sep=tc_sep[sl_].mean(),
                       th=th_hist)
rows = []
for label, r in res7.items():
    rows.append([label, mt.sharpe(r["g"]), mt.sharpe(r["n_sep"]), mt.sharpe(r["n_net"]), mt.sharpe(r["n_half"]),
                 100 * r["tc_sep"], 100 * r["tc_net"], 100 * SQ12 * r["g"].std(ddof=1)])
    for key in ["g", "n_sep", "n_net", "n_half"]:
        save_num(f"ch7_{label}_sr_{key}", mt.sharpe(r[key]))
    save_num(f"ch7_{label}_tc_sep", 100 * r["tc_sep"]); save_num(f"ch7_{label}_tc_net", 100 * r["tc_net"])
write_table("tab_ch7_dmu", ["", "SR gross", "SR net (a)", "SR net (b)", "SR net (c)",
                            "TC (a), \\%/m", "TC (b), \\%/m", "Vol (\\%)"], rows)
for key in ["g", "n_net", "n_half"]:
    tst = mt.jkm_test(res7["CMV"][key], res7["UMV"][key])
    save_num(f"ch7_p_cmv_umv_{key}", tst["p"])
    save_num(f"ch7_p_boot_cmv_umv_{key}", mt.bootstrap_sharpe_test(res7["CMV"][key], res7["UMV"][key], B=1000)["p"])

# slope of next-month factor return on current volatility
slopes = []
for k, nm in enumerate(fnames):
    lr = stats.linregress(sig_t[:-1], F[1:, k] / F[1:, k].std())
    slopes.append((nm, lr.slope, lr.slope / lr.stderr))
NUM["ch7_slopes"] = {nm: [round(float(b), 3), round(float(tt), 2)] for nm, b, tt in slopes}

fig, ax = plt.subplots(1, 2, figsize=(9, 3))
labels = ["gross", "net, no netting", "net, netting"]
xx = np.arange(3)
for j, label in enumerate(["UMV", "CMV"]):
    vals = [mt.sharpe(res7[label][k]) for k in ["g", "n_sep", "n_net"]]
    b = ax[0].bar(xx + (j - 0.5) * 0.35, vals, 0.35, color=["0.8", "0.3"][j], edgecolor="k", lw=0.5, label=label)
    ax[0].bar_label(b, fmt="%.2f", fontsize=7)
ax[0].set_xticks(xx, labels); ax[0].set_ylabel("annual Sharpe ratio (OOS)"); ax[0].legend(frameon=False)
ax[0].set_title("Timing a multifactor HY portfolio")
q = pd.qcut(sig_t[:-1], 5, labels=False)
mk = F[1:, 0]
mmean = [12 * 100 * mk[q == i].mean() for i in range(5)]
mvar = [100 * SQ12 * mk[q == i].std() for i in range(5)]
ax[1].bar(np.arange(5) - 0.18, mmean, 0.36, color="0.75", edgecolor="k", lw=0.5, label="mean (%/yr)")
ax[1].bar(np.arange(5) + 0.18, mvar, 0.36, color="0.3", edgecolor="k", lw=0.5, label="volatility (%/yr)")
ax[1].set_xticks(range(5), ["calm", "2", "3", "4", "turbulent"]); ax[1].legend(frameon=False)
ax[1].set_title("MKT next month, by quintile of $\\sqrt{RV_t}$")
fig.savefig(FIG / "fig7_timing.pdf"); plt.close(fig)
NUM["ch7_quintile_mean"] = [round(float(x), 2) for x in mmean]
NUM["ch7_quintile_vol"] = [round(float(x), 2) for x in mvar]

# =========================================================================
print("Chapter 8: systematic and unsystematic risk (60 test portfolios)")
pid60 = un.cell_ids(pop)
pR60, _, _ = un.cell_panel(pop, pid60)
mu_p, V_p = pR60.mean(0), np.cov(pR60, rowvar=False)
lam, E = np.linalg.eigh(V_p); lam, E = lam[::-1], E[:, ::-1]
sr2_max = mu_p @ np.linalg.solve(V_p, mu_p)
pc_sr2 = (E.T @ mu_p) ** 2 / lam
save_num("ch8_pop_sr_max", np.sqrt(12 * sr2_max))
NUM["ch8_pop_share_var"] = [round(float(x), 2) for x in 100 * lam[:5] / lam.sum()]
NUM["ch8_pop_share_sr2"] = [round(float(x), 1) for x in 100 * np.cumsum(pc_sr2[:5]) / sr2_max]
NUM["ch8_pop_cum_var"] = [round(float(x), 1) for x in 100 * np.cumsum(lam[:5]) / lam.sum()]
lam_s = np.sort(np.linalg.eigvalsh(np.cov(R60, rowvar=False)))[::-1]
NUM["ch8_sample_cum_var"] = [round(float(x), 1) for x in 100 * np.cumsum(lam_s[:5]) / lam_s.sum()]
save_num("ch8_K_er", pf.eigen_ratio_K(np.cov(R60, rowvar=False)), 0)


def scaled(w, V):
    return w / np.sqrt(w @ V @ w) * 0.01


def cv_delta(X, K, grid, folds=5):
    T = len(X)
    edges = np.linspace(0, T, folds + 1).astype(int)
    best, best_sr = 0.0, -np.inf
    for dl in grid:
        out = []
        for i in range(folds):
            te = np.arange(edges[i], edges[i + 1])
            tr = np.setdiff1d(np.arange(T), te)
            w = pf.pur_weights(X[tr], K, dl)
            w = scaled(w, np.cov(X[tr], rowvar=False))
            out.append(X[te] @ w)
        o = np.concatenate(out)
        s = o.mean() / o.std()
        if s > best_sr:
            best, best_sr = dl, s
    return best


grid = [0.0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5]
models = {"1/N": None, "PCA, $K=1$": (1, 0.0), "PCA, $K=3$": (3, 0.0), "PCA, $K=10$": (10, 0.0),
          "PCA, $K=20$": (20, 0.0), "PUR, $K=1$, $\\delta$ by CV": (1, "cv"), "PUR, $K=3$, $\\delta$ by CV": (3, "cv")}
oos8 = {m: [] for m in models}
fixed = {dl: [] for dl in grid}
chosen = []
for s0 in range(0, d.T - T_EST - 11, 12):
    tr = R60[s0:s0 + T_EST]
    te = R60[s0 + T_EST:s0 + T_EST + 12]
    Vtr = np.cov(tr, rowvar=False)
    for m, spec in models.items():
        if spec is None:
            w = np.ones(60) / 60
        else:
            K, dl = spec
            if dl == "cv":
                dl = cv_delta(tr, K, grid)
                if K == 1:
                    chosen.append(dl)
            w = pf.pur_weights(tr, K, dl)
        oos8[m].append(te @ scaled(w, Vtr))
    for dl in grid:
        fixed[dl].append(te @ scaled(pf.pur_weights(tr, 1, dl), Vtr))
rows = []
for m in models:
    o = np.concatenate(oos8[m])
    rows.append([m, mt.sharpe(o), (o.mean() / o.std(ddof=1), 3)])
    NUM["ch8_oos_" + "".join(c for c in m if c.isalnum())] = round(float(mt.sharpe(o)), 3)
write_table("tab_ch8_pur", ["Model", "SR (annual)", "SR (monthly)"], rows)
NUM["ch8_delta_chosen"] = [float(x) for x in chosen]
o_pur = np.concatenate(oos8["PUR, $K=1$, $\\delta$ by CV"])
o_pca = np.concatenate(oos8["PCA, $K=1$"])
save_num("ch8_p_pur_pca", mt.jkm_test(o_pur, o_pca)["p"])
save_num("ch8_pboot_pur_pca", mt.bootstrap_sharpe_test(o_pur, o_pca, B=1000)["p"])
save_num("ch8_oos_months", len(o_pur), 0)
fig, ax = plt.subplots(1, 2, figsize=(9, 3))
ax[0].bar(np.arange(1, 6) - 0.18, NUM["ch8_pop_cum_var"], 0.36, color="0.75", edgecolor="k", lw=0.5, label="cum. share of variance")
ax[0].bar(np.arange(1, 6) + 0.18, NUM["ch8_pop_share_sr2"], 0.36, color="0.3", edgecolor="k", lw=0.5, label="cum. share of $SR^2_{\\max}$")
ax[0].set_xlabel("number of principal components $K$"); ax[0].set_ylabel("%"); ax[0].set_ylim(0, 100)
ax[0].legend(frameon=False, loc="upper left", ncol=1)
ax[0].set_title("Known inputs: PCs explain risk, not reward")
srs = [mt.sharpe(np.concatenate(fixed[dl])) for dl in grid]
ax[1].plot(grid, srs, "ko-", ms=3, lw=1)
ax[1].set_xlabel("$\\delta_{apt}$ (monthly SR bound on alphas), $K=1$"); ax[1].set_ylabel("OOS annual SR")
ax[1].set_title("Rolling windows: pricing $\\alpha$ pays, up to a point")
fig.savefig(FIG / "fig8_pur.pdf"); plt.close(fig)
NUM["ch8_fixed_delta_sr"] = {str(dl): round(float(s), 3) for dl, s in zip(grid, srs)}

(ROOT / "results" / "numbers.json").write_text(json.dumps(NUM, indent=1))
print("Done. Numbers in results/numbers.json")
