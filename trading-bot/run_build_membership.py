#!/usr/bin/env python3
"""
Build point-in-time membership for nifty50 / nifty200 / nifty500 by replaying NSE's official inclusion/exclusion log
(IndexInclExcl.xls), mapping company names to trading symbols, and VERIFYING the result against an official snapshot.
Optional hand-maintained inputs (never guessed): data/name_aliases.csv (old_name,canonical_name), data/manual_symbols.csv (name,symbol).
Output: data/membership_<index>.csv and reports/membership_<index>/ (summary, unresolved names, rename suggestions).
"""
import argparse
import io
from pathlib import Path

import pandas as pd

from algo import nse, official_names
from algo.membership_log import build_from_log, norm_name
from algo.universe import EXPECTED_SIZE, save_membership_csv, snapshot_frames_from_zip

SHEETS = {"nifty50": "Nifty 50", "nifty200": "Nifty 200", "nifty500": "Nifty 500"}
LOG_URL = "https://archives.nseindia.com/content/indices/IndexInclExcl.xls"
PATS = ["https://www.niftyindices.com/Indices_-_Market_Capitalisation_and_Weightage/indices_data{Mon}{Y}.zip",
        "https://archives.nseindia.com/content/indices/mcwb_{mon}{yy}.zip"]


def verification_lines(rep: dict) -> list:
    """Check 2 report lines. A snapshot the replay was anchored on matches by construction, so it proves nothing."""
    lines = [f"- Snapshot {k}: replay {v['a']} names vs snapshot {v['b']}; in common {v['common']}; precision {v['precision']:.1%}, recall {v['recall']:.1%}, Jaccard {v['jaccard']:.1%}"
             for k, v in rep["verification"].items() if not (rep["anchored"] and k == rep["anchor_date"])]
    if lines:
        return lines
    if rep["anchored"] and rep["anchor_date"] in rep["verification"]:
        return ["- NOT VERIFIED: the only snapshot is the one the replay started from. Accuracy after that date is unmeasured; a second, later official snapshot is needed."]
    return ["- No snapshot could be used for verification."]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="nifty500", choices=list(SHEETS))
    ap.add_argument("--snapshot-months", default="2013-04", help="comma-separated YYYY-MM of official CSV snapshots to use for symbol mapping and verification")
    a = ap.parse_args()
    out = Path(f"reports/membership_{a.index}")
    out.mkdir(parents=True, exist_ok=True)
    sess = nse.make_session()
    md = [f"# Point-in-time membership: {a.index}", ""]

    content, status = nse.fetch_bytes(LOG_URL, sess)
    if not content:
        md += [f"**The inclusion/exclusion log could not be downloaded (status {status}).** Point-in-time membership is UNAVAILABLE."]
        (out / "summary.md").write_text("\n".join(md), encoding="utf-8"); print("log download failed"); return
    sheets = pd.read_excel(io.BytesIO(content), sheet_name=None)
    if SHEETS[a.index] not in sheets:
        md += [f"Sheet '{SHEETS[a.index]}' not found; sheets: {list(sheets)[:20]}"]
        (out / "summary.md").write_text("\n".join(md), encoding="utf-8"); print("sheet missing"); return
    current, url = nse.fetch_constituents(a.index, sess)
    if current.empty:
        md += ["Today's official constituent list could not be downloaded."]
        (out / "summary.md").write_text("\n".join(md), encoding="utf-8"); print("current list missing"); return

    snaps, notes = [], []
    for ym in [m.strip() for m in a.snapshot_months.split(",") if m.strip()]:
        p = pd.Period(ym, freq="M")
        zc = None
        for pat in PATS:
            zc, _ = nse.fetch_bytes(pat.format(Mon=p.to_timestamp().strftime("%b"), mon=p.to_timestamp().strftime("%b").lower(), Y=p.year, yy=str(p.year)[2:]), sess)
            if zc:
                break
        if not zc:
            notes.append(f"{ym}: archive not downloadable"); continue
        frames = snapshot_frames_from_zip(zc, a.index)
        if not frames:
            notes.append(f"{ym}: archive downloaded but no CSV/Excel file for {a.index} inside (PDF-only?)"); continue
        fn, df = frames[0]
        notes.append(f"{ym}: used {fn} ({len(df)} rows; columns {list(df.columns)[:6]})")
        snaps.append((p.to_timestamp() + pd.Timedelta(days=14), df))

    aliases, manual = {}, None
    if Path("data/name_aliases.csv").exists():
        al = pd.read_csv("data/name_aliases.csv")
        aliases = {norm_name(o): norm_name(c) for o, c in zip(al["old_name"], al["canonical_name"])}
    if Path("data/manual_symbols.csv").exists():
        manual = pd.read_csv("data/manual_symbols.csv")
    files = {}
    for key, fn in official_names.FILES.items():
        files[key], status = nse.fetch_bytes(official_names.BASE + fn, sess)
        notes.append(f"{fn}: {'downloaded' if files[key] else f'NOT downloaded (status {status})'}")
    changes = official_names.parse_symbol_changes(files["symbol_changes"]) if files["symbol_changes"] else []
    official = official_names.official_pairs(files["listed"], files["symbol_changes"], files["name_changes"])
    res = build_from_log(a.index, sheets[SHEETS[a.index]], current, snaps, aliases, manual, anchor=snaps[0] if snaps else None,
                         official=official, rename=lambda s, d: official_names.latest_symbol(s, changes, d))
    rep, m = res["report"], res["membership"]
    Path("data").mkdir(exist_ok=True)
    save_membership_csv(m, f"data/membership_{a.index}.csv")
    res["unresolved"].to_csv(out / "unresolved_names.csv", index=False)
    res["official_matches"].to_csv(out / "official_matches.csv", index=False)
    res["alias_candidates"].to_csv(out / "alias_candidates.csv", index=False)

    pc = rep["present_vs_current"]
    if rep["anchored"]:
        exp = EXPECTED_SIZE[a.index]
        md += [f"**Anchored replay:** started from the official snapshot of {rep['anchor_date']} (with symbols) and applied only later log events. "
               f"Membership is valid from {rep['anchor_date']} to {rep['valid_until']} (the log ends there); later dates are UNKNOWN and excluded from research.",
               f"Size check: expected {exp} members; the replayed index had {rep['name_size_last']} names at the end (min {rep['size_min']}, max {rep['size_max']} symbols resolved per period). "
               "A large drift means exclusions under renamed companies were missed.", ""]
    md += [f"Names mapped using NSE's listed-company and change files (exact name match only): {rep['from_official']} (see official_matches.csv); {len(official)} usable names in those files; {len(changes)} symbol changes read.", ""]
    md += [f"Log events: {rep['events']} from {rep['first_event']} to {rep['last_event']}; {rep['periods']} membership periods.", "",
           "## Check 1: does replaying the log reproduce TODAY's official list?",
           f"Replayed present: {pc['a']} names; official list: {pc['b']}; in common: {pc['common']} (precision {pc['precision']:.1%}, recall {pc['recall']:.1%}, Jaccard {pc['jaccard']:.1%}).",
           f"In the log's final state but not in today's list ({len(rep['only_in_log'])} shown): {', '.join(rep['only_in_log'][:40]) or 'none'}",
           f"In today's list but not in the log's final state: {', '.join(rep['only_in_current'][:40]) or 'none'}", "",
           "Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.", "",
           "## Check 2: does the replay match an official snapshot?", ""]
    md += verification_lines(rep)
    md += ["", "Snapshot files: " + "; ".join(notes), "",
           f"## Names that could not be mapped to a trading symbol: {rep['unresolved_names']}", "",
           "These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:", ""]
    top = res["unresolved"].head(40)
    md += ["| name | member-days since 2009 |", "|---|---|"] + [f"| {r.name} | {r.member_days_since_2009} |" for r in top.itertuples()]
    md += ["", "Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed)."]
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:56]))


if __name__ == "__main__":
    main()
