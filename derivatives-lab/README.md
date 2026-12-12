# Derivatives Lab

An interactive pricing and risk workstation for learning derivatives. It looks like a trading terminal. Move any input and every price, Greek and chart reprices live. Each section opens with the **key idea** and four **guided experiments**, and ends with the **theory and formulas**.

The app runs entirely in the browser. There is no build step, no server and no framework: plain HTML, CSS and JavaScript, with [Plotly](https://plotly.com/javascript/) for the charts.

## Sections

| # | Section | What you can explore |
|---|---------|----------------------|
| 1 | Black–Scholes & Greeks | Price and 8 Greeks (Δ, Γ, vega, θ, ρ, vanna, volga, charm) against spot, against time, and as a spot × maturity map |
| 2 | Trader P&L & hedging | Dollar Greeks, "gamma pays for theta", Taylor P&L explain against full revaluation, Monte Carlo delta hedging (realised vs implied vol) |
| 3 | Option strategies | 12 presets and editable legs: P&L today, at a chosen horizon and at expiry; break-evens; spot × vol-shift P&L map |
| 4 | Volatility surface | 3D surface, smiles, ATM term structure and forward vol, Breeden–Litzenberger density, calendar-arbitrage check, event vol |
| 5 | Exotic options | Barriers (in–out parity, discrete monitoring), digitals with skew adjustment, one-touch, Asians (Kemna–Vorst, Monte Carlo with control variate), Margrabe, forward start and cliquet, variance swaps |
| 6 | Models & numerics | CRR binomial tree (European/American), Monte Carlo convergence and antithetics, Heston via Fourier inversion, CEV and displaced diffusion |
| 7 | FX, rates & credit | Garman–Kohlhagen with an RR/BF smile, zero curve, caps and floors, swaptions, CDS pricing and CVA |

## Run it

**Locally:** open `index.html` in any modern browser. You need an internet connection, because Plotly and the font load from a CDN.

**On GitHub Pages:**
1. Push this folder to a GitHub repository, with `index.html` at the root of the repository.
2. Go to **Settings → Pages**. Under Source, choose **Deploy from a branch**, then branch `main` and folder `/ (root)`, then click Save.
3. After a minute or two the site is live at `https://<your-username>.github.io/<repo-name>/`.

## Project structure

```
derivatives-lab/
├── index.html          page structure and header
├── css/style.css       terminal-style theme
├── js/engine.js        pricing engine: pure functions, no dependencies
├── js/app.js           user interface: controls, charts, tabs
├── tests/engine.test.js  numerical checks for the engine
├── package.json        lets you run the tests with `npm test`
└── .nojekyll           tells GitHub Pages to serve files as they are
```

## Tests

The pricing engine is also a Node module. The tests check reference prices, compare every Greek with finite differences, and verify the no-arbitrage identities (put–call parity, in + out = vanilla, cap − floor = swap). They also check model limits: Heston reduces to Black–Scholes, and the binomial tree converges to it.

```bash
node tests/engine.test.js   # or: npm test
```

## Models and conventions

- Black–Scholes–Merton with a continuous dividend yield. Vega is per 1 vol point, rho per 1% rate, theta per calendar day. The trader tab uses 252 trading days.
- Barriers: Reiner–Rubinstein closed forms. Discrete monitoring uses the Broadie–Glasserman–Kou correction.
- Heston: the "little trap" characteristic function with the Lewis (2000) single-integral formula.
- CEV: Hagan–Woodward implied-vol approximation.
- Rates: Black (lognormal) model on a Nelson–Siegel-style curve, with quarterly caplets and an annual fixed leg.
- Credit: flat hazard rate, quarterly premiums with accrual on default. CVA uses stylised exposure profiles.

The app is for education only. It is not intended for trading or risk decisions.

## License

MIT. See `LICENSE`.
