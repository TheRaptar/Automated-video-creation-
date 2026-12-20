"""Pure helpers for a small, non-survivor-selected historical feasibility audit."""
from __future__ import annotations

import numpy as np
import pandas as pd


def select_cohort(frame: pd.DataFrame, n: int = 20) -> list[str]:
    """Half highest turnover; remaining names spread evenly through the other ranks.

    Rank on one pre-2006 session only, not on survival or future prices. EQ only.
    """
    z = frame.copy()
    z["SYMBOL"] = z["SYMBOL"].astype(str).str.strip()
    z = z[z["SERIES"].astype(str).str.strip().eq("EQ")]
    z["TOTTRDVAL"] = pd.to_numeric(z["TOTTRDVAL"], errors="coerce")
    z = z[np.isfinite(z["TOTTRDVAL"]) & (z["TOTTRDVAL"] > 0)]
    ranked = z.groupby("SYMBOL")["TOTTRDVAL"].sum().reset_index().sort_values(
        ["TOTTRDVAL", "SYMBOL"], ascending=[False, True])["SYMBOL"].tolist()
    if len(ranked) < n or n < 2:
        raise ValueError("insufficient eligible symbols for cohort")
    half = n // 2
    rest = ranked[half:]
    return ranked[:half] + [rest[i] for i in np.linspace(0, len(rest) - 1, n - half, dtype=int)]


def symbol_at(initial: str, seed, when, changes: list) -> str:
    """Use only official changes after the seed and on/before requested date."""
    s, since = initial, pd.Timestamp(seed)
    for day, old, new, _ in changes:
        if since < day <= pd.Timestamp(when) and old == s:
            s, since = new, day
    return s


def match_splits(a: pd.DataFrame, b: pd.DataFrame, *, days: int = 3, tol: float = 0.10) -> tuple[int, int]:
    """Number of one-to-one matching date/factor pairs and size of first list."""
    left = a.sort_values("date")
    right = b.sort_values("date").reset_index(drop=True)
    used = set()
    for x in left.itertuples():
        matches = [(abs((y.date - x.date).days), abs(y.factor / x.factor - 1), j)
                   for j, y in enumerate(right.itertuples())
                   if j not in used and abs((y.date - x.date).days) <= days
                   and abs(y.factor / x.factor - 1) < tol]
        if matches:
            used.add(min(matches)[2])
    return len(used), len(left)


def return_pairs(nse: pd.DataFrame, independent: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Compare overlapping consecutive-session returns with known split factors.

    NSE raw closes are adjusted only for official parsed events whose price gap
    supports the factor. Avoid comparing pairs across large sampling gaps.
    """
    data = nse.set_index("date")["CLOSE"].rename("nse").to_frame().join(
        independent.set_index("date")["close"].rename("other"), how="inner").sort_index()
    out = []
    for i in range(1, len(data)):
        prev, day = data.index[i - 1], data.index[i]
        if not 0 < (day - prev).days <= 4:
            continue
        before, now = data.iloc[i - 1], data.iloc[i]
        if not np.isfinite([before.nse, now.nse, before.other, now.other]).all() or min(before.nse, now.nse, before.other, now.other) <= 0:
            continue
        ratio = now.nse / before.nse
        factor = float(events.loc[(events["date"] > prev) & (events["date"] <= day), "factor"].prod())
        applied = factor != 1 and factor > 0 and abs(np.log(ratio / factor)) < abs(np.log(ratio))
        nr = ratio / (factor if applied else 1) - 1
        yr = now.other / before.other - 1
        out.append((prev, day, nr, yr, abs(nr - yr), factor, applied))
    return pd.DataFrame(out, columns=["previous_date", "date", "nse_return", "independent_return", "abs_difference", "event_factor", "applied"])
