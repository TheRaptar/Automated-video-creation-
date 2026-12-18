# Phase 2 summary: nifty500, NSE prices 2006-2014 (new-data test)

History used: 6.5 years. Strategy variants counted for multiple-testing adjustment: 66.

## Data status

| Dataset | Status | Source | Coverage | Notes |
|---|---|---|---|---|
| daily prices (NSE bhavcopy, split/bonus adjusted from NSE records) | **UNCONFIRMED** | archives.nseindia.com | - | 2006-2014; 93% of Yahoo-listed splits recovered and 85% of events confirmed in a survivor sample; dividends, rights, mergers and demergers NOT adjusted |
| NIFTY 500 total return index | **ESTIMATED** | ^CRSLDX price index + constant 1.3% dividend yield | 2006-01-02 to 2026-12-18 (5,156 rows) | official TRI not downloadable; dividends are an assumption. ^CRSLDX price index used as the proxy. |
| NIFTY 50 total return index | **ASSUMED** | price index + constant 1.3% dividend yield | - | no TRI or dividend-yield data could be downloaded; NIFTYBEES.NS rejected: coverage 81.8%, correlation 0.937, dividend uplift nan%/yr; 2 bad price days dropped (more than 5% off the usual ETF/index ratio) |
| cash returns (overnight rate) | **ASSUMED** | constant 6.0% | - | no rate data available |
| point-in-time membership (rebuilt backwards from the April 2013 list) | **UNCONFIRMED** | NSE inclusion/exclusion log | - | no second official list to check the older periods against |

Status legend: **VERIFIED** = downloaded from the primary source AND passed the automated checks; **UNCONFIRMED** = from a secondary source (e.g. Yahoo) that passed the automated checks but was not reconciled with the exchange; **ESTIMATED** = derived or approximated from other data (size of the error unknown); **ASSUMED** = a constant or rule of thumb, not data; **INCOMPLETE** = partial coverage: usable only for the stated range; **UNAVAILABLE** = could not be obtained.

## Universe and survivorship

Measured from 2008-07-14 to 2014-12-31; earlier prices only warm up the indicators.

**NEW-DATA TEST on 2006-2014 NSE prices. Strategies and settings are exactly those of Phase 2 (nothing re-tuned). They were designed after seeing later data and were never registered, so gate 2 cannot pass; the figures show how they behave on data they were not built on.**

Price coverage: on average 96% of each period's members have prices (lowest 80%).

The macro-filter variant is not run (no India VIX history here), so there are fewer variants. The delisting loss (30%) is an assumption.

The regime filter and trading calendar use Yahoo ^NSEI, which starts 2007-09-17, so earlier months cannot be measured. The benchmark source is listed under Data status.

### Secondary benchmark: Nifty 50 (reported only, not used by the gates)

Nifty 50: 13.2% a year, later period 18.8%, worst fall -45.2%.

| Strategy | CAGR minus Nifty 50 | Later period minus Nifty 50 |
|---|---|---|
| momentum | +0.1 points | -3.4 points |
| donchian | +6.5 points | +16.8 points |
| rsi2 | +7.4 points | +8.4 points |
| multifactor_trend | +2.4 points | -2.7 points |
| lowvol | -4.1 points | -6.5 points |

## Results versus the total-return benchmark (after costs and slippage; BEFORE tax)

| Strategy | CAGR | Benchmark CAGR | Out-of-sample CAGR | Benchmark out-of-sample | Max drawdown | Benchmark max drawdown | Trades | Costs/yr | Cash interest share of profit | Gates passed |
|---|---|---|---|---|---|---|---|---|---|---|
| momentum | 13.3% | 13.6% | 15.4% | 20.3% | -13.2% | -46.6% | 292 | 1.7% | 31.3% | 0 of 8 |
| donchian | 19.7% | 13.6% | 35.6% | 20.3% | -31.3% | -46.6% | 506 | 3.0% | 8.4% | 3 of 8 |
| rsi2 | 20.5% | 13.6% | 27.3% | 20.3% | -15.5% | -46.6% | 2490 | 18.7% | 11.1% | 4 of 8 |
| multifactor_trend | 15.6% | 13.6% | 16.2% | 20.3% | -8.3% | -46.6% | 293 | 1.3% | 23.6% | 2 of 8 |
| lowvol | 9.0% | 13.6% | 12.3% | 20.3% | -18.7% | -46.6% | 94 | 0.3% | 28.4% | 1 of 8 |

