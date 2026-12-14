#!/usr/bin/env python3
"""Which free official NSE files exist for years before 2015? Records what each URL really returns; assumes nothing."""
import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "*/*", "Referer": "https://www.nseindia.com/"}
HOSTS = ["https://nsearchives.nseindia.com", "https://archives.nseindia.com"]


def urls():
    for d in ("1996-01-02", "2000-01-03", "2005-01-03", "2008-10-24", "2012-01-02", "2014-12-31"):
        t = pd.Timestamp(d)
        mon = t.strftime("%b").upper()
        yield f"bhavcopy {d}", f"/content/historical/EQUITIES/{t.year}/{mon}/cm{t.day:02d}{mon}{t.year}bhav.csv.zip"
    for d in ("2000-01-03", "2008-01-02", "2012-01-02", "2014-01-02"):
        yield f"index closes {d}", f"/content/indices/ind_close_all_{pd.Timestamp(d):%d%m%Y}.csv"
    yield "delisted companies", "/content/equities/delisted.xlsx"
    yield "symbol changes", "/content/equities/symbolchange.csv"


def describe(content: bytes) -> str:
    if content[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(content))
        if "[Content_Types].xml" in z.namelist():
            x = pd.read_excel(io.BytesIO(content), sheet_name=None)
            return "; ".join(f"sheet {k}: {len(v)} rows, columns {list(v.columns)[:8]}" for k, v in x.items())
        content = z.read(z.namelist()[0])
    lines = content.decode("latin-1").splitlines()
    if not lines or lines[0].lstrip().startswith("<"):
        return "HTML or empty, not data"
    return f"{len(lines) - 1} rows; header: {lines[0][:160]}"


def main():
    s = requests.Session()
    md = ["# Historical source probe", "", "| File | Host | HTTP | What came back |", "|---|---|---|---|"]
    for name, path in urls():
        for host in HOSTS:
            try:
                r = s.get(host + path, headers=UA, timeout=30)
                code, what = r.status_code, describe(r.content) if r.ok else "-"
            except Exception as e:
                code, what = "-", type(e).__name__
            md.append(f"| {name} | {host.split('//')[1]} | {code} | {what.replace('|', '/')} |")
            if code == 200:
                break
    try:                                                    # corporate actions come from the website API, which needs cookies
        s.get("https://www.nseindia.com/companies-listing/corporate-filings-actions", headers=UA, timeout=30)
        for y in (1998, 2005, 2012):
            r = s.get("https://www.nseindia.com/api/corporates-corporateActions", headers=UA, timeout=30,
                      params={"index": "equities", "from_date": f"01-01-{y}", "to_date": f"31-12-{y}"})
            what = f"{len(r.json())} records" if r.ok and r.text.lstrip().startswith("[") else "not data"
            md.append(f"| corporate actions {y} | www.nseindia.com | {r.status_code} | {what} |")
    except Exception as e:
        md.append(f"| corporate actions | www.nseindia.com | - | {type(e).__name__} |")
    Path("reports").mkdir(exist_ok=True)
    Path("reports/history_probe.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
