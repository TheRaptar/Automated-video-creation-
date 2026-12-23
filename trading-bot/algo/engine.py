"""
Daily backtest engine for a long-only, no-leverage delivery portfolio.

Timeline of one day t:  (1) sell orders from yesterday's signals fill at today's OPEN,
(2) buy orders fill at today's OPEN, (3) protective stops are checked against today's LOW,
(4) the portfolio is valued at the CLOSE, (5) new orders are decided from today's close for tomorrow's open.
Nothing can trade on information from the future.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .costs import DeliveryCosts
from .data import Panel
from .execution import impact_bps
from .indicators import atr as atr_fn
from .strategies import Strategy
from .risk_limits import SECTOR_CAP, STOCK_CAP


@dataclass
class Config:
    capital: float = 1_000_000.0
    max_positions: int = 10
    sectors: dict | None = None           # symbol -> sector, only used by strategies that cap positions per sector
    slippage_bps: float = 5.0             # each fill is this much worse than the quoted price
    stop_atr_mult: float | None = None    # None -> use the strategy's suggestion
    trailing_stop: bool | None = None
    use_stops: bool = True
    atr_period: int = 14
    min_adv: float = 5e7                  # skip stocks trading < Rs 5 crore/day (20-day average)
    max_adv_pct: float = 0.02             # never buy more than 2% of a day's traded value (Research Charter gate 6)
    cash_buffer: float = 0.02             # keep 2% of equity as cash
    cash_yield: float = 0.0               # constant annual yield on idle cash (legacy / fallback)
    cash_returns: pd.Series | None = None  # daily return on idle cash by date (preferred: official overnight-rate index)
    slippage_model: str = "flat"          # "flat" (slippage_bps) or "impact" (spread + sqrt-law market impact)
    impact_coeff: float = 0.8
    half_spread_bps: float = 3.0
    costs: DeliveryCosts = field(default_factory=DeliveryCosts)
    delist_after: int = 20                # held stock with no price for this many sessions is written off (0 = never)
    delist_loss: float = 0.30             # assumed loss against its last price; an assumption, not measured
    start: pd.Timestamp | None = None     # first day traded and measured; earlier rows only warm up the signals
    # Only the registered daily runner supplies an opening statement and frozen decisions.
    paper_state: dict | None = None


@dataclass
class Result:
    strategy: str
    params: dict
    config: Config
    equity: pd.Series
    exposure: pd.Series
    n_positions: pd.Series
    trades: pd.DataFrame
    open_positions: pd.DataFrame
    total_costs: float
    min_cash: float
    interest: float = 0.0
    blocked_symbols: tuple = ()
    next_orders: pd.DataFrame = field(default_factory=pd.DataFrame)   # orders decided at the last close, for the next open


def run_backtest(panel: Panel, strategy: Strategy, cfg: Config | None = None) -> Result:
    cfg = cfg or Config()
    mult = strategy.stop_atr_mult if cfg.stop_atr_mult is None else cfg.stop_atr_mult
    trailing = strategy.trailing_stop if cfg.trailing_stop is None else cfg.trailing_stop
    if not cfg.use_stops:
        mult = None

    dates, syms = panel.close.index, list(panel.close.columns)
    n_days = len(dates)
    sig = strategy.signals(panel)
    desired = sig.desired.reindex(index=dates, columns=syms).fillna(False).astype(bool).to_numpy()
    score = sig.score.reindex(index=dates, columns=syms).to_numpy(dtype=float)
    atr = atr_fn(panel.high, panel.low, panel.close, cfg.atr_period).to_numpy(dtype=float)
    adv = (panel.close * panel.volume).rolling(20, min_periods=20).mean().to_numpy(dtype=float)
    O, H, L, C = (panel.open.to_numpy(dtype=float), panel.high.to_numpy(dtype=float),
                  panel.low.to_numpy(dtype=float), panel.close.to_numpy(dtype=float))
    Cff = panel.close.ffill().to_numpy(dtype=float)
    slip = cfg.slippage_bps / 1e4
    sigma = panel.close.pct_change().rolling(20, min_periods=20).std().to_numpy(dtype=float)
    daily_y = (1 + cfg.cash_yield) ** (1 / 252) - 1 if cfg.cash_yield else 0.0
    cash_ret = cfg.cash_returns.reindex(dates).fillna(0.0).to_numpy(dtype=float) if cfg.cash_returns is not None else None
    total_interest = 0.0

    def slip_for(j: int, i: int, value: float) -> float:
        """Fractional slippage for an order of `value` rupees, using only yesterday's volume/volatility."""
        if cfg.slippage_model != "impact" or i == 0:
            return slip
        a, s = adv[i - 1, j], sigma[i - 1, j]
        if not (np.isfinite(a) and np.isfinite(s) and a > 0):
            return slip
        return impact_bps(value, a, s, cfg.impact_coeff, cfg.half_spread_bps) / 1e4

    cash, total_costs, min_cash = cfg.capital, 0.0, cfg.capital
    pos: dict[int, dict] = {}
    blocked: set[int] = set()
    max_hold = getattr(strategy, "max_hold_sessions", None)        # optional time stop (None for the registered RSI(2))
    max_sector = getattr(strategy, "max_per_sector", None)         # optional cap on positions per sector (None for the registered RSI(2))
    book = cfg.paper_state
    controlled = book is not None
    sec = [(cfg.sectors or {}).get(str(s).split(".")[0].upper()) for s in syms] if max_sector or controlled else None
    pending_sell: list[tuple[int, str]] = []
    pending_buy: list[tuple[int, float, float]] = []
    equity, exposure, npos, trades = [], [], [], []

    def sell(j: int, raw_price: float, i: int, reason: str):
        nonlocal cash, total_costs
        p = pos.pop(j)
        fill = raw_price * (1 - slip_for(j, i, p["shares"] * raw_price))
        value = p["shares"] * fill
        ch = cfg.costs.charges("SELL", value)
        cash += value - ch
        total_costs += ch
        gross = (fill - p["entry"]) * p["shares"]
        costs_paid = ch + p["buy_charges"]
        trades.append({
            "symbol": syms[j], "entry_date": p["entry_date"], "exit_date": dates[i], "shares": p["shares"],
            "entry_price": p["entry"], "exit_price": fill, "gross_pnl": gross, "costs": costs_paid,
            "net_pnl": gross - costs_paid, "return": (gross - costs_paid) / (p["entry"] * p["shares"]),
            "days_held": (dates[i] - p["entry_date"]).days, "reason": reason})

    first = int(dates.searchsorted(cfg.start)) if cfg.start is not None else 0
    ceiling = {}
    if controlled:
        if first != n_days - 1 or first < 20 or mult or cfg.slippage_model != "flat":
            raise ValueError("paper advance requires one session, warmup and registered fill model")
        cash = book["cash"]
        for row in book["positions"].itertuples():
            j = syms.index(row.symbol)
            if not sec[j] or not np.isfinite(O[first,j]) or O[first,j] <= 0 or not np.isfinite(C[first,j]) or C[first,j] <= 0:
                raise ValueError(f"missing classification or mark for {row.symbol}")
            entry = pd.Timestamp(row.entry_date)
            pos[j] = dict(shares=int(row.shares), entry=row.entry_price, entry_date=entry,
                          entry_idx=dates.get_loc(entry), stop=-np.inf,
                          buy_charges=cfg.costs.charges("BUY", row.entry_price * row.shares))
        blocked = {syms.index(sym) for sym in book["blocked"]}
        for row in book["orders"].itertuples():
            j = syms.index(row.symbol)
            if row.side == "SELL":
                if j not in pos or pos[j]["shares"] != row.est_shares:
                    raise ValueError("frozen exit differs from holdings")
                pending_sell.append((j, row.reason))
            elif row.est_shares > 0:
                ceiling[j] = int(row.est_shares)
                pending_buy.append((j, atr[first-1,j], adv[first-1,j]))

    def within_caps(marks, nav, extra=None):
        # Include all existing positions. A fall in NAV can lift another sector over its cap.
        costs, marked = {}, {}
        for k, p in pos.items():
            sector = sec[k]
            costs[sector] = costs.get(sector, 0.) + p["entry"] * p["shares"]
            marked[sector] = marked.get(sector, 0.) + marks[k] * p["shares"]
        if extra:
            k, shares, price = extra
            costs[sec[k]] = costs.get(sec[k], 0.) + shares * price
            marked[sec[k]] = marked.get(sec[k], 0.) + shares * marks[k]
        return all(max(costs[k], marked[k]) <= SECTOR_CAP * nav for k in costs)

    for i in range(first, n_days):
        o, l, c = O[i], L[i], C[i]
        if cash_ret is not None or daily_y:
            interest = cash * (cash_ret[i] if cash_ret is not None else daily_y)
            cash += interest
            total_interest += interest

        # (1) sells at the open
        for j, reason in pending_sell:
            if j in pos and np.isfinite(o[j]):
                sell(j, o[j], i, reason)
        pending_sell = []

        # (2) buys at the open
        if pending_buy:
            held = sum(p["shares"] * (o[j] if np.isfinite(o[j]) else Cff[i, j]) for j, p in pos.items())
            equity_open = cash + held
            target = equity_open / cfg.max_positions
            for j, atr_sig, adv_sig in pending_buy:
                if j in pos or len(pos) >= cfg.max_positions or not np.isfinite(o[j]):
                    continue
                if controlled and (not sec[j] or not np.isfinite(adv_sig) or adv_sig < cfg.min_adv
                                   or o[j] <= 0 or not np.isfinite(c[j]) or c[j] <= 0):
                    raise ValueError("missing classification, liquidity or price for a frozen purchase")
                if max_sector and sec[j] is not None and sum(1 for k in pos if sec[k] == sec[j]) >= max_sector:
                    continue
                fill = o[j] * (1 + slip_for(j, i, target))
                budget = min(target, cash - cfg.cash_buffer * equity_open,
                             adv_sig * cfg.max_adv_pct if np.isfinite(adv_sig) else np.inf)
                shares = int(budget / (fill * 1.0015)) if budget > 0 else 0   # 0.15% headroom for charges
                if controlled:
                    shares = min(shares, ceiling[j], int(STOCK_CAP * book["equity"] / fill))
                if shares < 1:
                    continue
                value = shares * fill
                ch = cfg.costs.charges("BUY", value)
                if value + ch > cash:
                    continue
                if controlled:
                    nav = cash + sum(p["shares"] * o[k] for k, p in pos.items())
                    after = nav - ch - shares * (fill - o[j])
                    if (nav <= .98 * book["equity"] or cash-value-ch < cfg.cash_buffer * after
                            or not within_caps(o, after, (j, shares, fill))):
                        continue
                cash -= value + ch
                total_costs += ch
                stop = fill - mult * atr_sig if (mult and np.isfinite(atr_sig)) else -np.inf
                pos[j] = {"shares": shares, "entry": fill, "entry_date": dates[i], "stop": stop, "buy_charges": ch, "entry_idx": i}
            pending_buy = []

        # (3) protective stops (gap-aware)
        if mult:
            for j in list(pos):
                if not np.isfinite(o[j]):
                    continue
                st = pos[j]["stop"]
                if o[j] <= st:
                    sell(j, o[j], i, "stop"); blocked.add(j)
                elif l[j] <= st:
                    sell(j, st, i, "stop"); blocked.add(j)

        # (3b) a stock that stopped trading cannot stay in the book at its last price
        if cfg.delist_after:
            for j in list(pos):
                pos[j]["missing"] = 0 if np.isfinite(c[j]) else pos[j].get("missing", 0) + 1
                if pos[j]["missing"] >= cfg.delist_after:
                    sell(j, Cff[i, j] * (1 - cfg.delist_loss), i, "delisted")

        # (4) value at the close, trail stops
        held_val = 0.0
        for j, p in pos.items():
            held_val += p["shares"] * Cff[i, j]
            if mult and trailing and np.isfinite(atr[i, j]):
                p["stop"] = max(p["stop"], Cff[i, j] - mult * atr[i, j])
        eq = cash + held_val
        equity.append(eq); exposure.append(held_val / eq if eq > 0 else 0.0); npos.append(len(pos))
        min_cash = min(min_cash, cash)

        # (5) decide tomorrow's orders from today's close
        if True:                       # also on the last day: those are the orders for the next session
            des = desired[i]
            sells = [(j, "signal") for j in pos if not des[j]]
            if max_hold:                                   # time stop: leave after max_hold sessions even if the signal still holds
                for j, p in pos.items():
                    if des[j] and i - p["entry_idx"] >= max_hold - 1:
                        sells.append((j, "time stop"))
                        blocked.add(j)                     # and do not re-enter until the signal resets
            if controlled and not within_caps(c, eq):
                # A close cannot be traded retroactively. Freeze additions and reduce at the next open.
                gone = {j for j, _ in sells}
                for sector in sorted({sec[j] for j in pos}):
                    group = [j for j in pos if sec[j] == sector and j not in gone]
                    while group and max(sum(pos[j]["shares"] * pos[j]["entry"] for j in group),
                                        sum(pos[j]["shares"] * c[j] for j in group)) > SECTOR_CAP * eq:
                        sells.append((group.pop(), "sector risk"))
            pending_sell = sells
            for j in list(blocked):
                if not des[j]:
                    blocked.discard(j)               # a stopped-out stock may re-enter only after its signal resets
            free = cfg.max_positions - (len(pos) - len(sells))
            pending_buy = []
            if controlled:
                # No prospective sale is funding or capacity until its fill is confirmed.
                free = cfg.max_positions - len(pos)
                if not within_caps(c, eq) or eq <= .98 * book["equity"]:
                    free = 0
            if free > 0:
                cand = [j for j in np.flatnonzero(des)
                        if j not in pos and j not in blocked and np.isfinite(c[j])
                        and (cfg.min_adv <= 0 or adv[i, j] >= cfg.min_adv)]
                if controlled:
                    cand = [j for j in cand if sec[j] and c[j] >= 50 and np.isfinite(adv[i,j])]
                cand.sort(key=lambda j: -(score[i, j] if np.isfinite(score[i, j]) else -np.inf))
                if max_sector:
                    counts: dict = {}
                    gone = {j for j, _ in sells}
                    for k in pos:
                        if k not in gone and sec[k] is not None:
                            counts[sec[k]] = counts.get(sec[k], 0) + 1
                    chosen = []
                    for j in cand:
                        if sec[j] is not None and counts.get(sec[j], 0) >= max_sector:
                            continue
                        chosen.append(j)
                        if sec[j] is not None:
                            counts[sec[j]] = counts.get(sec[j], 0) + 1
                        if len(chosen) >= free:
                            break
                    cand = chosen
                pending_buy = [(j, atr[i, j], adv[i, j]) for j in cand[:free]]

    orders = [{"side": "SELL", "symbol": syms[j], "reason": reason, "score": float("nan"), "est_price": Cff[-1, j], "est_shares": pos[j]["shares"]}
              for j, reason in pending_sell if j in pos]
    eq_last = equity[-1] if equity else cfg.capital
    cash_est = cash + sum(pos[j]["shares"] * Cff[-1, j] * (1 - slip) for j, _ in pending_sell if j in pos)   # the sells fill first, at the open
    if controlled:
        cash_est = cash
        reserved = {}
        for k, p in pos.items():
            cost, mark = reserved.get(sec[k], (0., 0.))
            reserved[sec[k]] = cost + p["shares"] * p["entry"], mark + p["shares"] * c[k]
        nav_est = eq_last
    for j, _atr, adv_sig in pending_buy:
        px = Cff[-1, j] * (1 + slip)
        budget = min(eq_last / cfg.max_positions, cash_est - cfg.cash_buffer * eq_last, adv_sig * cfg.max_adv_pct if np.isfinite(adv_sig) else np.inf)
        sh = int(budget / (px * 1.0015)) if budget > 0 and px > 0 else 0
        if controlled:
            value = sh * px
            charge = cfg.costs.charges("BUY", value)
            after = nav_est - charge - sh * (px - c[j])
            cost, mark = reserved.get(sec[j], (0., 0.))
            planned = {**reserved, sec[j]: (cost + value, mark + sh*c[j])}
            if (not sh or any(max(pair) > SECTOR_CAP * after for pair in planned.values())
                    or cash_est - value - charge < cfg.cash_buffer * eq_last):
                continue
            reserved, nav_est = planned, after
            cash_est -= charge
        cash_est -= sh * px
        orders.append({"side": "BUY", "symbol": syms[j], "reason": "signal", "score": float(score[-1, j]), "est_price": Cff[-1, j], "est_shares": sh})
    open_rows = [{"symbol": syms[j], "entry_date": p["entry_date"], "shares": p["shares"], "entry_price": p["entry"],
                  "last_price": Cff[-1, j], "unrealised_pnl": (Cff[-1, j] - p["entry"]) * p["shares"]}
                 for j, p in pos.items()]
    return Result(strategy.name, strategy.params(), cfg,
                  pd.Series(equity, index=dates[first:], name="equity"), pd.Series(exposure, index=dates[first:]),
                  pd.Series(npos, index=dates[first:]), pd.DataFrame(trades), pd.DataFrame(open_rows),
                  total_costs, min_cash, interest=total_interest, blocked_symbols=tuple(sorted(syms[j] for j in blocked)), next_orders=pd.DataFrame(orders, columns=["side", "symbol", "reason", "score", "est_price", "est_shares"]))
