# Research infrastructure and R1 audit — 2026-12-20

Additive research tools; existing paper runner, Charter, registry, results and
stock strategies are untouched. Free data only. No market-data strategy tests.

* `algo/snapshot.py`: canonical file-relative SHA-256 manifest for explicit data
  inputs; same bytes and relative filenames produce the same hash.
* `algo/monthly_portfolio.py`: daily-marked, monthly signal/next-open research
  simulation, sell-first constrained cash, FIFO lot tracking, fees/slippage,
  drift bands, provisional tax sensitivity using existing year_tax. No brokerage
  API. Fractional adjusted units and terminal tax deductions are modelling
  assumptions, not historical contract notes or actual annual tax cash flows.
  Mixed-asset tax rules, liquidity/ADV and data validation need separate checks
  before any evidence-bearing ETF trial.
* R1: `run_pre2006_audit.py` selects 20 EQ stocks on the first available January
  1996 session (10 highest turnover plus 10 evenly spread through lower ranks).
  Inspect Jan weekdays 1996–2005 and official event windows. Match exact dated
  NSE symbol changes and compare available Yahoo closes/stock splits. Unavailable,
  ambiguous or non-adjoined history is not silently filled or treated as a pass.
  Association of a current Yahoo ticker with an old company is not independently
  established. Audit is a sample; full daily data, delistings, total-return
  adjustments and historical membership remain unverified. No backtest.
* GitHub Actions runs the audit upon initial merge or manual dispatch. Dated
  summaries and manifests go under `workflow-reports/reports/r1/<run-id>-<attempt>/`
  and supporting evidence into a 90-day artifact. Prior reports are untouched.
* Q1 and paper-stage wording are drafts, not registry/Charter changes. Legacy
  trial count is unchanged because no strategy was evaluated on market data.

Local synthetic tests: `python -m unittest discover -s tests -p test_research_infra.py`.
Full regression: `python -m pytest -q`.

Owner approval 2026-12-20: free data only, continue the R0/R1 research work,
prepare Q1's exact pre-registration specification and a Charter wording draft,
retain the 30% delisting-loss base case with 100% sensitivity for passing
strategies. Q1 is not registered yet; the draft does not modify the Charter.
