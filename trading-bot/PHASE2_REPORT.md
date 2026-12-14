# Phase 2 report (14 December 2026)

## Verdict
**No strategy passed all eight gates on any index, so no edge is claimed.** Keep research-only: no live trading.
On this evidence, nothing justifies choosing these strategies over passive index investing.

## Results (after costs and slippage, before tax)
Test window: April 2013 to mid/late 2020 (about 7.3 years). "Later" is the last 30% of the window.

| Index | Strategy | Return/yr | Index return/yr | Later: strategy / index | Worst fall: strategy / index | Gates |
|---|---|---|---|---|---|---|
| Nifty 50 | momentum | 0.7% | 11.3% | 2.1% / 3.6% | -27.7% / -38.3% | 0 |
| Nifty 50 | donchian | -1.6% | 11.3% | -2.4% / 3.6% | -33.2% / -38.3% | 0 |
| Nifty 50 | rsi2 | 0.0% | 11.3% | -4.8% / 3.6% | -16.2% / -38.3% | 0 |
| Nifty 50 | multi-factor trend | 5.2% | 11.3% | -2.2% / 3.6% | -19.5% / -38.3% | 0 |
| Nifty 50 | multi-factor macro | 6.3% | 11.3% | 2.0% / 3.6% | -19.9% / -38.3% | 0 |
| Nifty 200 | momentum | 1.7% | 11.6% | -3.4% / 1.7% | -35.3% / -38.1% | 0 |
| Nifty 200 | donchian | 1.8% | 11.6% | -5.5% / 1.7% | -39.1% / -38.1% | 0 |
| Nifty 200 | rsi2 | 6.1% | 11.6% | -8.7% / 1.7% | -29.0% / -38.1% | 0 |
| Nifty 200 | multi-factor trend | 9.3% | 11.6% | -5.4% / 1.7% | -27.6% / -38.1% | 0 |
| Nifty 200 | multi-factor macro | 10.8% | 11.6% | 0.0% / 1.7% | -15.9% / -38.1% | 0 |
| Nifty 500 | momentum | 6.2% | 12.4% | -0.7% / 2.5% | -26.6% / -38.2% | 0 |
| Nifty 500 | donchian | 10.3% | 12.4% | -2.3% / 2.5% | -41.2% / -38.2% | 1 |
| Nifty 500 | rsi2 | 10.4% | 12.4% | -2.1% / 2.5% | -41.1% / -38.2% | 1 |
| Nifty 500 | multi-factor trend | 12.8% | 12.4% | 7.7% / 2.5% | -19.6% / -38.2% | 1 |
| Nifty 500 | multi-factor macro | 13.4% | 12.4% | 13.2% / 2.5% | -11.1% / -38.2% | 1 |

## The one lead: multi-factor on Nifty 500
The macro version beat its index overall and in the later period, with a much smaller worst fall. It is **not** evidence of an edge:
- It passed only gate 7 (stability). It failed out-of-sample consistency (1), regimes (3), chance (5) and paper trading (8).
  Gate 2 fails by construction; gates 4 and 6 were not evaluated.
- The charter treats 2015 onwards as already used data, and most of this window, including the whole later period, is in it.
- Delisted stocks are largely missing, which probably flatters results.
- 72 strategy variants have been tried.

## Limits
- Price coverage of index members averages 86-87% (Nifty 50: 87%). Prices are from Yahoo, not reconciled with NSE.
- Membership is replayed from NSE's log and is unverified after April 2013 (only one snapshot). It ends in July/September 2020.
  Nifty 200 and 500 end with 8 and 18 extra names.
- Index returns are not official total-return data: Nifty 50 uses the price index plus an assumed 1.3% dividend (ETF proxy
  rejected, correlation 0.942 vs 0.98 required); Nifty 200 and 500 use an estimate of the same kind.
- The charter names Nifty 50 TRI as the hurdle, but each run compares against its own index. This needs a decision.
- The charter is still marked "proposed". Tax scenarios, sector limits and paper trading are not built.

## Before any Phase 3 work (needs your approval)
1. Confirm the charter and settle which benchmark is the hurdle.
2. Get older data (pre-2015) for new evidence, as the charter requires. Free data may not be enough.
3. Write the hypothesis and fixed parameters before testing.

Not investment advice.
