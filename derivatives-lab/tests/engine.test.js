// Run with: node tests/engine.test.js   (or: npm test)
// Checks the pricing engine against known values, finite differences and no-arbitrage identities.
const E = require('../js/engine.js');

let passed = 0, failed = 0;
function check(name, got, want, tol) {
  const ok = Math.abs(got - want) <= tol;
  ok ? passed++ : failed++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}: got ${got.toFixed(6)}, want ${want.toFixed(6)} (±${tol})`);
}

// 1. Black–Scholes reference values
const A = E.greeks(100, 100, 1, 0.02, 0, 0.2, 1);
check('ATM 1Y call price', A.price, 8.916, 5e-4);
check('ATM 1Y call delta', A.delta, 0.579, 5e-4);
check('ATM 1Y gamma', A.gamma, 0.0196, 5e-5);
check('ATM 1Y vega per vol pt', A.vega / 100, 0.391, 5e-4);
check('OTM 6M call (q = 1%)', E.bs(100, 105, 0.5, 0.03, 0.01, 0.25, 1), 5.350, 5e-4);
check('OTM 6M put (q = 1%)', E.bs(100, 105, 0.5, 0.03, 0.01, 0.25, -1), 9.285, 5e-4);
check('ATM 1M call (r = 0)', E.bs(100, 100, 1 / 12, 0, 0, 0.2, 1), 2.303, 5e-4);

// 2. Greeks against finite differences (put, with dividends)
const S = 105, K = 100, T = 0.7, r = 0.03, q = 0.01, v = 0.25, h = 1e-4;
const P = (s = S, vol = v, t = T, rr = r) => E.bs(s, K, t, rr, q, vol, -1);
const G = E.greeks(S, K, T, r, q, v, -1);
check('delta vs FD', G.delta, (P(S + h) - P(S - h)) / (2 * h), 1e-6);
check('gamma vs FD', G.gamma, (P(S + 0.01) - 2 * P() + P(S - 0.01)) / 1e-4, 1e-5);
check('vega vs FD', G.vega, (P(S, v + h) - P(S, v - h)) / (2 * h), 1e-5);
check('theta vs FD', G.theta, -(P(S, v, T + h) - P(S, v, T - h)) / (2 * h), 1e-5);
check('rho vs FD', G.rho, (P(S, v, T, r + h) - P(S, v, T, r - h)) / (2 * h), 1e-5);

// 3. Put–call parity
const C = E.bs(S, K, T, r, q, v, 1);
check('put–call parity', C - P(), S * Math.exp(-q * T) - K * Math.exp(-r * T), 1e-10);

// 4. Barrier in–out parity
for (const [kind, H] of [['d', 90], ['u', 110]]) for (const cp of [1, -1]) {
  const sum = E.barrier(100, 100, H, 1, 0.05, 0.02, 0.25, cp, kind + 'i') + E.barrier(100, 100, H, 1, 0.05, 0.02, 0.25, cp, kind + 'o');
  check(`in + out = vanilla (${kind}, ${cp > 0 ? 'call' : 'put'})`, sum, E.bs(100, 100, 1, 0.05, 0.02, 0.25, cp), 1e-10);
}

// 5. Heston collapses to Black–Scholes when vol of vol -> 0
check('Heston -> BS', E.hestonCallFwd(100, 110, 1, { kappa: 2, theta: 0.04, sigma: 0.001, rho: 0, v0: 0.04 }), E.black(100, 110, 1, 0.2), 1e-3);

// 6. Binomial converges to Black–Scholes
check('CRR (N = 500) -> BS put', E.crr(100, 100, 1, 0.05, 0, 0.2, 500, -1, false), E.bs(100, 100, 1, 0.05, 0, 0.2, -1), 1e-2);

// 7. Asian: geometric <= arithmetic (AM–GM)
const geo = E.asianGeo(100, 100, 1, 0.05, 0, 0.3, 12), mc = E.asianMC(100, 100, 1, 0.05, 0, 0.3, 12, 20000, 3);
check('geometric Asian below arithmetic', Math.min(geo, mc.cv), geo, 0);

// 8. Cap − floor = payer swap
const curve = { sht: 0.02, lng: 0.035, hump: 0, tau: 2 };
let swap = 0; for (let i = 1; i < 20; i++) { const t = i * 0.25; swap += 0.25 * E.DF(t + 0.25, curve) * ((E.DF(t, curve) / E.DF(t + 0.25, curve) - 1) / 0.25 - 0.03); }
check('cap − floor = swap', E.capFloor(5, 0.03, 0.2, curve, 1) - E.capFloor(5, 0.03, 0.2, curve, -1), swap, 1e-12);

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
