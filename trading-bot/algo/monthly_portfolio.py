"""Long-only monthly research simulator: close signals, following-open fills.

Adjusted price units may be fractional; this is a research model, not broker fills.
Costs use the supplied existing DeliveryCosts-compatible model. Mixed-asset taxes
are NOT implemented: the tax figures are explicit sensitivity scenarios only.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from .costs import DeliveryCosts
from .tax import year_tax


@dataclass
class PortfolioResult:
    equity: pd.Series
    cash: pd.Series
    units: pd.DataFrame
    trades: pd.DataFrame
    decisions: pd.DataFrame
    liquidation_value: float
    equity_tax_sensitivity: float
    all_short_tax_sensitivity: float


def volatility_weights(history: pd.DataFrame, risk_assets, reserve: str,
                       lookback: int = 60, target_vol: float = 0.10) -> pd.Series:
    """Draft Q1 rule: inverse vol within risk assets; cap risky exposure at 100%.

    Risky sleeve volatility uses its trailing sample covariance (252 sessions/year).
    Residual goes to reserve; reserve risk is not included in the 10% target.
    No leverage. No fallback to past or future prices if the sample is insufficient.
    """
    risk_assets = list(risk_assets)
    if lookback < 2 or not math.isfinite(target_vol) or not 0 < target_vol or reserve in risk_assets:
        raise ValueError("invalid volatility parameters")
    if not risk_assets or len(set(risk_assets)) != len(risk_assets):
        raise ValueError("invalid risky assets")
    r = history[risk_assets].pct_change(fill_method=None).tail(lookback)
    if len(r) != lookback or not np.isfinite(r.to_numpy()).all():
        raise ValueError("insufficient complete returns for volatility target")
    cov = r.cov().to_numpy() * 252
    vol = np.sqrt(np.diag(cov))
    if not np.isfinite(vol).all() or (vol <= 0).any():
        raise ValueError("undefined or zero realised volatility")
    w = 1 / vol
    w /= w.sum()
    sigma = math.sqrt(max(float(w @ cov @ w), 0.0))
    scale = min(1.0, target_vol / sigma) if sigma > 0 else 1.0
    return pd.Series(dict(zip(risk_assets, w * scale)) | {reserve: 1 - scale}, dtype=float)


def simulate_monthly(opens: pd.DataFrame, closes: pd.DataFrame, targeter,
                     *, start=None, warmup: int = 61, capital: float = 1_000_000,
                     band: float = 0.005, slippage: float = 0.0005,
                     costs=None) -> PortfolioResult:
    """Targeter receives only closes through the decision date, never the fill date.

    Month boundaries use the supplied trading-session calendar. A signal at the last
    observed close of a month is eligible at the following observed open. Start is
    the first allowed decision date (prior rows are warmup). No forward filling.
    Sells first, then proportional buys constrained by available cash. FIFO lots
    support accounting sensitivities; tax is NOT debited from trading capital.
    """
    if not opens.index.equals(closes.index) or not opens.columns.equals(closes.columns):
        raise ValueError("open and close panels must align exactly")
    if not isinstance(closes.index, pd.DatetimeIndex) or not closes.index.is_monotonic_increasing or not closes.index.is_unique or closes.index.hasnans:
        raise ValueError("dates must be unique and increasing")
    if closes.columns.has_duplicates or not len(closes.columns) or not len(closes):
        raise ValueError("empty or duplicate assets")
    for panel in (opens, closes):
        a = panel.to_numpy(float)
        if not np.isfinite(a).all() or (a <= 0).any():
            raise ValueError("all open and close prices must be positive and finite")
    if not (math.isfinite(capital) and capital > 0 and 0 <= band < 1 and 0 <= slippage < 1 and warmup >= 1):
        raise ValueError("invalid simulation settings")
    costs = costs if costs is not None else DeliveryCosts()
    dates, assets = closes.index, list(closes.columns)
    start = pd.Timestamp(start) if start is not None else dates[0]
    if not (dates >= start).any():
        raise ValueError("start after data")
    cash = float(capital)
    units = pd.Series(0.0, index=assets)
    lots = {s: [] for s in assets}
    marks, cash_path, holdings, trades, decisions, gains = [], [], [], [], [], []
    pending = None

    def charge(side, value):
        c = float(costs.charges(side, value))
        if not math.isfinite(c) or c < 0:
            raise ValueError("invalid transaction charge")
        return c

    def sell(s, qty, px, day, record=True):
        nonlocal cash
        qty = min(qty, units[s])
        if qty <= 1e-10:
            return
        fill = float(px) * (1 - slippage)
        value = qty * fill
        fee = charge("SELL", value)
        if value <= fee:
            return  # cannot sell tiny positions for negative proceeds
        proceeds = value - fee
        left = qty
        while left > 1e-9 and lots[s]:
            bought, available, basis = lots[s][0]
            n = min(left, available)
            gains.append((day, (day - bought).days, proceeds * n / qty - basis * n / available))
            if available - n <= 1e-9:
                lots[s].pop(0)
            else:
                lots[s][0] = (bought, available - n, basis * (available - n) / available)
            left -= n
        cash += proceeds
        units[s] -= qty
        if record:
            trades.append((day, s, "SELL", qty, fill, fee))

    for i, day in enumerate(dates):
        if day < start:
            continue
        op, cl = opens.iloc[i], closes.iloc[i]
        if pending is not None:
            w = pending
            wealth = float(cash + (units * op).sum())
            desired = w * wealth / op
            for s in assets:
                sell(s, float(units[s] - desired[s]), op[s], day)
            need = (desired - units).clip(lower=0)
            def buy_cost(scale):
                total = 0.0
                for s in assets:
                    q = float(need[s] * scale)
                    if q > 1e-10:
                        v = q * float(op[s]) * (1 + slippage)
                        total += v + charge("BUY", v)
                return total
            lo, hi = 0.0, 1.0
            if buy_cost(hi) <= cash:
                lo = hi
            else:
                for _ in range(60):
                    mid = (lo + hi) / 2
                    if buy_cost(mid) <= cash:
                        lo = mid
                    else:
                        hi = mid
            for s in assets:
                q = float(need[s] * lo)
                if q <= 1e-10:
                    continue
                fill = float(op[s]) * (1 + slippage)
                value = q * fill
                fee = charge("BUY", value)
                cash -= value + fee
                units[s] += q
                lots[s].append((day, q, value + fee))
                trades.append((day, s, "BUY", q, fill, fee))
            if cash < -1e-6:
                raise RuntimeError("cash went negative")
            cash = max(cash, 0.0)
            pending = None
        wealth = float(cash + (units * cl).sum())
        marks.append((day, wealth))
        cash_path.append(cash)
        holdings.append(units.copy())
        if i + 1 < len(dates) and day.to_period("M") != dates[i + 1].to_period("M") and i + 1 >= warmup:
            w = pd.Series(targeter(closes.iloc[:i + 1].copy()), dtype=float)
            if not w.index.is_unique or set(w.index) != set(assets):
                raise ValueError("target weights must label all assets exactly once")
            w = w.reindex(assets)
            if not np.isfinite(w).all() or (w < 0).any() or w.sum() > 1 + 1e-10:
                raise ValueError("targets must be nonnegative and sum to at most one")
            current = units * cl / wealth
            drift = max(float((w - current).abs().max()), abs(float(1 - w.sum() - cash / wealth)))
            rebalance = drift >= band and drift > 1e-12
            for s in assets:
                decisions.append((day, dates[i + 1], s, float(w[s]), rebalance))
            if rebalance:
                pending = w
    idx, values = zip(*marks)
    equity = pd.Series(values, index=pd.DatetimeIndex(idx), name="equity")
    held = pd.DataFrame(holdings, index=equity.index, columns=assets)
    # Hypothetical terminal liquidation for tax sensitivities, separate from daily marks/trades.
    for s in assets:
        sell(s, float(units[s]), closes.iloc[-1][s], dates[-1], record=False)
    if (units > 1e-9).any():
        raise ValueError("terminal liquidation cannot cover charges; sensitivity unavailable")
    grouped = {}
    for day, days, pnl in gains:
        fy = day.year + int(day.month >= 4)
        g = grouped.setdefault(fy, [0.0, 0.0])
        g[int(days > 365)] += pnl
    normal = sum(year_tax(*g) for g in grouped.values())
    all_short = sum(year_tax(*g, all_short=True) for g in grouped.values())
    return PortfolioResult(equity, pd.Series(cash_path, index=equity.index, name="cash"), held,
                           pd.DataFrame(trades, columns=["date", "asset", "side", "units", "fill", "charges"]),
                           pd.DataFrame(decisions, columns=["signal_date", "fill_date", "asset", "weight", "rebalance"]),
                           cash, cash - normal, cash - all_short)
