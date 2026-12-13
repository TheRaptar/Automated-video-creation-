# Phase 2 summary: nifty50, point-in-time membership (partial price coverage)

History used: 7.3 years. Strategy variants counted for multiple-testing adjustment: 72.

## Data status

| Dataset | Status | Source | Coverage | Notes |
|---|---|---|---|---|
| universe: current nifty50 list | **VERIFIED** | https://niftyindices.com/IndexConstituent/ind_nifty50list.csv | - | official list as of today (not point-in-time) |
| corporate actions the price source did not adjust | **ESTIMATED** | data/known_corporate_actions.csv (found by the data audit) | - | price made continuous across: TMPV 2025-10-14 demerger. Approximation: assumes the demerged value is retained |
| daily prices nifty50 (Yahoo, adjusted) | **INCOMPLETE** | Yahoo Finance via yfinance | - | 73 symbols used; 7 excluded (confirmed unadjusted splits only); 4 flagged for manual review but kept ['NESTLEIND', 'PNB', 'VEDL', 'YESBANK']; 96% of today's list available; 86% clean; not reconciled with NSE |
| price history of delisted / merged stocks | **UNAVAILABLE** | none free | - | stocks that no longer trade are mostly absent from Yahoo; the coverage figures below show how much is missing |
| macro series (India VIX, USDINR, Brent, US10Y) | **UNCONFIRMED** | Yahoo Finance | - |  |
| NIFTY 50 total return index | **ASSUMED** | price index + constant 1.3% dividend yield | - | no TRI or dividend-yield data could be downloaded; NIFTYBEES.NS rejected: coverage 99.8%, correlation 0.942, dividend uplift 0.74%/yr; 5 bad price days dropped (more than 5% off the usual ETF/index ratio) |
| cash returns (overnight rate) | **UNCONFIRMED** | LIQUIDBEES.NS adjusted price (liquid-ETF proxy via Yahoo) | 2009-11-09 to 2026-12-11 (4,217 rows) | official overnight-rate index could not be downloaded; the ETF tracks it less a small fee |
| point-in-time membership nifty50 | **UNCONFIRMED** | NSE inclusion/exclusion log replayed forward (run_build_membership.py) | - | accuracy checks against today's list and an official snapshot are in reports/membership_*/summary.md |

Status legend: **VERIFIED** = downloaded from the primary source AND passed the automated checks; **UNCONFIRMED** = from a secondary source (e.g. Yahoo) that passed the automated checks but was not reconciled with the exchange; **ESTIMATED** = derived or approximated from other data (size of the error unknown); **ASSUMED** = a constant or rule of thumb, not data; **INCOMPLETE** = partial coverage: usable only for the stated range; **UNAVAILABLE** = could not be obtained.

## Universe and survivorship

Measured from 2013-04-15 to 2020-07-31; earlier prices only warm up the indicators.

Point-in-time membership replayed from NSE's official inclusion/exclusion log, with company names mapped to symbols.

Since 2009, on average 87% of each period's members have prices (lowest 82%). The missing ones are delisted, merged, renamed or absent from Yahoo: survivorship bias is REDUCED but NOT removed.

Share of the earliest 2009-era members still in the index today: 56% (so a 'current members' universe would have missed the rest).

## Results versus the total-return benchmark (after costs and slippage; BEFORE tax)

| Strategy | CAGR | Benchmark CAGR | Out-of-sample CAGR | Benchmark out-of-sample | Max drawdown | Benchmark max drawdown | Trades | Costs/yr | Cash interest share of profit | Gates passed |
|---|---|---|---|---|---|---|---|---|---|---|
| momentum | 0.7% | 11.3% | 2.1% | 3.6% | -27.7% | -38.3% | 642 | 2.1% | 417.6% | 0 of 8 |
| donchian | -1.6% | 11.3% | -2.4% | 3.6% | -33.2% | -38.3% | 718 | 2.3% | n/a (no profit) | 0 of 8 |
| rsi2 | 0.0% | 11.3% | -4.8% | 3.6% | -16.2% | -38.3% | 1485 | 5.2% | 82127.7% | 0 of 8 |
| multifactor_trend | 5.2% | 11.3% | -2.2% | 3.6% | -19.5% | -38.3% | 396 | 1.1% | 28.0% | 0 of 8 |
| multifactor_macro | 6.3% | 11.3% | 2.0% | 3.6% | -19.9% | -38.3% | 392 | 1.1% | 30.5% | 0 of 8 |

## Gate matrix (the eight gates of RESEARCH_CHARTER.md, unchanged)

| Strategy | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| momentum | FAIL | FAIL | FAIL | n/e | n/e | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| donchian | FAIL | FAIL | FAIL | n/e | n/e | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| rsi2 | FAIL | FAIL | FAIL | n/e | n/e | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| multifactor_trend | FAIL | FAIL | FAIL | n/e | FAIL | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| multifactor_macro | FAIL | FAIL | FAIL | n/e | FAIL | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |

n/e = not evaluated (counts as not passed). Gate 2 fails by construction for these four strategies: they were tested before the charter existed.

## What this does and does not show

- An edge may only be claimed if all eight gates pass. **No strategy passed all eight gates, so no edge is claimed.**
- Tax scenarios (gate 4), sector limits (gate 6) and paper trading (gate 8) are not yet available.
- Prices are from a secondary source and were not reconciled with the exchange (see Data status).
- Results are not a prediction. Not investment advice.