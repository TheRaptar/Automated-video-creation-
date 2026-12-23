"""Read-only controls for the existing equity-delivery paper accounts.

Each account has its own cash and positions. No broker, trade routing or strategy
generation. Only confirmed ledger events can release cash for the next basket.
"""
from __future__ import annotations

from collections import defaultdict
import math

import numpy as np
import pandas as pd

from .engine import Config
from .risk_gate import Limits, Market, Order, Portfolio, check_exposure
from .risk_limits import SECTOR_CAP, STOCK_CAP, STOCK_TOL


def require(ok, message):
    if not ok:
        raise ValueError(message)


def positive(value):
    value = float(value)
    require(math.isfinite(value) and value > 0, "invalid price, equity or quantity")
    return value


def quantity(value):
    require(not isinstance(value, (bool, np.bool_)) and positive(value).is_integer(),
            "quantity must be a whole number")
    return int(value)


def match_money(expected, actual, label):
    require(math.isclose(expected, float(actual), abs_tol=.01, rel_tol=0), f"{label} mismatch")


def account_state(equity, trades, positions, cfg: Config):
    """Rebuild cash from fills and charges. Paper has no cash interest or taxes."""
    require(not equity.empty and equity.index.is_unique and equity.index.is_monotonic_increasing
            and not equity.index.hasnans and np.isfinite(equity).all() and (equity > 0).all(),
            "invalid equity series")
    require(cfg.cash_yield == 0 and cfg.cash_returns is None, "unsupported cash yield")
    match_money(cfg.capital, equity.iloc[0], "starting capital")
    cash, marked, fees = cfg.capital, 0., 0.
    held, basis, seen = {}, {}, set()
    fills = defaultdict(dict)
    lifetimes = defaultdict(list)
    breaches = []

    def add_fill(day, side, symbol, qty):
        key = (side, symbol)
        require(key not in fills[day], "duplicate paper fill")
        fills[day][key] = qty

    for closed, frame in ((True, trades), (False, positions)):
        for row in frame.itertuples(index=False):
            symbol = row.symbol
            require(isinstance(symbol, str) and symbol.strip() == symbol and symbol, "bad symbol")
            entry = pd.Timestamp(row.entry_date)
            require(entry in equity.index and entry > equity.index[0], "invalid entry date")
            require((entry, symbol) not in seen, "duplicate entry")
            seen.add((entry, symbol))
            qty, price = quantity(row.shares), positive(row.entry_price)
            cost = qty * price
            buy_fee = cfg.costs.charges("BUY", cost)
            previous = equity.iloc[equity.index.get_loc(entry) - 1]
            if cost > (STOCK_CAP + STOCK_TOL) * previous:
                breaches.append(f"{entry.date()} {symbol} exceeds purchase cap")
            add_fill(entry, "BUY", symbol, qty)
            cash -= cost + buy_fee
            fees += buy_fee
            if closed:
                end = pd.Timestamp(row.exit_date)
                require(end in equity.index and end >= entry, "invalid exit date")
                proceeds = qty * positive(row.exit_price)
                sell_fee = cfg.costs.charges("SELL", proceeds)
                match_money(proceeds - cost, row.gross_pnl, "gross profit")
                match_money(buy_fee + sell_fee, row.costs, "fees")
                match_money(proceeds - cost - buy_fee - sell_fee, row.net_pnl, "net profit")
                cash += proceeds - sell_fee
                fees += sell_fee
                require(row.reason in {"signal", "time stop", "sector risk", "stop", "delisted"}, "unknown exit")
                if row.reason in {"signal", "time stop", "sector risk"}:
                    add_fill(end, "SELL", symbol, qty)
                else:
                    breaches.append(f"{end.date()} {symbol} {row.reason} needs separate exit review")
            else:
                require(symbol not in held, "duplicate holding")
                end = equity.index[-1] + pd.Timedelta(days=1)
                held[symbol], basis[symbol] = qty, cost
                value = qty * positive(row.last_price)
                marked += value
                match_money(value - cost, row.unrealised_pnl, "unrealised profit")
            lifetimes[symbol].append((entry, end))
    for spans in lifetimes.values():
        spans.sort()
        require(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), "overlapping holdings")
    require(cash >= -.01 and len(held) <= cfg.max_positions, "invalid closing portfolio")
    match_money(cash + marked, equity.iloc[-1], "closing equity")
    pf = Portfolio(float(equity.iloc[-1]), cash, float(equity.iloc[max(0, len(equity)-2)]), held)
    return pf, basis, fees, fills, breaches


def orders_for(frame, day):
    require(set(("side", "symbol", "est_price", "est_shares", "for_session_after")) <= set(frame),
            "missing order fields")
    out = {}
    for row in frame.itertuples(index=False):
        require(row.side in ("BUY", "SELL") and isinstance(row.symbol, str)
                and row.symbol and row.symbol.strip() == row.symbol and row.symbol not in out,
                "duplicate or invalid order")
        require(str(row.for_session_after) == str(day.date()), "wrong decision session")
        # The existing runner can emit zero-size estimates. They are never actionable.
        qty = 0 if row.est_shares == 0 else quantity(row.est_shares)
        out[row.symbol] = Order(row.symbol, row.side, qty, positive(row.est_price))
    return list(out.values())


def reconcile(orders, fills):
    """Compare keys and exit sizes. Buy estimates can change at the next open."""
    intents = {(o.side, o.symbol): o.qty for o in orders if o.qty > 0}
    missing = sorted(set(intents) - set(fills))
    extra = sorted(set(fills) - set(intents))
    drift = sorted(k for k in intents.keys() & fills.keys() if intents[k] != fills[k])
    # Even normal opening-price variation needs a defined tracking band for credit.
    return {"unfilled": missing, "unexpected": extra, "quantity_drift": drift,
            "exact_nonempty": bool(intents) and not (missing or extra or drift)
                              and len(intents) == len(orders)}


