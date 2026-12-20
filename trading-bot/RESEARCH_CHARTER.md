# Research charter (confirmed 2026-12-17, decided by Claude under the owner's delegation; gate text unchanged)

Rules: every strategy needs a written economic hypothesis and fixed parameter ranges before testing. Parameters may not be tuned to
improve results. Every test is logged in a registry (count of all variants tried) so multiple-testing corrections are honest.
Data already used (2015-2026) is considered contaminated; new evidence must come from older history (pre-2015) and forward paper trading.

## Acceptance gates (all must pass; otherwise the verdict is "no reliable edge found")
1. Out-of-sample: positive after-cost excess return over Nifty 50 TRI, and positive in at least 70% of rolling 3-year windows.
2. Economic rationale: written down before testing; cites a known risk premium or behavioural/structural reason.
3. Regimes: positive excess in at least 2 of 3 regime buckets (bull / sideways / bear-or-crisis); no bucket may lose more than the benchmark.
4. Net of realistic costs, slippage AND tax scenarios (short-term vs long-term gains): beats Nifty 50 TRI buy-and-hold.
5. Chance: beats >= 1,000 random-selection / random-schedule runs at p <= 0.01 after adjusting for the number of variants tried
   (deflated Sharpe or equivalent), and pooled factor IC t-statistic > 3.
6. Risk: maximum drawdown not worse than the benchmark's; positions <= 2% of average daily traded value; sector/stock caps respected.
7. Stability: at least 80% of neighbouring parameter settings keep positive excess return.
8. Paper trading: >= 6 months (>= 6 rebalances) within the expected tracking band before any real money; live orders only with explicit human approval.

## Candidate hypotheses for Phase 3 (each must be justified before testing)
* H1 cross-sectional momentum (12-1) on a broad point-in-time universe (Nifty 200/500): documented premium; our 46-stock sample was underpowered.
* H2 low volatility / quality: needs point-in-time fundamentals; documented in many markets.
* H3 short-term reversal as liquidity provision: gross signal existed (rev_5d) but costs dominated; test only a cost-aware implementation.
* H4 time-series trend as RISK reduction (not return enhancement): drawdown reduction was suggestive (p 0.15-0.25); test on pre-2015 data incl. 2008.
Not testable with free data (excluded until data exists): iceberg/dark-pool detection, tick-level order flow, HFT.

## Decisions recorded 2026-12-17
* Gates: all eight unchanged.
* Benchmark (owner's rule): each universe is judged against its own index; Nifty 50 is a secondary comparison, reported only. This applies where gates 1 and 4 name Nifty 50 TRI.
* Stocks that stop trading: 30% loss stays the base case. A strategy that passes gates must also be reported at 100% loss before paper trading.
* New hypothesis: price-only low volatility (registry/hypotheses.json). Disclosure: low volatility was one of four inputs of the multi-factor strategy, so the historical data is not fully unseen. Forward paper trading is the real test.
* H1 (momentum) is the already-tested momentum strategy and H4 is a risk-reduction idea that does not target gate 1: neither is registered. H2 quality needs fundamentals; H3 is cost-dominated.
* Low volatility neighbouring settings for gate 7, fixed before its first run: top_n 10/20/30, lookback 126/252, rebalance every 42/63 sessions.
* Gate 4 (fixed 2026-12-18): capital-gains tax at 20% (held up to 12 months) and 12.5% above Rs 1.25 lakh a year (held longer), losses not carried forward, tax paid each 31 March, open positions sold on the last day. Pass = after-tax CAGR above the benchmark's buy-and-hold after tax. The all-gains-short-term scenario is reported alongside.
* Gate 6 (fixed 2026-12-18): no stock above 10% of equity when bought; no sector above 25% of equity at cost on any day. Sectors are today's NSE classification, so the sector cap is not checked when under 90% of invested money has a known sector.

## Hypothesis log
* lowvol (registered 2026-12-17): tested once on Nifty 500, 2008-2014, run 50215057003. Result: 9.0% a year against the index's 13.6% (later period 12.3% against 20.3%), 1 of 8 gates passed. Rejected as specified. Its settings are not to be changed to rescue it; any variant needs a new registration and a new test.

## Amendment: forward-test route (decided by the owner, 2026-12-19, option B)
* Gate 2 is unchanged for historical reports: a strategy tested before registration still fails it there.
* A strategy tested before registration may qualify ONLY through a forward-test registration in registry/hypotheses.json ("forward_tests"): exact settings, rationale, forward_start date and universe fixed in advance. All history before forward_start is exploratory and counts for nothing.
* Eligibility for any live capital: at least 6 months of paper trading from forward_start, then gates 1, 3, 4, 5, 6 and 7 evaluated on forward data only, with gate 8 being the paper record itself. No gate is relaxed and nothing is re-tuned during the forward period.
* Registered: rsi2 on Nifty 500, forward_start 2026-12-21, earliest review 2027-06-21.
* Live trading additionally needs the owner's explicit written approval after that review. Nothing here enables it.

## Amendment: shadow variants of the forward test (owner decision B, 2026-12-20)
* Two shadow variants of the registered RSI(2) are registered in registry/hypotheses.json with forward_start 2026-12-21, the same as RSI(2): rsi2_timestop (exit after 5 sessions) and rsi2_sectorcap (at most 2 positions per sector). Each has its own Rs 10 lakh paper account and its own record under reports/paper/shadow/.
* The registered RSI(2) is untouched: same settings, same account, same record. The shadows never feed into its evidence.
* Both variants were chosen after seeing the 2026 diagnosis, so all history is exploratory for them. Only forward paper trading from forward_start counts, under the same rules as RSI(2) (6 months, gates 1, 3 to 7 on forward data, then the owner's written approval).
* Multiple testing: three related strategies are being forward-tested. At review, gate 7 and the significance test count all three, so a variant that passes alone must still pass with that count. No further variants may be added before the review.
* No gate, threshold or setting of RSI(2) is changed.
