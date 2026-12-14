"""Checks that the code reproduces the identities derived in the course.

Run with:  python -m pytest -q
"""
import numpy as np

from hyqpm import metrics as mt
from hyqpm import portfolios as pf

rng = np.random.default_rng(0)


def random_cov(n):
    A = rng.normal(size=(n, n))
    return A @ A.T / n + 0.1 * np.eye(n)


def test_gmv_uncorrelated_is_inverse_variance():           # Ch. 3-4, Derivation 1
    sig = np.array([0.10, 0.20, 0.30])
    w = pf.gmv(np.diag(sig**2))
    expected = (1 / sig**2) / (1 / sig**2).sum()
    assert np.allclose(w, expected)
    assert np.allclose(w, [0.735, 0.184, 0.082], atol=1e-3)


def test_tangency_does_not_depend_on_gamma():                # Ch. 3, Derivation 2
    V, mu = random_cov(5), rng.normal(0.05, 0.02, 5)
    w1, w5 = pf.mv_weights(mu, V, 1.0), pf.mv_weights(mu, V, 5.0)
    assert np.allclose(w1 / w1.sum(), w5 / w5.sum())
    w_tan, sr = pf.tangency(mu, V)
    assert np.isclose(sr, (w_tan @ mu) / np.sqrt(w_tan @ V @ w_tan))


def test_black_litterman_no_views():                        # Ch. 5, Derivation 3
    V, tau = random_cov(4), 0.05
    w_mkt = np.array([0.4, 0.3, 0.2, 0.1])
    mu_capm, mu_bl, _, w_bl, gamma = pf.black_litterman(V, w_mkt, 0.4, None, None, tau)
    assert np.allclose(mu_capm, gamma * V @ w_mkt)
    assert np.allclose(w_bl, w_mkt / (1 + tau))


def test_black_litterman_one_asset_precision_weights():      # Ch. 5, Derivation 2
    sigma, tau, omega = 0.2, 1 / 60, (1 / 60) * 0.04
    V = np.array([[sigma**2]])
    w_mkt = np.array([1.0])
    mu_capm = pf.black_litterman(V, w_mkt, 0.25, None, None, tau)[0][0]
    q = mu_capm + 0.05
    mu_bl = pf.black_litterman(V, w_mkt, 0.25, np.array([[1.0]]), np.array([q]), tau, omega / (tau * sigma**2))[1][0]
    assert np.isclose(mu_bl, 0.5 * mu_capm + 0.5 * q)        # omega = tau sigma^2 -> psi = 1/2


def test_black_litterman_only_view_assets_move():            # He-Litterman (1999)
    V, tau = random_cov(4), 0.05
    w_mkt = np.array([0.4, 0.3, 0.2, 0.1])
    P = np.array([[1.0, -1.0, 0.0, 0.0]])
    w_bl = pf.black_litterman(V, w_mkt, 0.4, P, np.array([0.03]), tau)[3]
    tilt = w_bl - w_mkt / (1 + tau)
    assert np.allclose(tilt[2:], 0, atol=1e-10)
    assert np.isclose(tilt[0], -tilt[1])


def test_sharpe_se_and_jkm():                                # Ch. 2, Derivation 6
    r = rng.normal(0.01, 0.05, 240)
    sr = r.mean() / r.std(ddof=1)
    assert np.isclose(mt.se_sharpe(r), np.sqrt((1 + 0.5 * sr**2) / 240))
    b = 0.8 * r + rng.normal(0.002, 0.03, 240)
    assert np.isclose(mt.jkm_test(r, b)["z"], -mt.jkm_test(b, r)["z"])


def test_lo_multiplier_iid_is_sqrt12():                      # Ch. 2, Lo (2002)
    r = rng.normal(0, 1, 200_000)
    assert abs(mt.lo_multiplier(r) - np.sqrt(12)) < 0.02


def test_ppp_no_benchmark_orthogonal_factors():              # Ch. 6, Derivation 5
    F = rng.normal(size=(100_000, 2)) * [0.04, 0.02] + [0.004, 0.002]
    theta = pf.ppp_theta(F, np.zeros(len(F)), 4.0)
    assert np.allclose(theta, F.mean(0) / (4.0 * F.var(0)), rtol=0.05)


def test_pur_delta_zero_is_pca():                            # Ch. 8
    X = rng.normal(0.005, 0.03, (120, 10)) + rng.normal(0, 0.03, (120, 1))
    ER0, _ = pf.pur_fit(X, 1, 0.0)
    ER1, _ = pf.pur_fit(X, 1, 10.0)                          # bound not binding
    assert np.allclose(ER1, X.mean(0))
    assert not np.allclose(ER0, X.mean(0))
