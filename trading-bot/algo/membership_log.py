"""
Point-in-time membership from NSE's official inclusion/exclusion log (IndexInclExcl.xls: one sheet per index with
columns Index Name, Event Date, Scrip Name, Description). The log records company NAMES, so the pipeline is:

  log events -> replay forward from the index's inception -> sets of (normalised) names per period
  -> names resolved to trading symbols (current official list, older official snapshots, manual aliases) -> Membership

Honest accounting is built in: unresolved names (renamed or delisted companies we cannot map) are reported with the
member-days they represent, the replayed present is compared with today's official list, and an official snapshot
(April 2013 CSV) is used to measure the reconstruction's accuracy.
"""
from __future__ import annotations

import difflib
import re
from datetime import date, datetime

import pandas as pd

from .universe import Membership

DROP_TOKENS = {"ltd", "limited", "india", "pvt", "private"}


def norm_name(s) -> str:
    s = str(s).lower().replace("&", " and ")
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(t for t in s.split() if t not in DROP_TOKENS)


def _to_date(v):
    if isinstance(v, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(v)
    s = str(v).strip()
    d = pd.to_datetime(s, format="%d-%m-%Y", errors="coerce")
    return d if pd.notna(d) else pd.to_datetime(s, errors="coerce")


def parse_log_sheet(df: pd.DataFrame) -> pd.DataFrame:
    """-> columns date, name, norm, action (INCLUDE/EXCLUDE), sorted by date."""
    cols = {str(c).strip().lower(): c for c in df.columns}
    dcol = next(c for k, c in cols.items() if "date" in k)
    ncol = next(c for k, c in cols.items() if "scrip" in k or "name" in k and "index" not in k)
    acol = next(c for k, c in cols.items() if "descr" in k or "action" in k)
    out = pd.DataFrame({"date": [_to_date(v) for v in df[dcol]], "name": df[ncol].astype(str).str.strip()})
    desc = df[acol].astype(str).str.lower()
    out["action"] = ["INCLUDE" if "inclus" in d else "EXCLUDE" if "exclus" in d else None for d in desc]
    out["norm"] = out["name"].map(norm_name)
    return out.dropna(subset=["date", "action"]).sort_values("date", kind="stable").reset_index(drop=True)


def apply_aliases(events: pd.DataFrame, aliases: dict) -> pd.DataFrame:
    """aliases: {normalised old name: normalised canonical name}"""
    ev = events.copy()
    ev["norm"] = ev["norm"].map(lambda n: aliases.get(n, n))
    return ev


def forward_intervals(events: pd.DataFrame, start_state=frozenset(), start_date=None) -> list:
    """Replay the log: [(date, frozenset of normalised names)]; exclusions are applied before inclusions per date.
    With start_state/start_date the replay is ANCHORED at a known official snapshot instead of starting from an empty index."""
    state, out = set(start_state), ([(pd.Timestamp(start_date), frozenset(start_state))] if start_date is not None else [])
    for d, g in events.groupby("date", sort=True):
        for r in g[g.action == "EXCLUDE"].itertuples():
            state.discard(r.norm)
        for r in g[g.action == "INCLUDE"].itertuples():
            state.add(r.norm)
        out.append((pd.Timestamp(d), frozenset(state)))
    return out


def backward_intervals(events: pd.DataFrame, anchor_state, anchor_date, floor) -> list:
    """
    Walk back from a known snapshot, undoing log events dated on or before it: an inclusion is removed, an exclusion put back.
    Returns [(date, frozenset)] ascending, the first starting at `floor`. Names that changed after an event make this drift,
    so index sizes must be checked.
    """
    anchor_date, floor, state = pd.Timestamp(anchor_date), pd.Timestamp(floor), set(anchor_state)
    out = []
    ev = events[(events["date"] <= anchor_date) & (events["date"] > floor)]
    for d, g in sorted(ev.groupby("date"), key=lambda kv: kv[0], reverse=True):
        out.append((pd.Timestamp(d), frozenset(state)))                     # the state AFTER this date's events
        for r in g[g.action == "INCLUDE"].itertuples():
            state.discard(r.norm)
        for r in g[g.action == "EXCLUDE"].itertuples():
            state.add(r.norm)
    out.append((floor, frozenset(state)))
    return sorted(out, key=lambda x: x[0])


def members_on(intervals: list, d) -> frozenset:
    d, cur = pd.Timestamp(d), frozenset()
    for start, s in intervals:
        if start <= d:
            cur = s
        else:
            break
    return cur


def compare_sets(a: set, b: set) -> dict:
    inter = len(a & b)
    return {"a": len(a), "b": len(b), "common": inter, "only_a": sorted(a - b), "only_b": sorted(b - a),
            "precision": inter / len(a) if a else float("nan"), "recall": inter / len(b) if b else float("nan"),
            "jaccard": inter / len(a | b) if (a | b) else float("nan")}


def alias_candidates(only_log: list, only_current: list, cutoff: float = 0.75) -> pd.DataFrame:
    """Suggest renames (log name -> current name) by string similarity. SUGGESTIONS ONLY: confirm before using."""
    rows = []
    for n in only_log:
        best, best_s = None, 0.0
        for c in only_current:
            s = difflib.SequenceMatcher(None, n, c).ratio()
            nf, cf = n.split()[:1], c.split()[:1]
            if nf and nf == cf and len(nf[0]) >= 4:          # same leading word, e.g. "infosys technologies" -> "infosys"
                s = max(s, 0.8)
            if s > best_s:
                best, best_s = c, s
        if best is not None and best_s >= cutoff:
            rows.append({"log_name": n, "current_name": best, "similarity": round(best_s, 3)})
    return pd.DataFrame(rows, columns=["log_name", "current_name", "similarity"])


class NameResolver:
    """Priority: manual symbols > current official list > older official snapshots > NSE listed / change files."""

    def __init__(self):
        self.map: dict = {}
        self.source: dict = {}

    def add(self, pairs, source: str, override: bool = False):
        for name, sym in pairs:
            k = norm_name(name)
            if k and sym and (override or k not in self.map):
                self.map[k] = str(sym).strip().upper()
                self.source[k] = source

    def resolve(self, norm: str):
        return self.map.get(norm)


def snapshot_pairs(df: pd.DataFrame):
    cols = {str(c).strip().lower(): c for c in df.columns}
    ncol = next((c for k, c in cols.items() if "company name" in k or "security name" in k or k == "name"), None)
    scol = next((c for k, c in cols.items() if "symbol" in k), None)
    if scol is None:
        return []
    if ncol is None:
        return []
    return [(n, s) for n, s in zip(df[ncol], df[scol]) if isinstance(n, str) and isinstance(s, str)]


def build_from_log(index: str, sheet: pd.DataFrame, current: pd.DataFrame, snapshots: list | None = None,
                   aliases: dict | None = None, manual_symbols: pd.DataFrame | None = None, verify_date="2013-04-15", anchor=None,
                   official: list | None = None, rename=None, back_to=None):
    """
    sheet: the raw inclusion/exclusion sheet; current: today's official list (Company Name, Symbol);
    snapshots: [(date, DataFrame)] older official CSV snapshots (used for symbol mapping and for verification).
    Returns dict(membership, report, unresolved, alias_candidates).
    """
    events = apply_aliases(parse_log_sheet(sheet), aliases or {})
    if anchor is not None:                                   # (date, snapshot DataFrame): start from an official snapshot
        a_date, a_df = pd.Timestamp(anchor[0]), anchor[1]
        a_state = frozenset(norm_name(n) for n, _ in snapshot_pairs(a_df))
        intervals = forward_intervals(events[events["date"] > a_date], a_state, a_date)
        back_checks = {}
        if back_to is not None:
            back = backward_intervals(events, a_state, a_date, back_to)
            intervals = [iv for iv in back if iv[0] < a_date] + intervals
            inception = forward_intervals(events)                        # the old way: replay from the start of the log
            back_checks["inception_vs_snapshot"] = {k: v for k, v in compare_sets(set(members_on(inception, a_date)), set(a_state)).items()
                                                    if k in ("a", "b", "common", "precision", "recall", "jaccard")}
            probe = pd.Timestamp(back_to) + pd.Timedelta(days=365)
            back_checks["backward_vs_inception"] = {"date": str(probe.date()), **{k: v for k, v in compare_sets(
                set(members_on(back, probe)), set(members_on(inception, probe))).items() if k in ("a", "b", "common", "jaccard")}}
    else:
        intervals = forward_intervals(events)
    cur_pairs = list(zip(current["Company Name"], current["Symbol"]))
    cur_norm = {norm_name(n) for n, _ in cur_pairs}
    res = NameResolver()
    if manual_symbols is not None and len(manual_symbols):
        res.add(zip(manual_symbols["name"], manual_symbols["symbol"]), "manual", override=True)
    res.add(cur_pairs, "current list")
    snap_sets = {}
    for d, sdf in (snapshots or []):
        pairs = snapshot_pairs(sdf)
        res.add([(n, rename(s, d)) for n, s in pairs] if rename else pairs, f"snapshot {pd.Timestamp(d).date()}")   # old files carry old symbols
        snap_sets[pd.Timestamp(d)] = {norm_name(n) for n, _ in pairs}

    res.add(official or [], "NSE files")                     # lowest priority: fills only names nothing above resolved

    final = set(intervals[-1][1]) if intervals else set()
    present = compare_sets(final, cur_norm)
    verify = {}
    for d, names in snap_sets.items():
        verify[str(d.date())] = compare_sets(set(members_on(intervals, verify_date if d.year == pd.Timestamp(verify_date).year else d)), names)

    sym_intervals, unresolved_days = [], {}
    for k, (start, names) in enumerate(intervals):
        end = intervals[k + 1][0] if k + 1 < len(intervals) else pd.Timestamp.today().normalize()
        syms = set()
        for n in names:
            s = res.resolve(n)
            if s:
                syms.add(s)
            elif end.year >= 2009:
                unresolved_days[n] = unresolved_days.get(n, 0) + max(0, (end - max(start, pd.Timestamp("2009-01-01"))).days)
        sym_intervals.append((start, frozenset(syms), "RECONSTRUCTED"))
    if anchor is None:                                       # today's official list overrides the last replayed state
        cur_syms = frozenset(str(s).strip().upper() for s in current["Symbol"])
        sym_intervals.append((pd.Timestamp.today().normalize(), cur_syms, "SNAPSHOT"))
    m = Membership(index, sym_intervals)
    if anchor is not None:
        m.valid_until = pd.Timestamp(events["date"].max())   # the log ends here: membership afterwards is UNKNOWN, not carried forward
    sizes = [len(s) for _, s, _ in sym_intervals]
    unresolved = pd.DataFrame(sorted(unresolved_days.items(), key=lambda kv: -kv[1]), columns=["name", "member_days_since_2009"])
    member_names = set().union(*(n for _, n in intervals)) if intervals else set()
    from_official = sorted((n, res.map[n]) for n in member_names if res.source.get(n) == "NSE files")
    report = {"from_official": len(from_official), "events": len(events), "first_event": str(events["date"].min().date()) if len(events) else "", "last_event": str(events["date"].max().date()) if len(events) else "",
              "periods": len(intervals), "present_vs_current": {k: present[k] for k in ("a", "b", "common", "precision", "recall", "jaccard")},
              "only_in_log": present["only_a"][:60], "only_in_current": present["only_b"][:60], "verification": {
                  k: {x: v[x] for x in ("a", "b", "common", "precision", "recall", "jaccard")} for k, v in verify.items()},
              "unresolved_names": len(unresolved_days), "anchored": anchor is not None, "back_checks": back_checks if anchor is not None else {},
              "anchor_date": str(pd.Timestamp(anchor[0]).date()) if anchor is not None else "",
              "valid_until": str(m.valid_until.date()) if m.valid_until is not None else "", "size_min": min(sizes), "size_max": max(sizes),
              "size_last_resolved": sizes[-1] if sizes else 0, "name_size_last": len(intervals[-1][1]) if intervals else 0}
    return {"name_intervals": intervals, "resolver": res, "membership": m, "report": report, "unresolved": unresolved, "official_matches": pd.DataFrame(from_official, columns=["name", "symbol"]),
            "alias_candidates": alias_candidates(present["only_a"], present["only_b"])}
