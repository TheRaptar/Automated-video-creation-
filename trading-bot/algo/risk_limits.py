"""Gate 6 caps (fixed 2026-12-18): no stock above 10% of equity when bought (0.5 point allowed for slippage in the fill price); no sector above 25% of equity (cost basis, any day)."""
from __future__ import annotations

import pandas as pd

STOCK_CAP, SECTOR_CAP, MIN_COVERAGE, STOCK_TOL = 0.10, 0.25, 0.90, 0.005


def sector_map(constituents: pd.DataFrame | None) -> dict:
    if constituents is None or not len(constituents) or "Industry" not in constituents.columns:
        return {}
    return {str(s).strip().upper(): str(i).strip() for s, i in zip(constituents["Symbol"], constituents["Industry"])}


def _key(sym: str) -> str:
    return str(sym).split(".")[0].upper()


def limits_check(res, sectors: dict | None):
    """(True/False/None, evidence). None = cannot be checked (too few holdings have a known sector)."""
    t = res.trades
    if not len(t):
        return None, "no trades"
    eq = res.equity
    t = t.assign(entry_date=pd.to_datetime(t["entry_date"]), exit_date=pd.to_datetime(t["exit_date"]))
    t["cost"] = t["entry_price"] * t["shares"]
    before = eq.shift(1).fillna(eq.iloc[0])                 # orders are sized on the previous close
    w = t["cost"].to_numpy() / before.reindex(t["entry_date"], method="ffill").to_numpy()
    stock_max = float(w.max())
    if not sectors:
        return None, f"largest stock {stock_max:.1%} at purchase (cap {STOCK_CAP:.0%}); no sector data"
    t["sector"] = t["symbol"].map(lambda s: sectors.get(_key(s)))
    cov = float(t.loc[t["sector"].notna(), "cost"].sum() / t["cost"].sum())
    ok_stock = stock_max <= STOCK_CAP + STOCK_TOL + 1e-9
    if cov < MIN_COVERAGE:
        return (False if not ok_stock else None), (f"largest stock {stock_max:.1%} (cap {STOCK_CAP:.0%}); sector known for only {cov:.0%} of money "
                                                   f"invested (need {MIN_COVERAGE:.0%}), so the sector cap cannot be checked")
    k = t[t["sector"].notna()]
    days = eq.index
    peak, who = 0.0, ""
    for sec, g in k.groupby("sector"):
        s = pd.Series(0.0, index=days)
        for e, x, c in zip(g["entry_date"], g["exit_date"], g["cost"]):
            s.loc[e:x - pd.Timedelta(days=1)] += c
        share = float((s / eq).max())
        if share > peak:
            peak, who = share, sec
    ok = ok_stock and peak <= SECTOR_CAP + 1e-9
    return ok, (f"largest stock {stock_max:.1%} at purchase (cap {STOCK_CAP:.0%}); largest sector {who} {peak:.1%} (cap {SECTOR_CAP:.0%}); "
                f"sector known for {cov:.0%} of money invested; sectors are today's classification")