## Gate matrix (the eight gates of RESEARCH_CHARTER.md, unchanged)

| Strategy | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| momentum | FAIL | FAIL | FAIL | FAIL | n/e | n/e | FAIL | FAIL | NOT PASSED (0 of 8 gates passed): no reliable edge can be claimed |
| donchian | FAIL | FAIL | PASS | PASS | n/e | FAIL | PASS | FAIL | NOT PASSED (3 of 8 gates passed): no reliable edge can be claimed |
| rsi2 | PASS | FAIL | PASS | PASS | n/e | FAIL | PASS | FAIL | NOT PASSED (4 of 8 gates passed): no reliable edge can be claimed |
| multifactor_trend | FAIL | FAIL | PASS | PASS | FAIL | n/e | FAIL | FAIL | NOT PASSED (2 of 8 gates passed): no reliable edge can be claimed |
| lowvol | FAIL | PASS | FAIL | FAIL | FAIL | n/e | FAIL | FAIL | NOT PASSED (1 of 8 gates passed): no reliable edge can be claimed |

### Evidence for gates 4 (tax) and 6 (stock and sector caps)

- **momentum**, gate 4: after-tax CAGR 11.2% vs benchmark buy-and-hold after tax 12.5% (actual holding periods; need strategy ahead); if every gain were taxed as short-term: 11.2%. Gate 6: max drawdown -13.2% vs TRI -46.6%; order size cap 2% of daily traded value (limit 2%); largest stock 10.2% (cap 10%); sector known for only 50% of money invested (need 90%), so the sector cap cannot be checked; sector and stock caps could not be checked
- **donchian**, gate 4: after-tax CAGR 16.2% vs benchmark buy-and-hold after tax 12.5% (actual holding periods; need strategy ahead); if every gain were taxed as short-term: 16.2%. Gate 6: max drawdown -31.3% vs TRI -46.6%; order size cap 2% of daily traded value (limit 2%); largest stock 10.6% (cap 10%); sector known for only 60% of money invested (need 90%), so the sector cap cannot be checked
- **rsi2**, gate 4: after-tax CAGR 16.8% vs benchmark buy-and-hold after tax 12.5% (actual holding periods; need strategy ahead); if every gain were taxed as short-term: 16.8%. Gate 6: max drawdown -15.5% vs TRI -46.6%; order size cap 2% of daily traded value (limit 2%); largest stock 10.7% (cap 10%); sector known for only 68% of money invested (need 90%), so the sector cap cannot be checked
- **multifactor_trend**, gate 4: after-tax CAGR 13.4% vs benchmark buy-and-hold after tax 12.5% (actual holding periods; need strategy ahead); if every gain were taxed as short-term: 13.4%. Gate 6: max drawdown -8.3% vs TRI -46.6%; order size cap 2% of daily traded value (limit 2%); largest stock 6.8% (cap 10%); sector known for only 75% of money invested (need 90%), so the sector cap cannot be checked; sector and stock caps could not be checked
- **lowvol**, gate 4: after-tax CAGR 8.1% vs benchmark buy-and-hold after tax 12.5% (actual holding periods; need strategy ahead); if every gain were taxed as short-term: 7.5%. Gate 6: max drawdown -18.7% vs TRI -46.6%; order size cap 2% of daily traded value (limit 2%); largest stock 5.0% (cap 10%); sector known for only 72% of money invested (need 90%), so the sector cap cannot be checked; sector and stock caps could not be checked

n/e = not evaluated (counts as not passed). Gate 2 fails by construction for these four strategies: they were tested before the charter existed.

## What this does and does not show

- An edge may only be claimed if all eight gates pass. **No strategy passed all eight gates, so no edge is claimed.**
- Tax (gate 4) assumes capital gains rates, not business income; sector limits (gate 6) use today's sector classification; paper trading (gate 8) is not yet available.
- Prices are from a secondary source and were not reconciled with the exchange (see Data status).
- Results are not a prediction. Not investment advice.