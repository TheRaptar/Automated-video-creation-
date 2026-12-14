# Phase 2 summary: nifty500, point-in-time membership (partial price coverage)

History used: 7.4 years. Strategy variants counted for multiple-testing adjustment: 72.

## Data status

| Dataset | Status | Source | Coverage | Notes |
|---|---|---|---|---|
| universe: current nifty500 list | **VERIFIED** | https://niftyindices.com/IndexConstituent/ind_nifty500list.csv | - | official list as of today (not point-in-time) |
| corporate actions the price source did not adjust | **ESTIMATED** | data/known_corporate_actions.csv (found by the data audit) | - | price made continuous across: TMPV 2025-10-14 demerger. Approximation: assumes the demerged value is retained |
| daily prices nifty500 (Yahoo, adjusted) | **INCOMPLETE** | Yahoo Finance via yfinance | - | 784 symbols used; 20 excluded (confirmed unadjusted splits only); 65 flagged for manual review but kept ['3IINFOLTD', '63MOONS', 'ABBOTINDIA', 'ABREL', 'AHLUCONT', 'ALKYLAMINE', 'ALLCARGO', 'AVANTIFEED']; 97% of today's list available; 89% clean; not reconciled with NSE |
| price history of delisted / merged stocks | **UNAVAILABLE** | none free | - | stocks that no longer trade are mostly absent from Yahoo; the coverage figures below show how much is missing |
| macro series (India VIX, USDINR, Brent, US10Y) | **UNCONFIRMED** | Yahoo Finance | - |  |
| NIFTY 500 total return index | **ESTIMATED** | ^CRSLDX price index + constant 1.3% dividend yield | 2009-11-09 to 2026-12-11 (4,207 rows) | official TRI not downloadable; dividends are an assumption. ^CRSLDX price index used as the proxy. |
| NIFTY 50 total return index | **ASSUMED** | price index + constant 1.3% dividend yield | - | no TRI or dividend-yield data could be downloaded; NIFTYBEES.NS rejected: coverage 99.9%, correlation 0.943, dividend uplift 0.74%/yr; 5 bad price days dropped (more than 5% off the usual ETF/index ratio) |
| cash returns (overnight rate) | **UNCONFIRMED** | LIQUIDBEES.NS adjusted price (liquid-ETF proxy via Yahoo) | 2009-11-09 to 2026-12-11 (4,217 rows) | official overnight-rate index could not be downloaded; the ETF tracks it less a small fee |
| point-in-time membership nifty500 | **UNCONFIRMED** | NSE inclusion/exclusion log replayed forward (run_build_membership.py) | - | accuracy checks against today's list and an official snapshot are in reports/membership_*/summary.md |

Status legend: **VERIFIED** = downloaded from the primary source AND passed the automated checks; **UNCONFIRMED** = from a secondary source (e.g. Yahoo) that passed the automated checks but was not reconciled with the exchange; **ESTIMATED** = derived or approximated from other data (size of the error unknown); **ASSUMED** = a constant or rule of thumb, not data; **INCOMPLETE** = partial coverage: usable only for the stated range; **UNAVAILABLE** = could not be obtained.

## Universe and survivorship

Measured from 2013-04-15 to 2020-09-14; earlier prices only warm up the indicators.

Point-in-time membership replayed from NSE's official inclusion/exclusion log, with company names mapped to symbols.

Since 2009, on average 86% of each period's members have prices (lowest 78%). The missing ones are delisted, merged, renamed or absent from Yahoo: survivorship bias is REDUCED but NOT removed.

Share of the earliest 2009-era members still in the index today: 47% (so a 'current members' universe would have missed the rest).

### Secondary benchmark: Nifty 50 (reported only, not used by the gates)

Nifty 50: 11.6% a year, later period 4.2%, worst fall -38.3%.

| Strategy | CAGR minus Nifty 50 | Later period minus Nifty 50 |
|---|---|---|
| momentum | -5.4 points | -4.9 points |
| donchian | -1.3 points | -6.4 points |
| rsi2 | -1.2 points | -6.3 points |
| multifactor_trend | +1.2 points | +3.6 points |
| multifactor_macro | +1.8 points | +9.1 points |

## Results versus the total-return benchmark (after costs and slippage; BEFORE tax)

| Strategy | CAGR | Benchmark CAGR | Out-of-sample CAGR | Benchmark out-of-sample | Max drawdown | Benchmark max drawdown | Trades | Costs/yr | Cash interest share of profit | Gates passed |
|---|---|---|---|---|---|---|---|---|---|---|
| momentum | 6.2% | 12.4% | -0.7% | 2.5% | -26.6% | -38.2% | 521 | 2.2% | 52.6% | 0 of 8 |
| donchian | 10.3% | 12.4% | -2.3% | 2.5% | -41.2% | -38.2% | 796 | 4.4% | 16.9% | 1 of 8 |
| rsi2 | 10.4% | 12.4% | -2.1% | 2.5% | -41.1% | -38.2% | 3226 | 17.7% | 16.4% | 1 of 8 |
| multifactor_trend | 12.8% | 12.4% | 7.7% | 2.5% | -19.6% | -38.2% | 493 | 1.9% | 18.5% | 1 of 8 |
| multifactor_macro | 13.4% | 12.4% | 13.2% | 2.5% | -11.1% | -38.2% | 472 | 1.7% | 19.1% | 1 of 8 |

## Gate matrix (the eight gates of RESEARCH_CHARTER.md, unchanged)

| Strategy | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| momentum | FAIL | FAIL | FAIL | n/e | n/e | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| donchian | FAIL | FAIL | PASS | n/e | n/e | FAIL | FAIL | FAIL | NOT PASSED (1 of 8 gates passed): no reliable edge can be claimed |
| rsi2 | FAIL | FAIL | PASS | n/e | n/e | FAIL | FAIL | FAIL | NOT PASSED (1 of 8 gates passed): no reliable edge can be claimed |
| multifactor_trend | FAIL | FAIL | FAIL | n/e | FAIL | n/e | PASS | FAIL | NOT PASSED (1 of 8 gates passed): no reliable edge can be claimed |
| multifactor_macro | FAIL | FAIL | FAIL | n/e | FAIL | n/e | PASS | FAIL | NOT PASSED (1 of 8 gates passed): no reliable edge can be claimed |

n/e = not evaluated (counts as not passed). Gate 2 fails by construction for these four strategies: they were tested before the charter existed.

## What this does and does not show

- An edge may only be claimed if all eight gates pass. **No strategy passed all eight gates, so no edge is claimed.**
- Tax scenarios (gate 4), sector limits (gate 6) and paper trading (gate 8) are not yet available.
- Prices are from a secondary source and were not reconciled with the exchange (see Data status).
- Results are not a prediction. Not investment advice.