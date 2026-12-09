# Phase 2: data foundations (free data only)

Mode: RESEARCH and PAPER only. No broker code exists in this project; `tests/test_no_live_trading.py` fails if any is added.
The eight acceptance gates in `RESEARCH_CHARTER.md` are unchanged. No strategy may be called an edge unless all eight pass.

## Run order (GitHub -> Actions; put every file from trading-bot/.github/workflows/ into the repo ROOT .github/workflows/)
1. **Phase 2: data discovery**: tries every free source and reports what really comes back. Send me `summary.md`.
2. **Phase 2: historical data audit** (nifty50 first, then nifty200 / nifty500): flags unadjusted splits, gaps, impossible prices, stale quotes, series that end early.
3. **Phase 2: build point-in-time index membership** (nifty500 / nifty200 / nifty50): official monthly archives, Apr 2013 - Mar 2022.
4. **Phase 2: re-run all strategies**: runs the three jobs above internally, then Momentum, Breakout, RSI(2) and Multi-factor on corrected foundations; writes `PHASE2_SUMMARY.md` per universe.

## What is built (all unit-tested with fake servers and injected defects)
| Item | Module | Status of the real data |
|---|---|---|
| Data audit | `audit.py`, `run_data_audit.py` | runs on Yahoo data; **not yet run on real data** |
| Nifty TRI benchmark | `nse.py`, `benchmark.py` | official source exists; **API access from cloud servers unverified** |
| Cash returns (overnight-rate index; fallback repo-rate estimate; last-resort constant) | `rates.py` | official index exists since 2011; **download unverified** |
| Point-in-time membership + coverage + survivor share | `universe.py`, `run_build_membership.py` | official archives documented for Apr 2013 - Mar 2022; **file formats unverified** |
| Data provenance labels | `provenance.py` | every report prints VERIFIED / UNCONFIRMED / ESTIMATED / ASSUMED / INCOMPLETE / UNAVAILABLE |
| Acceptance gates as code | `acceptance.py` | all 8 gates; 2, 4, 6(sector part) and 8 cannot pass yet |
| Strategy re-runs | `phase2.py`, `run_phase2.py` | cash-return series, TRI benchmark, 2% liquidity cap, point-in-time masks |

## Known limits that no free source fixes
* Delisted/merged stocks: not in any current list and mostly absent from Yahoo -> survivorship bias is reduced, never removed.
* Index membership after Mar 2022 for Nifty 200/500: no free official snapshots found; the test period ends where membership becomes unknown.
* Prices are not reconciled with the exchange (label UNCONFIRMED). Fundamentals, sector data and taxes are not yet available.

---
# Update after the first real run (discovery, audit, strategy re-runs)

## What the real run showed
* **Official TRI, overnight-rate index and dividend-yield endpoints returned nothing** from GitHub (reason unknown: the discovery report now records HTTP status and response text). Constant assumptions had silently been used for benchmark and cash.
* **Bug (mine): the cash fallback ignored 2009** (repo table started in 2010) and dropped to a constant 6%. Fixed; the table now starts in 2008, with at most one year of back-fill.
* **Bug (mine): the sweep flag.** In GitHub expressions an empty string is false, so `--no-sweep` was always passed. Gate 7 could not be evaluated. Fixed.
* **Bug (mine): the audit mislabelled genuine crashes as unadjusted splits** (COVID day 23 Mar 2020 for AXISBANK and BAJAJFINSV, the Feb 2023 Adani collapse) and excluded those stocks, which biases results UP. Now a split needs an exact split fraction AND volume that stays elevated for 60 days, market-wide crash days are exempt, and everything else is REVIEW (kept).
* **Real data problem found by the audit:** TMPV (Tata Motors demerger, 14 Oct 2025) shows a fake -40% day. It is listed in `data/known_corporate_actions.csv` and the price is made continuous across it (approximation, labelled ESTIMATED). TRENT 2026-01-01 (-33%) still needs a manual check.
* **Discovery found a better membership source than expected:** the inclusion/exclusion log has sheets for Nifty 50/200/500 (events since 1998/2011), and Apr 2013 CSV snapshots exist (file names carry a month suffix, which my parser missed). Later monthly archives look PDF-only.
* **Yahoo keeps history for 8 of 18 probed delisted/renamed names** (YESBANK, ZEEL, VEDL, IOC, GAIL, BHEL, UPL, RCOM) but not HDFC, DHFL, LAKSHVILAS, JPASSOCIAT, RELCAPITAL, TATAMOTORS, MINDTREE, LTI, IBULHSGFIN, AMTEKAUTO.

## Strategy numbers from that run are provisional
They used assumed TRI (+1.3%) and cash (6%), today's constituents (survivorship-biased), and a partly wrong audit exclusion list. Nifty 200/500 results mostly reflect survivorship bias. No strategy passed more than 1 of 8 gates; multi-factor stock selection failed the chance gate.

## New run order
1. **Phase 2: data discovery** (again): now reports why the NSE endpoints fail and which Yahoo ETF / index proxies exist.
2. **Phase 2: build point-in-time index membership** for nifty50, nifty200, nifty500. Read `summary.md`: the two accuracy checks and the unresolved-name list decide whether the result is usable.
3. If names are unresolved or renamed, add confirmed pairs to `data/name_aliases.csv` (old_name,canonical_name) or `data/manual_symbols.csv` (name,symbol) and re-run step 2.
4. **Phase 2: re-run all strategies** (builds membership itself, best effort).
