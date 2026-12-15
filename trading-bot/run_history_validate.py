#!/usr/bin/env python3
"""Checks the adjustment events against Yahoo's split lists for stocks that were still trading at the end of 2014 (sample)."""
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

D = Path("data_history")


def yahoo_splits(sym: str) -> pd.DataFrame:
    s = yf.Ticker(f"{sym}.NS").splits
    if s is None or len(s) == 0:
        return pd.DataFrame(columns=["date", "factor"])
    return pd.DataFrame({"date": pd.to_datetime(s.index).tz_localize(None).normalize(), "factor": 1 / s.to_numpy()}).query("factor < 1")


def match(a: pd.DataFrame, b: pd.DataFrame, days=3, tol=0.10) -> pd.Series:
    """For each row of a: is there a row of b within `days` days and within `tol` in factor?"""
    return pd.Series([bool(((b["date"] - r.date).abs() <= pd.Timedelta(days=days)).to_numpy().any() and
                           (((b["date"] - r.date).abs() <= pd.Timedelta(days=days)) & ((b["factor"] / r.factor - 1).abs() < tol)).any())
                      for r in a.itertuples()], index=a.index, dtype=bool)


def main():
    ev = pd.read_csv(D / "events_all.csv", parse_dates=["date"])
    px = pd.concat(pd.read_csv(f, usecols=["SYMBOL", "date", "TOTTRDVAL"], parse_dates=["date"]) for f in sorted(D.glob("prices_*.csv.gz")))
    last = px.groupby("SYMBOL")["date"].max()
    first = px["date"].min()
    live = last[last >= "2014-12-01"].index
    top = px[px["SYMBOL"].isin(live)].groupby("SYMBOL")["TOTTRDVAL"].sum().nlargest(150).index
    rows, mine_ok = [], []
    md = ["# Event check against Yahoo split lists", "", f"Sample: the {len(top)} most traded stocks still trading in December 2014. Window {first.year}-2014, dates within 3 days, factor within 10%.", ""]
    tot = {"yahoo": 0, "yahoo_found": 0}
    mine, missed = [], []
    for sym in top:
        try:
            y = yahoo_splits(sym)
        except Exception:
            continue
        y = y[(y["date"] >= first) & (y["date"] <= "2014-12-31")]
        m = ev[ev["SYMBOL"] == sym]
        tot["yahoo"] += len(y)
        hit = match(y, m) if len(y) else pd.Series(dtype=bool)
        tot["yahoo_found"] += int(hit.sum())
        missed += [(sym, r.date.date(), round(r.factor, 3)) for r in y[~hit.reindex(y.index, fill_value=True)].itertuples()]
        if len(m):
            ok = match(m, y) if len(y) else pd.Series(False, index=m.index)
            mine.append(m.assign(confirmed=ok))
    mine = pd.concat(mine) if mine else pd.DataFrame(columns=["source", "confirmed"])
    md += [f"Yahoo lists {tot['yahoo']} splits/bonuses in the window; our events include {tot['yahoo_found']} of them ({tot['yahoo_found'] / max(1, tot['yahoo']):.0%}).", ""]
    for src, g in mine.groupby("source"):
        md.append(f"Events from {'NSE records' if src == 'nse' else 'price detection'}: {len(g)}; confirmed by Yahoo: {int(g['confirmed'].sum())} ({g['confirmed'].mean():.0%}).")
    det = mine[mine["source"] == "detected"] if len(mine) else mine
    if len(det):
        b = pd.cut(det["factor"], [0, 0.25, 0.5, 1.0], labels=["0.25 or lower", "0.25 to 0.5", "above 0.5"])
        md += ["", "Price-detected events by factor (confirmed / total):"] + [f"- {k}: {int(g['confirmed'].sum())} / {len(g)}" for k, g in det.groupby(b, observed=True)]
    md += ["", "Yahoo events we do not have (symbol, date, factor), first 40:"] + [f"- {s} {d} {f}" for s, d, f in missed[:40]]
    bad = mine[~mine["confirmed"]].sort_values("date").head(40) if len(mine) else mine
    md += ["", "Our events Yahoo does not list (may be Yahoo gaps or our false positives), first 40:"] + [f"- {r.SYMBOL} {r.date.date()} {r.factor} {r.source}" for r in bad.itertuples()]
    Path("reports").mkdir(exist_ok=True)
    Path("reports/history_validation.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
