"""Private local paper diagnostics. No network, no live mode, no order submission."""
from __future__ import annotations

import json
import math
import sqlite3
from decimal import Decimal
from pathlib import Path

import pandas as pd

from algo.costs import DeliveryCosts
from algo.paper_control import require
from algo.risk_gate import Limits
from run_paper import HOLIDAYS, calendar_covers


def encode(obj):
    return json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":"))


def price(x):
    require(type(x) in (int, float) and math.isfinite(x) and x > 0, "invalid quote")
    return Decimal(str(x))


def stress(side, shares, opening, bps):
    """Additional cash drag relative to 5 bps, fixed quantities. Include fee differences."""
    require(side in ("BUY", "SELL") and type(shares) is int and shares > 0, "invalid leg")
    require(type(bps) is int and 5 <= bps < 10000, "invalid stress")
    sign = 1 if side == "BUY" else -1
    def debit(slip):
        value = float(price(opening)) * shares * (1 + sign * slip / 10000)
        return sign * value + DeliveryCosts().charges(side, value)
    return debit(bps) - debit(5)


def book_estimate(order, day, observed, received, bids, asks, tick, limit, opening):
    """One observed depth snapshot. No interpolation, resting fills or auction guarantees."""
    stamp, now = pd.Timestamp(observed), pd.Timestamp(received)
    require(stamp.tzinfo is not None and now.tzinfo is not None, "timezone required")
    local = stamp.tz_convert("Asia/Kolkata")
    session = pd.Timestamp(local.date())
    require(calendar_covers(session) and session.weekday() < 5 and session not in HOLIDAYS,
            "not a covered session")
    require(str(local.date()) == day and Limits().window_start <= local.time() <= Limits().window_end
            and now.tz_convert("Asia/Kolkata").time() <= Limits().window_end
            and 0 <= (now - stamp).total_seconds() <= 5, "stale, future or outside window")
    require(order.side in ("BUY", "SELL") and type(order.qty) is int and order.qty > 0, "invalid order")
    opening, tick, limit = map(price, (opening, tick, limit))
    require(limit % tick == 0, "off-tick limit")
    def levels(rows, direction):
        result = []
        for p, n in rows:
            p = price(p)
            require(p % tick == 0 and type(n) is int and n > 0, "invalid depth")
            require(not result or direction * (p - result[-1][0]) > 0, "unordered depth")
            result.append((p, n))
        return result
    bids, asks = levels(bids, -1), levels(asks, 1)
    require(bids and asks and bids[0][0] < asks[0][0], "missing or crossed book")
    buy = order.side == "BUY"
    filled, cost = 0, Decimal(0)
    for p, size in (asks if buy else bids):
        if (p > limit if buy else p < limit):
            break
        take = min(order.qty - filled, size)
        cost += p * take
        filled += take
        if filled == order.qty:
            break
    vwap = cost / filled if filled else None
    return dict(kind="DEPTH_ESTIMATE_ONLY", symbol=order.symbol, side=order.side, shares=filled,
                unfilled=order.qty - filled, vwap=float(vwap) if filled else None,
                adverse_bps=float((vwap / opening - 1) * (10000 if buy else -10000)) if filled else None,
                fees=DeliveryCosts().charges(order.side, float(cost)) if filled else 0.)


class Journal:
    """Single-host restart state. Only immutable paper observations enter this database."""

    def __init__(self, path):
        self.db = sqlite3.connect(Path(path), timeout=5, isolation_level=None)
        self.db.execute("PRAGMA synchronous=FULL")
        require(self.db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "journal damaged")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS controls(
                seq INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, mode TEXT, reason TEXT);
            CREATE TABLE IF NOT EXISTS sessions(
                day TEXT PRIMARY KEY, digest TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS fills(
                account TEXT, day TEXT, event_id TEXT, symbol TEXT, side TEXT, qty INTEGER, price REAL,
                PRIMARY KEY(account,day,event_id));
        """)

    def mode(self):
        row = self.db.execute("SELECT mode FROM controls ORDER BY seq DESC LIMIT 1").fetchone()
        mode = row[0] if row else "OBSERVE"
        require(mode in ("OBSERVE", "REDUCE_ONLY", "HALT"), "invalid control")
        return mode

    def control(self, mode, reason):
        require(mode in ("OBSERVE", "REDUCE_ONLY", "HALT") and reason.strip(), "invalid control")
        self.db.execute("INSERT INTO controls(mode,reason) VALUES(?,?)", (mode, reason))

    def save(self, day, digest, payload, events, prior=None):
        """Atomically check all three books. A bad batch never replaces earlier evidence."""
        body = encode(payload)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            latest = self.db.execute("SELECT max(day) FROM sessions").fetchone()[0]
            require(not latest or day >= latest, "report rollback")
            if latest and latest < day:
                last = self.db.execute("SELECT digest FROM sessions WHERE day=?", (latest,)).fetchone()[0]
                require(prior and prior.get(latest) == last, "previous evidence changed")
            prev = self.db.execute("SELECT digest,payload FROM sessions WHERE day=?", (day,)).fetchone()
            require(prev is None or prev == (digest, body), "revised session")
            for account, event_id, symbol, side, qty, px in events:
                require(side in ("BUY","SELL") and type(qty) is int and qty > 0, "invalid fill")
                price(px)
                key = (account, day, event_id)
                data = (symbol, side, qty, px)
                row = self.db.execute("SELECT symbol,side,qty,price FROM fills WHERE account=? "
                                      "AND day=? AND event_id=?", key).fetchone()
                require(row is None or row == data, "conflicting fill")
                if row is None:
                    require(prev is None, "new fill after close")
                    self.db.execute("INSERT INTO fills VALUES(?,?,?,?,?,?,?)", key + data)
            stored = self.db.execute("SELECT account,event_id,symbol,side,qty,price FROM fills WHERE day=?",
                                     (day,)).fetchall()
            require(sorted(stored) == sorted(set(events)), "fill set mismatch")
            if prev is None:
                self.db.execute("INSERT INTO sessions VALUES(?,?,?)", (day, digest, body))
            self.db.commit()
        except Exception:
            self.db.rollback()
            self.control("HALT", "journal conflict or failed transaction")
            raise
        return "REPLAY" if prev else "RECORDED"
