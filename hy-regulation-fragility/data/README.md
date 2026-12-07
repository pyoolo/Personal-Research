# Data

## Bloomberg (not included)

The Bloomberg workbooks are licensed and **must not be committed**. Place them here:

```
data/raw/bloomberg/BBG_Credit_Monitor.xlsx
data/raw/bloomberg/BBG_Credit_Quant.xlsx
data/raw/bloomberg/BBG_Credit_Series.xlsx
```

Daily data, 2 January 2007 – 17 November 2026. The pipeline reads:

- `BBG_Credit_Monitor.xlsx`, sheet `Analisi`: header on row 4, data from row 6, date column `Data`. Columns used: US HY OAS, US IG corporate OAS, Pan-Euro HY OAS, Euro IG corporate OAS (all in percentage points), CDX HY 5Y (spread), CDX IG 5Y, iTraxx Crossover 5Y, ETF premium/discount to NAV (HYG, JNK, LQD, BKLN), IHYG and IEAC price and NAV, VIX, VSTOXX, MOVE, Credit VIX HY (CDX), S&P 500, Euro Stoxx 50, UST 10Y yield, Bund 10Y yield, WTI, Bloomberg US Financial Conditions, US HY / US IG / Pan-Euro HY total return.
- `BBG_Credit_Quant.xlsx`, one block per ticker (ticker in row 1, field names in row 2, dates in the block's first column):
  - `ETF_Flows`: HYG, JNK, USHY, SHYG, ANGL, LQD, BKLN (US Equity), IHYG LN — fields `EQY_SH_OUT`, `FUND_NET_ASSET_VAL`
  - `Equity`: SPX, SX5E, BKX, SX7E, RTY Index — `PX_LAST`
  - `Cash_Indices`: LUATTRUU, LEATTREU, LF98OAS, LUACOAS, LP01OAS Index — `PX_LAST`
- `BBG_Credit_Series.xlsx` is part of the original download but not used by the current pipeline.

If your workbook layout differs, adapt `src/01_load_bloomberg.py` and the column names in `src/02_build_panel.py`.

## NY Fed Primary Dealer Statistics (included)

Weekly net positions of primary dealers (week ending Wednesday), downloaded on 1 December 2026 from
<https://www.newyorkfed.org/markets/counterparties/primary-dealers-statistics> → Net Positions. Values in USD millions.

| File pattern | Series | Content |
| --- | --- | --- |
| `nyfed_netpos_hy_*.xlsx` | `PDPOSCSBND-BEL` (2013–2014); `-BELL13`, `-BELG13`, `-BELG5L10`, `-BELG10` (2015–) | Corporate bonds below investment grade |
| `nyfed_netpos_ig_*.xlsx` | `PDPOSCSBND-L13`, `-G13` (2013–2014); `-L13`, `-G13`, `-G5L10`, `-G10` (2015–) | Corporate bonds, investment grade |
| `nyfed_netpos_ust-bills_*.xlsx` | `PDPOSGS-B` | US Treasury bills |
| `nyfed_netpos_ust-coupons_*.xlsx` | `PDPOSGSC-*` | US Treasury coupons (excluding TIPS), by maturity |

Filenames end with the first and last month covered (`YYYYMM_YYYYMM`), matching the NY Fed's series-break periods. The pipeline sums maturity buckets into one series per asset class.

## Interim files

`data/interim/` is created by the pipeline and git-ignored: it contains intermediate panels derived from Bloomberg data.
