"""
Company name -> trading symbol from NSE's own files (listed securities, symbol changes, name changes).
Exact normalised-name matches only; a name that points to more than one symbol is left unresolved, never guessed.
"""
from __future__ import annotations

import io
import re

import pandas as pd

from .membership_log import norm_name

BASE = "https://archives.nseindia.com/content/equities/"
FILES = {"listed": "EQUITY_L.csv", "symbol_changes": "symbolchange.csv", "name_changes": "namechange.csv", "delisted": "delisted.xlsx"}
SYMBOL = re.compile(r"^[A-Z0-9&\-]+$")


def _rows(content: bytes) -> list:
    df = pd.read_csv(io.BytesIO(content), header=None, dtype=str, encoding="latin-1", on_bad_lines="skip").fillna("")
    return [[c.strip() for c in r] for r in df.itertuples(index=False)]


def _date(s: str):
    return pd.to_datetime(s, format="%d-%b-%Y", errors="coerce")


def parse_symbol_changes(content: bytes) -> list:
    """[(date, old symbol, new symbol, company name)], oldest first. Columns: name, old, new, date."""
    out = [(_date(r[3]), r[1], r[2], r[0]) for r in _rows(content) if len(r) >= 4 and pd.notna(_date(r[3])) and SYMBOL.match(r[2])]
    return sorted(out, key=lambda x: x[0])


def latest_symbol(symbol: str, changes: list, since=None) -> str:
    """Follow renames made after `since` (a symbol can be re-used, so older changes do not apply to it)."""
    since = pd.Timestamp.min if since is None else pd.Timestamp(since)
    for d, old, new, _ in changes:
        if old == symbol and d > since:
            symbol, since = new, d
    return symbol


def official_pairs(listed: bytes | None, symbol_changes: bytes | None, name_changes: bytes | None, delisted: bytes | None = None) -> list:
    changes = parse_symbol_changes(symbol_changes) if symbol_changes else []
    found: dict = {}

    def add(name, sym):
        k = norm_name(name)
        if k and SYMBOL.match(sym):
            found.setdefault(k, set()).add(sym)

    if listed:                                               # header row: SYMBOL, NAME OF COMPANY, ...
        for r in _rows(listed)[1:]:
            add(r[1], r[0])
    for d, _, new, name in changes:
        add(name, latest_symbol(new, changes, d))
    if delisted:                                             # sheet "delisted": Symbol, Company Name, ...
        try:
            d = pd.read_excel(io.BytesIO(delisted), sheet_name="delisted")
            for sym, name in zip(d["Symbol"].astype(str).str.strip(), d["Company Name"].astype(str)):
                add(name, sym)
        except Exception:
            pass
    if name_changes:                                         # columns: symbol, previous name, new name, date
        for r in _rows(name_changes):
            if len(r) >= 4 and pd.notna(_date(r[3])):
                sym = latest_symbol(r[0], changes, _date(r[3]))
                add(r[1], sym)
                add(r[2], sym)
    return sorted((k, next(iter(v))) for k, v in found.items() if len(v) == 1)
