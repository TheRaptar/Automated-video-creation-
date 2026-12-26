# Raptar paper operations

This is a read-only companion to paper.yml and the integrated review. It has no submission API,
broker sessions, trading credentials, capital access or write permission on the reports branch.
A healthy check says nothing about profitability, live execution or Gate 8.

## Coverage

* The public GitHub workflow requests a scan at minute 23 UTC every hour (minute 53 IST),
  plus manual runs and relevant changes. Read the job summary, exit status and full JSON in
  the log. Schedules can be delayed or disabled. A missing job cannot alert on itself.
  Each hosted job starts with an empty journal, verifies report history and runs a second
  process to check replay. No durable hosted state or claim of continuous uptime.
* Optional Linux service on an approved existing host runs after boot and five minutes
  after each scan, day and night. Its private SQLite journal survives restarts. The timer
  retries failures with a fresh process. Keep the GitHub check as an independent observer.
  Neither watcher starts paper sessions or silently retries orders.
* The existing daily strategies use frozen closing decisions and next-session simulated opens.
  These scans cannot react to intraday opportunities or prove a fill at 09:20 IST.
  Do not run two paper publishers.

## Reproduce on a clean checkout

Use Python 3.12 on Linux with the existing requirements installed. From trading-bot run

```bash
state=$(mktemp -d)
python run_operations.py --state-dir "$state" --sync
python run_operations.py --state-dir "$state" --sync
python run_operations.py --state-dir "$state" --health
python -m pytest -q tests/test_operations.py
```

Alternatively use `--reports-repo /path/to/clean/workflow-reports` in place of `--sync`.
Supply the full Git history. Keep the state directory outside either repository.
The sync option maintains a dedicated public clone with fast-forward updates only.
It never imports code from that clone. Use a trusted application checkout and local disk.
A writer lock prevents concurrent scans. Retain the source commits, log, status.json and
operations.sqlite. Back up SQLite with its online backup tool or while the service is stopped.

## Interpreting the output

* CURRENT uses the registered calendar and 18:00 IST cutoff. WAITING means one new report is
  pending. All previews are held. OVERDUE starts at 05:00 IST before the next trading
  session, four hours before publication closes. A longer backlog or uncovered calendar
  is an error. Check the original paper job and exchange data before intervening.
* Each scan rebuilds all three books from the corrected opening, checks both sector weights
  at the latest close, costs, cash, dated publications, decision digests and subsequent
  statement marks. The 23 December 2026 transition stays excluded. LEDGER_MATCH only compares
  the statement with stored opens plus the registered five basis points. An empty decision
  gets NO_TRADES. Missing, partial, wrong or extra fills stop reconciliation. Preserve and
  investigate the discrepancy even if legitimate opening size variation caused it.
  No outcome grants independent execution credit. Use the integrated review and dated
  exchange evidence separately.
* Daily and since-start returns use marked paper equity after model charges, before income
  tax. Drawdown uses the running peak. The short since-start series includes the correction.
  The stress table holds sizes fixed and recalculates fees at 5, 10, 25 and 50 bps. It
  measures incremental cost in INR for the latest day. It does not model participation,
  adverse selection or a new portfolio trajectory.
* paper_journal.book_estimate is a separate offline depth experiment. Supply a time-zoned
  exchange observation and receipt, tick, buy ceiling or sell floor, and ordered two-sided
  price/size levels for one instrument. It estimates visible executable size and VWAP within
  the existing trading window at up to five seconds age. No hidden liquidity, queue, latency
  or guaranteed fills. Never reuse a snapshot across competing orders. No bid/ask feed is
  connected. Keep raw snapshots and timestamps separately if collected.
* The preview reserves buys jointly at 50 bps, checks concentration, cash buffer, sector
  weights on both bases and the daily loss rule. Pending sales free no capacity. A warning
  holds new buys. OBSERVE_ONLY conveys no authorization. Market depth, turnover, live prices,
  outages and intraday exposure still require separate controls.

## Recovery and stops

The local modes are OBSERVE, REDUCE_ONLY and HALT. Set an auditable local restriction with

```bash
python run_operations.py --state-dir "$state" --set-mode HALT --reason "operator drill"
python run_operations.py --state-dir "$state" --sync
```

Use the service state directory when controlling that installation. Stop the timer and
wait for any active scan to end first. A local control requires a reason and another scan.
HALT holds both sides, REDUCE_ONLY holds buys. The optional GitHub repository variable
RAPTAR_PAPER_MODE can restrict its next scan. The stricter control wins. Invalid values
fail closed. These modes only control the watchdog preview. They cannot stop the registered
paper trials or cancel any external order.

The scan exits nonzero on error, HALT or OVERDUE. A transaction conflict, rollback or
changed checkpoint latches local HALT. Other errors invalidate current health and are retried
by the next scan. Never delete a conflict to silence it. Preserve the database, compare
statement and decision commits, resolve the source of the incident, then record an explicit
OBSERVE reset with a reason and verify two clean scans. Missing, future, failed or older
than 15 minute local heartbeats fail --health. Arrange independent heartbeat monitoring
before relying on a host. A failed disk or host may leave the previous status file behind.

## Optional unattended installation

Use root-owned reviewed code at /opt/raptar/trading-bot and a Python environment at
/opt/raptar/venv with the project dependencies. Provide git, trusted CA certificates,
network access to public GitHub and a synchronized clock. No broker or GitHub tokens.
Inspect the units, then on the authorized Linux host run

```bash
sudo install -m 0644 raptar-watch.service raptar-watch.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now raptar-watch.timer
systemctl list-timers raptar-watch.timer
sudo journalctl -u raptar-watch.service -n 20
```

Check two cycles and a reboot, simulate a lost connection, verify the independent alarm
and test a backup restore. Disable with `sudo systemctl disable --now raptar-watch.timer`.
Retain /var/lib/raptar-watch. No automatic code updates.

Before any separate live authorization, validate the market feed and broker acknowledgements
in a sandbox, reconcile partial fills and unknown order states before resending anything,
test duplicate prevention across hosts, enforce independent hard exposure and loss limits,
test cancel and emergency procedures and satisfy the charter's forward and tracking gates.
