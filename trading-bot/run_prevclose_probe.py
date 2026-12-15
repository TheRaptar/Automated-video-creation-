#!/usr/bin/env python3
"""Is NSE's PREVCLOSE column already adjusted for splits and bonuses on the ex-date? Tests known events, then all of 2009."""
import io
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from run_history_probe import HOSTS, UA

KNOWN = [("INFY", "2004-07-01"), ("ITC", "2005-09-21"), ("BHARTIARTL", "2009-07-24"), ("ZEEL", "1999-12-01"), ("SATYAMCOMP", "2009-01-07")]


def day_file(day):
    mon = day.strftime("%b").upper()
    for host in HOSTS:
        try:
            r = requests.get(f"{host}/content/historical/EQUITIES/{day.year}/{mon}/cm{day.day:02d}{mon}{day.year}bhav.csv.zip", headers=UA, timeout=30)
            if r.ok:
                z = zipfile.ZipFile(io.BytesIO(r.content))
                df = pd.read_csv(z.open(z.namelist()[0]))
                df.columns = [c.strip().upper() for c in df.columns]
                df = df[df["SERIES"].astype(str).str.strip() == "EQ"]
                df["SYMBOL"] = df["SYMBOL"].astype(str).str.strip()
                return day, df.assign(date=day)
        except Exception:
            pass
    return day, None


def main():
    md = ["# PREVCLOSE probe", "", "## Known events (CLOSE the day before, then CLOSE and PREVCLOSE on the day)"]
    for sym, d in KNOWN:
        t = pd.Timestamp(d)
        rows = []
        for k in (-1, 0):
            day = t + pd.offsets.BDay(k)
            _, df = day_file(day)
            r = None if df is None else df[df["SYMBOL"] == sym]
            rows.append("no file" if r is None or r.empty else f"{day.date()} close {r['CLOSE'].iloc[0]} prevclose {r['PREVCLOSE'].iloc[0]}")
        md.append(f"- {sym}: {rows[0]} | {rows[1]}")
    days = pd.bdate_range("2009-01-01", "2009-12-31")
    with ThreadPoolExecutor(6) as pool:
        files = [(d, f) for d, f in pool.map(day_file, days) if f is not None]
    out = []
    prev = None
    for d, f in files:
        if prev is not None:
            m = f.merge(prev[["SYMBOL", "CLOSE"]].rename(columns={"CLOSE": "PREV_DAY_CLOSE"}), on="SYMBOL")
            m["ratio"] = m["PREVCLOSE"] / m["PREV_DAY_CLOSE"]
            out.append(m[(m["ratio"] - 1).abs() > 0.02][["date", "SYMBOL", "PREV_DAY_CLOSE", "PREVCLOSE", "CLOSE", "ratio"]])
        prev = f
    o = pd.concat(out) if out else pd.DataFrame()
    md += ["", f"## 2009: {len(files)} files. Days where PREVCLOSE differs from the previous day's CLOSE by over 2%: {len(o)}"]
    if len(o):
        md += [f"Of these, PREVCLOSE below the old close (consistent with an adjustment): {int((o['ratio'] < 0.98).sum())}; above: {int((o['ratio'] > 1.02).sum())}.", "",
               "| date | symbol | previous day close | PREVCLOSE | CLOSE |", "|---|---|---|---|---|"]
        o = o.assign(l=np.abs(np.log(o["ratio"]))).sort_values("l", ascending=False).head(40)
        md += [f"| {r.date.date()} | {r.SYMBOL} | {r.PREV_DAY_CLOSE} | {r.PREVCLOSE} | {r.CLOSE} |" for r in o.itertuples()]
    Path("reports").mkdir(exist_ok=True)
    Path("reports/prevclose_probe.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
