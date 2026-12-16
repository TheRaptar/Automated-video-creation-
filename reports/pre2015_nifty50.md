# Phase 2 summary: nifty50, NSE prices 2006-2014 (new-data test)

History used: 6.5 years. Strategy variants counted for multiple-testing adjustment: 54.

## Data status

| Dataset | Status | Source | Coverage | Notes |
|---|---|---|---|---|
| daily prices (NSE bhavcopy, split/bonus adjusted from NSE records) | **UNCONFIRMED** | archives.nseindia.com | - | 2006-2014; 93% of Yahoo-listed splits recovered and 85% of events confirmed in a survivor sample; dividends, rights, mergers and demergers NOT adjusted |
| NIFTY 50 total return index | **ASSUMED** | price index + constant 1.3% dividend yield | - | no TRI or dividend-yield data could be downloaded; NIFTYBEES.NS rejected: coverage 81.8%, correlation 0.937, dividend uplift nan%/yr; 2 bad price days dropped (more than 5% off the usual ETF/index ratio) |
| cash returns (overnight rate) | **ASSUMED** | constant 6.0% | - | no rate data available |
| point-in-time membership (rebuilt backwards from the April 2013 list) | **UNCONFIRMED** | NSE inclusion/exclusion log | - | no second official list to check the older periods against |

Status legend: **VERIFIED** = downloaded from the primary source AND passed the automated checks; **UNCONFIRMED** = from a secondary source (e.g. Yahoo) that passed the automated checks but was not reconciled with the exchange; **ESTIMATED** = derived or approximated from other data (size of the error unknown); **ASSUMED** = a constant or rule of thumb, not data; **INCOMPLETE** = partial coverage: usable only for the stated range; **UNAVAILABLE** = could not be obtained.

## Universe and survivorship

Measured from 2008-07-14 to 2014-12-31; earlier prices only warm up the indicators.

**NEW-DATA TEST on 2006-2014 NSE prices. Strategies and settings are exactly those of Phase 2 (nothing re-tuned). They were designed after seeing later data and were never registered, so gate 2 cannot pass; the figures show how they behave on data they were not built on.**

Price coverage: on average 100% of each period's members have prices (lowest 98%).

The macro-filter variant is not run (no India VIX history here), so there are fewer variants. The delisting loss (30%) is an assumption.

The index benchmark starts in 2007-09-17 (Yahoo ^NSEI), so earlier months cannot be measured.

## Results versus the total-return benchmark (after costs and slippage; BEFORE tax)

| Strategy | CAGR | Benchmark CAGR | Out-of-sample CAGR | Benchmark out-of-sample | Max drawdown | Benchmark max drawdown | Trades | Costs/yr | Cash interest share of profit | Gates passed |
|---|---|---|---|---|---|---|---|---|---|---|
| momentum | 3.6% | 13.2% | 1.5% | 18.8% | -25.5% | -45.2% | 394 | 1.7% | 110.1% | 0 of 8 |
| donchian | 1.3% | 13.2% | 2.9% | 18.8% | -37.4% | -45.2% | 466 | 1.8% | 177.9% | 0 of 8 |
| rsi2 | 9.6% | 13.2% | 4.7% | 18.8% | -14.6% | -45.2% | 1408 | 8.0% | 44.6% | 0 of 8 |
| multifactor_trend | 13.9% | 13.2% | 13.8% | 18.8% | -12.2% | -45.2% | 265 | 1.1% | 14.2% | 1 of 8 |

## Gate matrix (the eight gates of RESEARCH_CHARTER.md, unchanged)

| Strategy | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| momentum | FAIL | FAIL | FAIL | n/e | n/e | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| donchian | FAIL | FAIL | FAIL | n/e | n/e | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| rsi2 | FAIL | FAIL | FAIL | n/e | n/e | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| multifactor_trend | FAIL | FAIL | PASS | n/e | FAIL | n/e | FAIL | FAIL | NOT PASSED (1 of 8 gates passed): no reliable edge can be claimed |

n/e = not evaluated (counts as not passed). Gate 2 fails by construction for these four strategies: they were tested before the charter existed.

## What this does and does not show

- An edge may only be claimed if all eight gates pass. **No strategy passed all eight gates, so no edge is claimed.**
- Tax scenarios (gate 4), sector limits (gate 6) and paper trading (gate 8) are not yet available.
- Prices are from a secondary source and were not reconciled with the exchange (see Data status).
- Results are not a prediction. Not investment advice.