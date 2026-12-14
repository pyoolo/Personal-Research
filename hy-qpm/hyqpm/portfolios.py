"""Portfolio rules from Chapters 3-8, in the course's notation."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf

# ----------------------------------------------------------------- Chapter 3


def mv_weights(mu, V, gamma):
    """w = (1/gamma) V^{-1} (mu - R_f 1); mu are excess returns."""
    return np.linalg.solve(V, mu) / gamma


def tangency(mu, V):
    x = np.linalg.solve(V, mu)
    return x / x.sum(), np.sqrt(mu @ x)


def gmv(V):
    x = np.linalg.solve(V, np.ones(len(V)))
    return x / x.sum()


def risk_shares(w, V):
    """Share of portfolio variance of each asset: w_n sigma_np / sigma_p^2."""
    s = V @ w
    return w * s / (w @ s)


# ----------------------------------------------------------------- Chapter 4


def gmv_long_only(V, w0=None):
    N = len(V)
    w0 = np.ones(N) / N if w0 is None else w0
    res = minimize(lambda w: w @ V @ w, w0, jac=lambda w: 2 * V @ w, method="SLSQP",
                   bounds=[(0, 1)] * N,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1,
                                 "jac": lambda w: np.ones(N)}],
                   options={"maxiter": 200, "ftol": 1e-12})
    return res.x


def ledoit_wolf(X):
    return LedoitWolf().fit(X).covariance_


def one_factor_cov(X, f):
    """V = s_m^2 beta beta' + diag(sigma_e^2) (single-factor model, Ch. 6)."""
    Xc, fc = X - X.mean(0), f - f.mean()
    beta = Xc.T @ fc / (fc @ fc)
    resid = Xc - np.outer(fc, beta)
    return f.var(ddof=1) * np.outer(beta, beta) + np.diag(resid.var(0, ddof=1))


# ----------------------------------------------------------------- Chapter 5


def black_litterman(Sigma, w_mkt, sr_mkt, P, q, tau, omega_scale=1.0):
    """Black-Litterman posterior moments and weights.

    gamma_mkt = SR_mkt / sigma_mkt; mu_capm = gamma_mkt Sigma w_mkt (excess);
    Omega = omega_scale * diag(P tau Sigma P').
    Returns (mu_capm, mu_BL, Sigma_BL, w_BL, gamma_mkt).
    """
    sig_mkt = np.sqrt(w_mkt @ Sigma @ w_mkt)
    gamma = sr_mkt / sig_mkt
    mu_capm = gamma * Sigma @ w_mkt
    if P is None:
        A = tau * Sigma
        mu_bl = mu_capm
    else:
        P = np.atleast_2d(P)
        Omega = omega_scale * np.diag(np.diag(P @ (tau * Sigma) @ P.T))
        inv_tS = np.linalg.inv(tau * Sigma)
        A = np.linalg.inv(inv_tS + P.T @ np.linalg.inv(Omega) @ P)
        mu_bl = A @ (inv_tS @ mu_capm + P.T @ np.linalg.inv(Omega) @ np.atleast_1d(q))
    Sigma_bl = Sigma + A
    w_bl = np.linalg.solve(Sigma_bl, mu_bl) / gamma
    return mu_capm, mu_bl, Sigma_bl, w_bl, gamma


# ----------------------------------------------------------------- Chapter 6


def ppp_theta(r_c, r_b, gamma):
    """theta = (1/gamma) V[r_c]^{-1} (E[r_c] - gamma C[r_c, r_b])  (BSV 2009)."""
    C = np.cov(np.column_stack([r_b, r_c]), rowvar=False)
    return np.linalg.solve(C[1:, 1:], r_c.mean(0) - gamma * C[1:, 0]) / gamma


def ppp_theta_active(r_c, te_target):
    """Benchmark-relative parametric policy (an active HY manager).

    The client holds the benchmark; the manager maximises
    E[theta' r_c] - (gamma_A / 2) V[theta' r_c], i.e. theta = V[r_c]^{-1} E[r_c] / gamma_A,
    with gamma_A set so that the ex-ante tracking error equals te_target.
    Unlike the absolute-utility rule `ppp_theta`, there is no hedging term.
    """
    V = np.atleast_2d(np.cov(r_c, rowvar=False))
    x = np.linalg.solve(V, r_c.mean(0))
    return x * te_target / np.sqrt(x @ V @ x)


# ----------------------------------------------------------------- Chapter 7


def mv_nonneg(X, gamma):
    """max c'E[X] - gamma/2 c'V[X]c  s.t. c >= 0 (DMU-style a_k, b_k >= 0)."""
    m, V = X.mean(0), np.cov(X, rowvar=False)
    K = len(m)
    x0 = np.clip(np.linalg.solve(V, m) / gamma, 0, None)
    res = minimize(lambda c: -(c @ m) + 0.5 * gamma * c @ V @ c, x0,
                   jac=lambda c: -m + gamma * V @ c, method="L-BFGS-B",
                   bounds=[(0, None)] * K)
    return res.x


# ----------------------------------------------------------------- Chapter 8


def eigen_ratio_K(V, kmax=10):
    lam = np.sort(np.linalg.eigvalsh(V))[::-1]
    return int(np.argmax(lam[:kmax] / lam[1:kmax + 1]) + 1)


def pur_fit(X, K, delta):
    """PUR model (Dello-Preite, Uppal, Zaffaroni, Zviadadze 2025), simplified.

    X: (T, N) excess returns. Systematic risk = first K principal components
    (scaled to unit variance); unsystematic reward alpha shrunk so that
    alpha' Ve^{-1} alpha <= delta^2. delta = 0 gives the pure PCA model.
    Returns (E[R], V_R).
    """
    T, N = X.shape
    V = np.cov(X, rowvar=False)
    lam, E = np.linalg.eigh(V)
    E = E[:, ::-1][:, :K]
    lam = lam[::-1][:K]
    F = (X - X.mean(0)) @ E / np.sqrt(lam)                     # unit-variance PCs
    F = F + (X.mean(0) @ E / np.sqrt(lam))                     # keep their means
    Fc = F - F.mean(0)
    beta = (X - X.mean(0)).T @ Fc @ np.linalg.inv(Fc.T @ Fc)   # N x K
    lam_hat = F.mean(0)
    resid = X - X.mean(0) - Fc @ beta.T
    Ve_data = np.cov(resid, rowvar=False)
    theta = N / (N + T)
    Ve = theta * np.trace(Ve_data) / N * np.eye(N) + (1 - theta) * Ve_data
    a_unc = X.mean(0) - beta @ lam_hat
    q = np.sqrt(a_unc @ np.linalg.solve(Ve, a_unc))
    a = a_unc * (min(1.0, delta / q) if q > 0 else 0.0)
    ER = beta @ lam_hat + a
    VR = beta @ np.atleast_2d(np.cov(F, rowvar=False)) @ beta.T + Ve
    return ER, VR


def pur_weights(X, K, delta):
    ER, VR = pur_fit(X, K, delta)
    return np.linalg.solve(VR, ER)
