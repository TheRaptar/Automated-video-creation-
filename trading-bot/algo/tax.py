"""Indian capital-gains tax on listed equity for gate 4 (rates confirmed Dec 2026; the owner should confirm with a chartered accountant).

Short-term (held up to 12 months): 20%. Long-term (held over 12 months): 12.5% on gains above Rs 1.25 lakh per financial year.
Losses: a short-term loss offsets short- and long-term gains; a long-term loss offsets long-term gains only. Losses are NOT carried forward
(conservative). Tax is paid at each financial-year end out of the account. Positions still open at the end are treated as sold on the last day.
Frequent trading can be treated as business income taxed at slab rates; that case is not modelled.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

STCG_RATE, LTCG_RATE, LTCG_EXEMPT = 0.20, 0.125, 125_000.0


def year_tax(short: float, long: float, all_short: bool = False) -> float:
    if all_short:
        short, long = short + long, 0.0
    if short < 0:
        long, short = long + short, 0.0
    long = max(long, 0.0)
    return STCG_RATE * max(short, 0.0) + LTCG_RATE * max(long - LTCG_EXEMPT, 0.0)


def _gains(res) -> pd.DataFrame:
    t = res.trades[["exit_date", "net_pnl", "days_held"]].copy() if len(res.trades) else pd.DataFrame(columns=["exit_date", "net_pnl", "days_held"])
    if len(res.open_positions):
        o = res.open_positions
        t = pd.concat([t, pd.DataFrame({"exit_date": res.equity.index[-1], "net_pnl": o["unrealised_pnl"].to_numpy(),
                                        "days_held": (res.equity.index[-1] - pd.to_datetime(o["entry_date"])).dt.days.to_numpy()})])
    t["exit_date"] = pd.to_datetime(t["exit_date"])
    t["fy"] = t["exit_date"].dt.year + (t["exit_date"].dt.month >= 4).astype(int)       # year ending 31 March
    return t


def after_tax_equity(res, all_short: bool = False) -> pd.Series:
    """Equity after paying each year's tax at financial-year end; open positions are liquidated on the last day."""
    eq, g = res.equity, _gains(res)
    last = eq.index[-1]
    factor = pd.Series(1.0, index=eq.index)
    for fy, grp in g.groupby("fy"):
        short = grp.loc[grp["days_held"] <= 365, "net_pnl"].sum()
        long = grp.loc[grp["days_held"] > 365, "net_pnl"].sum()
        tax = year_tax(short, long, all_short)
        when = min(pd.Timestamp(year=int(fy), month=3, day=31), last)
        pos = eq.index.searchsorted(when, side="right") - 1
        if tax <= 0 or pos < 0:
            continue
        factor.iloc[pos:] *= max(1 - tax / eq.iloc[pos], 0.0)
    return eq * factor


def benchmark_after_tax_end(bench: pd.Series) -> pd.Series:
    """Buy and hold, sold on the last day: long-term tax on the whole gain, once."""
    gain = bench.iloc[-1] - bench.iloc[0]
    tax = year_tax(0.0, gain) if (bench.index[-1] - bench.index[0]).days > 365 else year_tax(gain, 0.0)
    out = bench.copy()
    out.iloc[-1] = bench.iloc[-1] - tax
    return out


def cagr_end(eq: pd.Series) -> float:
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    return float((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1)


def tax_gate(res, bench: pd.Series) -> tuple[bool, str]:
    real, pess = after_tax_equity(res), after_tax_equity(res, all_short=True)
    bt = benchmark_after_tax_end(bench.reindex(res.equity.index).ffill())
    s, sp, b = cagr_end(real), cagr_end(pess), cagr_end(bt)
    ok = s > b
    return ok, (f"after-tax CAGR {s:.1%} vs benchmark buy-and-hold after tax {b:.1%} (actual holding periods; need strategy ahead); "
                f"if every gain were taxed as short-term: {sp:.1%}")
