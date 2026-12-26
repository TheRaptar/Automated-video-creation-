# Raptar operating model

December 2026 · Research and paper trading only

The [charter](RESEARCH_CHARTER.md) and [registered settings](registry/hypotheses.json)
govern every eligibility decision. No strategy has qualified. Live execution is absent.
The platform can report a problem without silently changing a registered experiment.

## One daily review

[Open the workflow](https://github.com/TheRaptar/Automated-video-creation-/actions/workflows/raptar.yml) after a registered paper run.
The job reads a separate full checkout of the report branch with read-only permissions.
Its summary and 90-day artifact identify the code commit, evidence commit, account-level
exceptions, input hashes and current market checks. No report is written to the paper branch.
A completed review means the checks ran. Inspect the findings even on a green run.

To reproduce with the same code and a clean, full checkout of the original report commit,
run from trading-bot with its requirements installed.

```sh
python run_platform.py --reports-repo /path/to/workflow-reports --out review-001
python -m pytest -q
```

A new output directory is required. Offline mode withholds previews that need market
observations. Add `--refresh` to cross-check the active symbols against a fresh download
from the existing free end-of-day provider. This re-measurement can change after data
revisions. The JSON saves the observed close and turnover proxy. It does not archive
the original full market panel. Use `--stop` to hold proposed exposure increases in
this review only. A preview never authorizes trading or alters the paper accounts.

## Shared evidence and decision process

1. **Data and research.** Check the pinned [data audit](https://github.com/TheRaptar/Automated-video-creation-/tree/workflow-reports/reports/quant_data/51035509028-1)
   against its canonical SHA-256 manifest. A changed snapshot stops the run. A newer
   audit requires checking its provenance before updating the pin. The ledger's legacy
   count is approximate. Every new trial gets its own data hash, rationale and trial count.
   Registration precedes testing. No new trial is launched here.
2. **Hypotheses.** Q1 uses the existing inverse-volatility allocator and monthly simulator
   as a proposed risk sleeve. On the frozen sample, provider closes for both NIFTYBEES
   and GOLDBEES still carry pre-split factors on 19 and 20 December 2019.
   [NSE/CML/42873](https://archives.nseindia.com/content/circulars/CML42873.pdf)
   and [42888](https://archives.nseindia.com/content/circulars/CML42888.pdf) fix the
   change date. The control compares the three dates within half a paisa in post-split
   units. It does not repair them. Daily raw execution units, verified distributions,
   total-return benchmarks and date-specific fees/tax are outstanding. Q2 is a held-out
   validation window, conditional on historical membership, independent prices, events
   and delistings. Q3 is an overlay to consider only after a recorded Q1 result.
   No automatic exemption from stock, sector or statistical criteria applies.
3. **Strategy and portfolio.** The existing engine runs the registered primary account
   and two independent shadows. Never add their capital, pool their observations or
   treat them as three independent discoveries. Eligible future strategies should
   propose holdings to a common portfolio before any risk or execution decision.
   Net overlaps once. Include turnover and costs. No unvalidated strategy receives
   capital. Walk-forward tests must separate training, decisions and subsequent fills.
   An allocation or ML rule must beat a simpler predeclared baseline outside its training
   window after realistic expenses. Preserve failed trials. Keep 30% and 100% delisting
   scenarios and record turnover, risk, taxes and statistical uncertainty separately.
4. **Reconciliation.** Rebuild closing cash from original paper capital, open purchases,
   exits and delivery charges. Match marked equity, realised and unrealised profit and
   fees within one paisa. Zero idle interest and no tax debit are properties of this
   registered replay. Suspensions, stop exits and delisting events need separate review.
   Check sector cost against 25% of closing equity and purchases against the existing
   10% plus 0.5 percentage point fill tolerance. Current sector classifications are proxies.
5. **Timing.** A dated file can be a replay. Inspect report Git commit times, require one
   observed publication from the 18:00 IST cutoff until strictly before the next
   regular 09:00 IST [pre-open](https://www.nseindia.com/static/products-services/equity-market-pre-open).
   This conservative evidence convention is separate from the trading window.
   Missing, amended or late decisions earn no credit. Count a nonempty matched session
   at most once. Different buy quantities can arise from opening prices. Flag them for
   review and withhold credit pending an independently defined tracking band.
   The forward calendar includes regular cash sessions under [NSE/CMTR/78111](https://nsearchives.nseindia.com/content/circulars/CMTR78111.pdf).
   Verify amendments and the 29 October 2027 Muhurat session before processing
   the 28 October decision. Unknown calendars stop publication. Treat Git timestamps
   as operational evidence only.
6. **Risk and review.** Preview price, stock, sector, position count, daily loss, cash
   buffer, slippage and fees together. Reserve each accepted estimate before the next.
   A pending sale frees no cash or capacity. Turnover is a 20-session close-times-volume
   proxy. The check cannot establish raw traded value, fill availability or broker liquidity.
   A hold is diagnostic. A sell can remain reviewable when buys are frozen. Insufficient
   market evidence must never create an authorization. Stale sessions fail the job.
   Gate 8 needs six months, six verified rebalances and a verified tracking band.
   No such band has been established. The other seven gates still apply independently.

## Boundary for a future authorized execution service

Keep connectivity outside research and CI. Only a separately approved adapter could
consume a reconciled portfolio and signed-off risk limits. It would require a private
secret store, scoped credentials, revocation and separation from public artifacts.
Before submission, reconcile settled positions, buying power, pending quantities,
calendar, quote age and all limits. Persist an intent ID and state before transmission.
Deduplicate acknowledgements and fills, including partial fills. After a disconnect,
query authoritative order and position records before retrying. Unknown status must
freeze new risk. Record every transition and reconcile end-of-day statements.
Require a tested persistent emergency stop, independent monitoring, restart drills,
broker authorization and explicit approval for real capital. These controls remain
future work. There is no live switch or credential path in the review.

## Proposed operating model for delivery trading

**Design only.** Keep the registered signals, paper state and research evidence separate
from any future real account. The three paper portfolios are experiments. Never add
them together or copy their rupee balances into a funded account. Use the same
decision format and one portfolio risk service per authorized account.

| Phase in IST | Required behavior before any future live use |
|---|---|
| After the verified close | Wait for complete data and the 18:00 cutoff. Freeze the dated inputs, strategy version, prior portfolio, intended instruments, side and quantity ceilings. Record the next eligible session and expiry. |
| Before pre-open | Start a private supervised worker early. Verify the session, clock, broker permissions, sell authorization, funds, settled holdings, open orders, corporate actions, instrument IDs and current limits. Alert on missing decisions well before 09:00. Skip late entries. |
| Opening and continuous trading | Observe fresh quotes, tradability, spreads, depth, price bands and order events. Follow only an approved execution window. Revalue every holding and recalculate risk on quotes and fills. Never regenerate daily signals on a tick. |
| Through final settlement of order status | Track applicable auctions, halts, cancellations and late fills. Reconcile trade IDs, quantities, prices, fees, cash, obligations and positions against broker records. Check the contract note when available. Unexplained differences block the next start. |
| Outside market hours | Disarm submission. Monitor missed jobs, overnight exposures, authentication deadlines, backups and exchange notices. Test recovery without connectivity to a broker. |

### Opening price is a benchmark

The paper engine simulates the next open plus adverse 5 bps. The standalone time
gate accepts 09:20 through 15:15. A close preview does not call that time gate.
An opening auction price is unknown before matching. Waiting to observe it and
then assuming a fill at that price creates an impossible guarantee.

Before deployment, observe the original basket without sending orders. Retain dated
bid, ask, available size, tick size, timestamp and market phase at the first eligible
decision. Compare that executable estimate with the paper assumption. Record missing
observations, costs, delays and unfilled quantities. Measure adverse slippage in bps
as 10000 times (fill / benchmark minus one) for buys, reversing the sign for sells.
Record opportunity cost separately for unfilled shares. Never infer depth or queue
priority from daily bars. Keep this diagnostic out of the official ledger. Predefine
the tracking band and test any different execution policy prospectively before
seeking approval. Do not retune the registered strategy.

### Failure and recovery drills

- Use an independent watchdog and a single active writer. Store a unique intent
  per account, session, decision and leg before sending. Fence off a stale writer
  after failover. A restarted worker begins disarmed and reconciles outstanding
  intents before processing another event.
- Reserve worst-case cash including charges, sellable units and sector capacity
  across all pending orders. Count cost and marked exposure, enforce the stock,
  sector, liquidity, loss and turnover limits, and never fund a purchase with an
  unconfirmed sale. A gap can breach a cap without a trade. Freeze additions,
  alert and follow the approved risk-reduction procedure.
- Simulate a timeout after acceptance, partial fill followed by cancellation, late
  fill after a cancellation request, duplicate event, out-of-order update and
  restart. An acknowledgement proves receipt only. Unknown outcomes retain their
  reservations. Reconcile before retrying and count each trade ID once.
- Inject stale quotes, feed gaps, clock drift, expired credentials, trading halts
  and divergent balances. Block new exposure, continue tracking outstanding risk,
  and escalate unresolved discrepancies. A persistent emergency stop must survive
  restarts. Verify cancellations independently and keep a manual recovery route.
- Run deterministic decisions on reviewed releases outside shared CI. Keep private
  records, encrypted backups and scoped secrets isolated. Test restore, alert
  delivery and revocation. Verify the permitted API, hosting, authorization and
  order types with the chosen intermediary before integration.

Require zero unexplained reconciliation differences, duplicate fills or unauthorized
intents in recovery tests. Preserve every incident and negative result. The charter,
validated trading evidence, capital limits and separate written approval still govern
deployment. None of these proposed controls creates an execution path.

## Paper controls effective 23 December 2026

The main paper workflow now advances each account from its own last statement and frozen
basket through the existing engine. This supersedes daily reconstruction from changing
signals. The standalone replay and the historical research engine defaults remain available.
The registered indicators, ranking, time stop, sector shadow and charter are unchanged.

The [unaltered 22 December replay](https://github.com/TheRaptar/Automated-video-creation-/tree/70f9668d8af00492bd5cc6d5b8190924d2a85411/reports/paper)
had three Financial Services entries in two accounts. The first decisions were late.
The one-time correction checks the hash of every paper CSV, processes entries in their
original ranking and excludes the third purchase in the primary and time-stop accounts.
It reverses that purchase, its charge and its unrealised result. This is an opening
balance correction only. It earns no forward credit and creates no exit. The original
historical breach remains on record. The two timely baskets for INDIGO and the shadow
basket for LALPATHLAB retain their original files, quantities and publication times.

All three accounts enforce the 25% sector cap on both cost and market value. Reserve the
whole basket with expenses at decision time. No new commitment relies on a pending sale.
Check again after actual simulated exits at the following open, before each purchase.
A frozen buy quantity is a ceiling. A gap can reduce or prevent a fill. Exact quantities
are required for verification. Missing prices, revisions or missing classifications cannot
qualify. A decline in equity or price change can still create a breach between observations.
At the close record any excess, suppress additions and target the last-ranked excess
holdings for sale at the next open. Never manufacture a same-close disposal.

The workflow checks the exchange session at multiple times after 18:00 IST, publishes
all accounts together in one Git commit, and refuses to replace a dated basket.
Runs of the same session have no effect. A late or missed session needs recovery and
cannot receive credit. GitHub scheduling by itself cannot guarantee a publication time.
Keep the calendar verified before extending into a new year. The review distinguishes
current sector risk, the last publication, execution of the preceding basket and Gate 8.
Compare side, symbol, quantity, session and price with the frozen file and a refreshed
open from the same provider. Costs, cash and closing values must also reconcile.
Use NSE Bhavcopy separately for an independent check. An empty basket, pending evidence
or a late decision cannot establish successful execution. Only the paper environment is in scope.

## Evidence update on 23 December 2026

The secondary data provider omitted 22 December even in a response that included
23 December. The review uses the official NSE index close file and 20 dated UDiFF
equity files. It records archive URLs and SHA-256 digests. Secondary gaps are explicit.
Missing NSE sessions, invalid prices, conflicting observed marks or a mismatched
execution prevent a clean review. The index closes are price indexes only.

The registered runner retains the existing signal history. From 22 December it checks
active positions and decisions against NSE, validates the Nifty 50 close and uses the
dated Nifty 500 closing index value. A missing equity bar needs an actual traded
exchange row and a matching previous close on the same price basis. Each daily run
records the source files and recovered symbols. Unresolved active events halt publication.

The opening adjustment was committed at 12:05:02 IST on 23 December. Even if the
frozen quantities and opens match that day, the initial session is a transition.
None of the three accounts earns forward credit for it. Later sessions require
unchanged proof published in the same timely commit as the following decision.
A session without trades earns no rebalance credit. Existing charter gates still apply.
