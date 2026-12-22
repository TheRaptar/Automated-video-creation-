# Quantitative research data feasibility — data only

No strategy, signal, return optimisation, backtest, registration, or real order. Free sources only.

## R1 follow-up: exact prior split candidates

Prior snapshot verified: bcf7491f1fd8889b271eeb2629a992d1425f2395e17be815970739431d824154. 6 candidates retained without reselection; 2408 earlier official action rows. A price gap near a provider split is NOT independent proof of the corporate action.

| symbol     | yahoo_event_date   |   yahoo_factor | before     | after      |   nse_raw_ratio | status                                 |
|:-----------|:-------------------|---------------:|:-----------|:-----------|----------------:|:---------------------------------------|
| RELIANCE   | 1997-10-27         |       0.5      | 1997-10-24 | 1997-10-27 |        0.955676 | gap not consistent / not adjacent      |
| TISCO      | 2004-08-11         |       0.666667 | 2004-08-10 | 2004-08-11 |        0.636319 | consistent price gap; event unverified |
| THERMAX    | 2003-09-08         |       0.333333 | 2003-09-05 | 2003-09-08 |        0.977189 | gap not consistent / not adjacent      |
| FEDERALBNK | 2004-11-29         |       0.333333 | 2004-11-25 | 2004-11-29 |        0.34909  | consistent price gap; event unverified |
| EIHOTEL    | 1996-11-04         |       0.666667 | 1996-11-01 | 1996-11-04 |        0.9871   | gap not consistent / not adjacent      |
| ZODIACLOTH | 2005-10-24         |       0.5      | 2005-10-21 | 2005-10-24 |        0.497198 | consistent price gap; event unverified |

Next: reconcile actual issuer/NSE/BSE filing and ISIN for each event; use official listing/delisting status and BSE issuer annual reports for the nine missing independent histories. No zero-loss delisting assumption. Preserve 30% loss base and 100% sensitivity.
**Pre-2006 data still NOT CLEARED for strategy testing.**

## Q1: instrument data feasibility, not a strategy trial

Fixed cutoff (exclusive): 2026-12-19. Yahoo raw-provider OHLCV/adjusted close/events only, hashes retained; no return or strategy selection. Reference dates use Yahoo Nifty 50 and SPY and are not official exchange calendars. reference_missing counts gaps inside observed coverage; missing_from_intended_reference also counts missing edges from the fixed common-inception dates.

| ticker        | status     |   rows | first      | last       |   invalid_rows |   duplicates |   reference_missing |   distributions |   splits |   adjusted_diff |   missing_from_intended_reference |   outside_requested_range |
|:--------------|:-----------|-------:|:-----------|:-----------|---------------:|-------------:|--------------------:|----------------:|---------:|----------------:|----------------------------------:|--------------------------:|
| NIFTYBEES.NS  | downloaded |   4426 | 2009-01-02 | 2026-12-17 |              1 |            0 |                   1 |               0 |        1 |               0 |                               319 |                         0 |
| GOLDBEES.NS   | downloaded |   4425 | 2009-01-02 | 2026-12-17 |            247 |            0 |                   1 |               0 |        1 |               0 |                               319 |                         0 |
| LIQUIDBEES.NS | downloaded |   4426 | 2009-01-02 | 2026-12-17 |            247 |            0 |                   1 |             153 |        0 |            4127 |                               319 |                         0 |
| SPY           | downloaded |   8531 | 1993-01-29 | 2026-12-18 |              0 |            0 |                   0 |             137 |        0 |            8530 |                                 0 |                         0 |
| GLD           | downloaded |   5556 | 2004-11-18 | 2026-12-18 |              0 |            0 |                   0 |               0 |        0 |               0 |                                 0 |                         0 |
| BIL           | downloaded |   4922 | 2007-05-30 | 2026-12-18 |              0 |            0 |                   0 |             130 |        1 |            4908 |                                 2 |                         0 |

| market   |   common_rows | first      | last       |   reference_gaps | note                                                                  |
|:---------|--------------:|:-----------|:-----------|-----------------:|:----------------------------------------------------------------------|
| India    |          4425 | 2009-01-02 | 2026-12-17 |                1 | Coverage only; not proof of total-return distributions or tradability |
| USA      |          4922 | 2007-05-30 | 2026-12-18 |                0 | Coverage only; not proof of total-return distributions or tradability |

