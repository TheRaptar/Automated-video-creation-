# Review of the eight gates as coded (14 December 2026)

No gate, threshold or charter text has been changed. The charter stays **proposed**.

## Most important finding: no strategy could have passed
- **Gate 5 is mathematically impossible.** With 1,000 random runs the smallest possible p-value is 1/1001 = 0.00100.
  The threshold is 0.01 / 72 variants = 0.00014. At least **7,199 runs** are needed (10,000 would leave room).
- **Gates 4 and 8 are never passable** (tax scenarios not built; paper months fixed at 0). **Gate 6 can never pass** (no sector data).
- **Gate 2 is fixed to "not registered"** in the pipeline; there is no way to register a hypothesis.
- So the most any run could show is 3 of 8 (gates 1, 3, 7). "No strategy passed all eight" was guaranteed and says nothing by itself.
  The return and drawdown comparisons with the index are unaffected.

## Gate by gate
| Gate | What the code does | Problems | Suggested fix (needs your approval) |
|---|---|---|---|
| 1 Out-of-sample | Last 30% of window beats own index, and ahead in 70% of rolling 3-year windows | The later period is about 2.2 years of already-used data. Rolling windows cover the whole period and overlap heavily (only about 2 independent ones) | Use truly unseen data; decide whether windows are out-of-sample only |
| 2 Rationale | Always FAIL | No registry exists | Add a dated hypothesis registry; pass only if the entry predates the test |
| 3 Regimes | Index vs 200-day average, using the previous day's label | Buckets under 252 days are skipped, so it can pass on 2 of 2; that minimum is not in the charter | State the minimum in the charter |
| 4 Tax | Not evaluated | Not built | Build short/long-term capital gains scenarios |
| 5 Chance | Random-pick Sharpe test and factor t-statistic; multi-factor only | Impossible run count (above). 72 counts only today's grids, not earlier experiments. Other strategies have no test | 10,000 runs; keep a trial registry; add tests for the other strategies |
| 6 Risk | Worst fall vs index; 2% of daily value cap | The check reads the setting, not the fills; the cap is skipped when volume is missing and never applied to sells. No sector caps | Verify actual fills; add sector data |
| 7 Stability | 80% of the parameter grid beats the index in the later period | Same short, used period as gate 1 | Re-test on unseen data |
| 8 Paper trading | Needs 6 months | Not started (correct) | None |

## Method issues that must be fixed before using older data
1. **A stock that stops trading is held at its last price forever.** No delisting loss is booked, so results with delisted stocks would be flattered.
2. **Stocks with unadjusted splits are removed for the whole period**, using knowledge from later dates.
3. **Index returns are estimated** (price index plus assumed dividends), so small excess returns are not meaningful.

## Wording
The charter and gate texts say "Nifty 50 TRI". Your decision is: own index primary, Nifty 50 secondary (reported only).
I read this as gates 1, 3, 4, 6 and 7 using the own index. The charter should say so before it is confirmed.

## Update: approved method fixes (14 December 2026)
- Random runs: default 10,000, spread across CPU cores with the same seeds. Gate 5 can now pass in principle.
- Gate 2 reads `registry/hypotheses.json`. It is empty; the four existing strategies are listed as already tested and cannot pass.
- A held stock with no price for 20 sessions is sold at 70% of its last price. **The 30% loss is an assumption** (not measured
  for India) and needs your confirmation before results on older data are relied on.
- Unchanged: all thresholds, the charter text, and gates 4, 6 and 8.