def market_observation(frame, sessions):
    """Same-date mark and 20-session turnover proxy. Missing prices stay missing."""
    require(len(sessions) == 20 and sessions.is_unique and sessions.is_monotonic_increasing
            and frame.index.is_unique and frame.index.is_monotonic_increasing, "invalid market history")
    x = frame.reindex(sessions)[["open", "high", "low", "close", "volume"]].astype(float)
    require(np.isfinite(x.values).all() and (x.values > 0).all()
            and (x.high >= x[["open", "close", "low"]].max(axis=1)).all()
            and (x.low <= x[["open", "close", "high"]].min(axis=1)).all(), "invalid market bar")
    return Market(float(x.close.iloc[-1]), positive((x.close * x.volume).mean()), float(x.open.iloc[-1]))


def review_basket(orders, pf, basis, sectors, quotes, cfg: Config, *, freeze=False):
    """Conservative close preview. No sell proceeds or capacity released before a fill."""
    lim = Limits(max_positions=cfg.max_positions, max_position_pct=STOCK_CAP,
                 cash_buffer_pct=cfg.cash_buffer, max_order_adv_pct=cfg.max_adv_pct,
                 min_adv_value=cfg.min_adv, allowed_symbols=frozenset(sectors))
    used, issues = defaultdict(float), []
    for symbol, amount in basis.items():
        sector = sectors.get(symbol)
        if not sector:
            issues.append(f"{symbol} sector unknown")
        else:
            used[sector] += amount
    sector_weights = {k: v / pf.equity for k, v in used.items()}
    for sector, amount in used.items():
        if amount > SECTOR_CAP * pf.equity:
            issues.append(f"{sector} {amount / pf.equity:.2%} above sector cap")
    for symbol in pf.positions:
        if symbol not in quotes:
            issues.append(f"{symbol} missing holding quote")
    projected = Portfolio(pf.equity, pf.cash, pf.day_start_equity, dict(pf.positions), pf.orders_today)
    rows = []
    for order in orders:
        symbol = order.symbol
        sector, quote = sectors.get(symbol), quotes.get(symbol)
        buy = order.side == "BUY"
        price = order.price * (1 + (1 if buy else -1) * cfg.slippage_bps / 1e4)
        value = price * order.qty
        fee = cfg.costs.charges(order.side, value) if order.qty else 0.
        reasons = []
        if not quote:
            reasons.append("missing verified session/turnover")
        else:
            if abs(quote.last_price - order.price) > .01:
                reasons.append("decision close differs from observed mark")
            if value > cfg.max_adv_pct * quote.adv_value:
                reasons.append("participation above limit")
            check = check_exposure(Order(symbol, order.side, order.qty, price),
                                   projected, quote, lim, freeze and buy)
            reasons.extend(check.reasons)
        if buy:
            if issues or freeze:
                reasons.append("new exposure suspended")
            if not sector or used[sector] + value > SECTOR_CAP * pf.equity:
                reasons.append("unknown sector or sector cap exceeded")
            if value + fee + cfg.cash_buffer * pf.equity > projected.cash:
                reasons.append("insufficient uncommitted cash after charges")
        if not reasons:
            projected.orders_today += 1
            if buy:
                projected.cash -= value + fee
                projected.positions[symbol] = projected.positions.get(symbol, 0) + order.qty
                used[sector] += value
        rows.append(dict(symbol=symbol, side=order.side, qty=order.qty, estimated_fee=fee,
                         disposition="HOLD" if reasons else "REVIEW_ONLY", reasons=reasons))
    return dict(issues=issues, orders=rows, remaining_cash=projected.cash, sector_weights=sector_weights,
                held_for_review=sum(r["disposition"] == "HOLD" for r in rows))


def sector_status(positions, sectors, equity):
    """Any unclassified holding or excess on either basis fails the current sector check."""
    cost, marked = defaultdict(float), defaultdict(float)
    unknown = []
    for row in positions.itertuples():
        sector = sectors.get(row.symbol)
        if not sector or sector.strip().lower() in {"nan", "unknown", "none"}:
            unknown.append(row.symbol)
            continue
        cost[sector] += row.entry_price * row.shares / equity
        marked[sector] += row.last_price * row.shares / equity
    excess = sorted(s for s in cost if max(cost[s], marked[s]) > SECTOR_CAP)
    return dict(cost=dict(cost), marked=dict(marked), unknown=unknown, excess=excess,
                status="FAIL" if unknown or excess else "PASS")


def verify_execution(path, day, following, commit, frozen, actual, prices, quotes, cfg, current):
    """Strict next-session proof. Compare actual ledger prices to the captured open plus slippage."""
    import hashlib
    import json
    if not path.is_file():
        return "MISSING_PROOF"
    proof = json.loads(path.read_text())
    if (proof["session"] != str(following.date()) or proof["decision"] != str(day.date())
            or proof["commit"] != commit or
            proof["sha256"] != hashlib.sha256(frozen.read_bytes()).hexdigest()):
        return "WRONG_EVIDENCE"
    for key in actual:
        side, sym = key
        raw = positive(proof["prices"][sym]["open"])
        expected = raw * (1 + (1 if side == "BUY" else -1) * cfg.slippage_bps / 1e4)
        if key not in prices or abs(prices[key] - expected) > .005:
            return "PRICE_MISMATCH"
        if current:
            q = quotes.get(sym)
            if not q or q.open_price is None or not math.isfinite(q.open_price):
                return "UNVERIFIED_OPEN"
            if abs(q.open_price - raw) > .005:
                return "OPEN_MISMATCH"
    return "PASS" if actual else "NO_TRADES"
