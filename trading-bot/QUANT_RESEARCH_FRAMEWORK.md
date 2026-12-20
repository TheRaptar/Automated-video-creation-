# Quantitative research framework (PROPOSAL, 20 December 2026)

Status: a proposal for the owner's approval. It changes nothing: not the Research Charter, not the registry, not any registered strategy, not any past result.
Nothing here starts real-money trading, and nothing needs a paid service unless the owner approves it.

## 1. What our own record says

| Finding | Evidence |
|---|---|
| No strategy has passed the Charter | Phase 2 (2013-2020): 0 of 15 runs passed all gates; pre-2015 (2008-2014, Nifty 500): best 4 of 8 gates |
| Everything tested so far is cheap, price-only and indicator-based | RSI(2), momentum, Donchian, multi-factor (18 price factors), low volatility |
| The only consistent benefit is smaller drawdowns, not stock selection | 2008-2014: worst fall -8% to -31% against the index's -47%. The window holds essentially one crash (2008), so it is one observation |
| Stock-picking skill was not demonstrated | Multi-factor failed the random-pick test (gate 5); momentum and low volatility lost to the index |
| Frequent trading is a cost trap | Delivery round trip costs about 0.34% (STT is 84% of charges). RSI(2) at 12 round trips a year pays about 4% a year before any profit |
| Part of "profit" was cash interest | 8% to 31% of strategy profit in 2008-2014 came from idle cash at 6% |
| A single year says little | RSI(2) per year since 2018: -19%, -10%, +29%, +117%, -21%, +43%, +20%, -8%, -13% (today's index members, so flattering) |
| The tooling is good | Rank-IC lab, random-pick null test, timing test, independent verifier, paper runner, tax and cost models |

What failed: short-horizon indicator trading after costs; picking stocks from price patterns; relying on a favourable window.
What is reusable: the factor lab, the null tests, the cost and tax model, the verifier, and the regime filter as a risk tool.

## 2. The statistical reality (this decides what is even testable)

Years of history needed to detect a true information ratio (excess return over tracking error) with 80% power; k = number of ideas tested:

| True IR | k=1 | k=5 | k=20 | k=72 |
|---|---|---|---|---|
| 0.5 | 25 | 40 | 53 | 65 |
| 0.75 | 11 | 18 | 24 | 29 |
| 1.0 | 6 | 10 | 13 | 16 |

- We have about 20 years of NSE history, and all of it has been looked at. Only a very strong edge (IR of about 1) can be confirmed on it.
- With 72 variants tried over 14 years, the best Sharpe expected from luck alone is about 0.78. Our best "leads" are inside that range.
- A 6-month paper test has 10% to 17% power to confirm an edge. **It is an operations test, not statistical proof.** A pass cannot validate a strategy, so paper trading must never be read as validation. (A Charter wording point for the owner to decide; not changed here.)
- Therefore: few hypotheses, mechanism first, no tuning, evidence from data we have not used.

## 3. Sources of genuinely unused data (free)

1. **Forward time**: slow, but the only fully clean sample. Already running for RSI(2) and two shadows.
2. **India before 2006**: never tested. NSE bhavcopies exist from 1994 (probed in HISTORICAL_DATA.md). Needs split/bonus adjustment, delisting treatment and symbol changes. Risky engineering; start with a feasibility audit on about 20 stocks.
3. **Other markets**: US, UK, Japan, Hong Kong indices and ETFs from free sources. They test whether a generic effect (volatility targeting, trend, risk parity) exists at all, independently of India. They do not prove it works in India.
4. **Frozen replication**: a rule with literature-fixed parameters, run once, results recorded whatever they are.

Not free, so not used without approval: point-in-time fundamentals (value, quality), tick and order-book data, official total-return indices, F&O history beyond NSE's public files.

## 4. What can and cannot be done with our constraints

| Area | Verdict | Why |
|---|---|---|
| Statistical arbitrage, pairs | Defer | Cash-market delivery cannot short. Futures lots are large against Rs 10 lakh, and margin is heavy. Researchable, not tradable at this size |
| Short-term mean reversion | Dead on cost | Needs gross edge above about 0.34% per round trip every time |
| Momentum, trend | Replicate, do not re-tune | Already tested. Use only frozen, literature parameters on new data |
| Value, quality | Blocked | No free point-in-time fundamentals; bring-your-own loader exists (60-day lag enforced) |
| Volatility, low risk | Partly tested | Low volatility (stocks) was rejected; volatility as an exposure overlay is untested |
| Regime detection | Useful as risk control | Trend and breadth filters reduced drawdowns; treat as risk management, not alpha |
| Relative strength, sector rotation | Possible, low power | Few liquid sector ETFs; few independent bets |
| Multi-factor models | Only one lead, not significant | Needs one-shot confirmation on unseen data |
| Portfolio optimisation | Limited value | 10 to 20 positions; return forecasts are noisy; use risk (covariance) estimates only, with shrinkage |
| Risk parity, volatility targeting | Best fit | Works at asset level with liquid ETFs (Nifty BeES, Gold BeES, liquid fund): low turnover, tiny costs, free data (about 2007 onward) |
| Drawdown control | Fits | Exposure ladders and kill switches are risk tools, testable and cheap |

## 5. Repeatable research process

Each step leaves a file in the repository.

0. **Idea card** (docs/ideas): mechanism in plain words, who loses money on the other side, why it should persist, expected sign and size, cost hurdle, data needed. No code yet.
1. **Pre-registration**: exact rule, parameters, universe, dates, benchmark, success criterion, number of trials allowed. Dated entry in `registry/hypotheses.json` before any test touches the data.
2. **Data snapshot**: file hashes and date range recorded; survivorship and delisting treatment stated.
3. **Single look**: run once on the confirmation data. The result is recorded whether good or bad.
4. **Robustness (after the look, not before)**: neighbouring parameters, cost stress (x2), delisting loss 30% and 100%, sub-periods. These can only weaken a claim.
5. **Multiple-testing ledger**: every experiment appends a row (id, date, git commit, data hash, parameters, result). The count feeds the significance bar (deflated Sharpe or Bonferroni).
6. **Forward paper trading** for implementation checking, not proof.
7. **Owner decision** on any real money, in writing.

Hard rules: a changed rule is a new hypothesis. A result used to adjust a rule can no longer confirm it. Past results are never overwritten; reports are dated.

## 6. Portfolio and risk toolkit (proposed order)

1. Position and portfolio limits already in place: 10% per stock, 25% per sector, 2% of daily value, kill switch (`risk_gate.py`).
2. Volatility targeting: scale exposure by target volatility over trailing realised volatility (60 days), monthly, with a band to avoid trading on noise.
3. Risk parity across a small set of liquid ETFs, weights from trailing volatility only (no return forecasts).
4. Covariance with shrinkage (Ledoit-Wolf) for risk reports and sizing.
5. Drawdown ladder: pre-set exposure cuts at -8%, -12%, -16% account drawdown, with a written re-entry rule.
6. Breadth (share of Nifty 500 stocks above their 200-day average) as an additional regime input, tested as an overlay only.

## 7. Proposed first hypotheses (cards, NOT registered)

**Q1. Volatility-targeted multi-asset ETF allocation.** Hold Nifty BeES, Gold BeES and a liquid fund; weights set by inverse trailing volatility with a portfolio volatility target of 10%; monthly, 0.5-point bands.
Mechanism: volatility clusters, so risk can be controlled even when returns cannot be forecast. Claim: smaller drawdown and similar or better risk-adjusted return than 100% Nifty after costs and tax. Not a claim of higher return.
Evidence plan: India 2007 onward (exploratory, since the period is known), the same frozen rule on independent markets, then forward.
Turnover: about 12 trades a year, cost under 0.5% a year.

**Q2. One-shot confirmation of the existing strategies on pre-2006 India**, with settings frozen as they are today. A pass is not required; the point is an honest out-of-sample number. Needs the data audit first. Using the window once forfeits it for those strategies.

**Q3. Market-breadth risk overlay on Q1** (reduce exposure when fewer than 40% of Nifty 500 stocks are above their 200-day average). Only after Q1 is recorded, and only if Q1 leaves a clear gap.

At most three hypotheses before the next review.

## 8. Roadmap

| Step | Work | Needs approval |
|---|---|---|
| R0 | Experiment ledger, hypothesis card template, data-snapshot hashes, trial counter; fast monthly portfolio simulator with the existing cost and tax models | Yes (new code only) |
| R1 | Pre-2006 feasibility audit (20 stocks, compare with whatever independent prices exist) | Yes |
| R2 | Register Q1 and run it once | Yes (registration) |
| R3 | Q2 one-shot, only if R1 passes | Yes |
| R4 | Forward paper trading of whatever survives | Yes |

## 9. Open decisions for the owner
1. Approve R0 and R1 (infrastructure and the data audit).
2. Approve registering Q1 (and its exact parameters above).
3. Confirm free data only, as now.
4. Whether to amend the Charter so that the 6-month paper stage is described as an operations check rather than evidence (draft available on request).