### Defect diagnosis (overlapping flags; no repairs)

| ticker        | reason            |   count | first      | last       |
|:--------------|:------------------|--------:|:-----------|:-----------|
| NIFTYBEES.NS  | price_nonpositive |       1 | 2009-07-07 | 2009-07-07 |
| NIFTYBEES.NS  | low_above_ohlc    |       1 | 2009-07-07 | 2009-07-07 |
| NIFTYBEES.NS  | invalid           |       1 | 2009-07-07 | 2009-07-07 |
| GOLDBEES.NS   | price_nonpositive |     247 | 2009-01-02 | 2010-01-18 |
| GOLDBEES.NS   | low_above_ohlc    |     247 | 2009-01-02 | 2010-01-18 |
| GOLDBEES.NS   | invalid           |     247 | 2009-01-02 | 2010-01-18 |
| LIQUIDBEES.NS | price_nonpositive |     247 | 2009-01-02 | 2010-01-18 |
| LIQUIDBEES.NS | low_above_ohlc    |     247 | 2009-01-02 | 2010-01-18 |
| LIQUIDBEES.NS | invalid           |     247 | 2009-01-02 | 2010-01-18 |

Provider-reference gaps by location (not proof of exchange holidays):

| ticker        | kind         |   count |
|:--------------|:-------------|--------:|
| BIL           | before_first |       2 |
| GOLDBEES.NS   | after_last   |       1 |
| GOLDBEES.NS   | before_first |     317 |
| GOLDBEES.NS   | internal     |       1 |
| LIQUIDBEES.NS | after_last   |       1 |
| LIQUIDBEES.NS | before_first |     317 |
| LIQUIDBEES.NS | internal     |       1 |
| NIFTYBEES.NS  | after_last   |       1 |
| NIFTYBEES.NS  | before_first |     317 |
| NIFTYBEES.NS  | internal     |       1 |

The exact omitted dates are in q1_reference_gaps.csv. Tiny OHLC-only violations are informational and still invalid. Raw NSE samples include the 2019-12-19 unit subdivisions and up to 12 deterministic defect/gap dates. No data is automatically repaired.

- Official NSE raw close/volume/value sample: 111 instrument/date attempts; 111 unambiguous raw close rows; 90 provider comparisons.
- AMFI current scheme identity rows: 3 (metadata only).
- LIQUIDBEES provider distribution rows: 153; issuer states daily IDCW is compulsorily reinvested. A close or ordinary NAV is not proof of total return. Source: https://etf.nipponindiaim.com/Funds/details/11 .
- India draft assets: NIFTYBEES, GOLDBEES, LIQUIDBEES; USA proposed replication: SPY, GLD, BIL (USD, no currency translation). Inception dates selected from issuer documents, not returns. Earliest common tradable date and 60 complete returns must be established BEFORE registration; no changing assets after strategy results.
- Sources: https://mf.nipponindiaim.com/FundsAndPerformance/Pages/NipponIndia-ETF-Nifty-50-BeES.aspx ; https://mf.nipponindiaim.com/FundsAndPerformance/Pages/NipponIndia-ETF-Gold-BeES.aspx ; https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy ; https://www.spdrgoldshares.com/usa/ ; https://www.ssga.com/us/en/individual/etfs/state-street-spdr-bloomberg-1-3-month-t-bill-etf-bil .
- Cost research: equity ETF delivery STT differs from equity shares; gold and liquid ETFs have no STT per broker's public tariff https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/stt-etfs . Treat all charges, product-specific capital gain/distribution taxes and annual tax cash flows separately; provisional equity tax sensitivities are not a verified product tax model.- FULL LIQUIDBEES reinvestment ledger, dated instrument-specific fees/tax sensitivities, raw whole-unit execution/ADV, independently verified benchmark and historical membership still required. AMFI historical NAV batches are available from https://www.amfiindia.com/net-asset-value/nav-download (maximum 90 days at a time); NAV and exchange price are not interchangeable.
**Q1 NOT REGISTERED, NOT TESTED, NOT CLEARED.**

Audit evidence SHA-256: `8224da1c990ecb5f4137d21778f7b44b51506c4e99bcdc93c5b8838c8d15958a`
