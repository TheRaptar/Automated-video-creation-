"""End-to-end verification of the RSI(2) paper-trading engine on real prices.
Everything is recomputed here with a separate, deliberately plain implementation (own RSI, own signal state machine, own order/fill/cash
simulator, own Zerodha charges) and compared with what the engine produced. Writes reports/paper_verification/verification.md plus evidence CSVs."""
from __future__ import annotations

import argparse
import hashlib
import io
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from algo.data import build_panel
from algo.engine import Config, run_backtest
from run_paper import check_integrity, load_members, load_panel, load_registration, restated

# Zerodha equity delivery, zerodha.com/charges (checked 2026-12-19). Written out separately from algo/costs.py on purpose.
STT, NSE_TXN, SEBI, STAMP, GST, DP_BASE = 0.001, 0.0000297, 0.000001, 0.00015, 0.18, 13.0


def charges_ref(side: str, value: float) -> float:
    exch, sebi = value * NSE_TXN, value * SEBI
    total = value * STT + exch + sebi + GST * (exch + sebi)
    return total + (value * STAMP if side == "BUY" else DP_BASE * (1 + GST))


def rsi_ref(x: np.ndarray, n: int = 2) -> np.ndarray:
    """Wilder-style RSI by explicit recursion over a gap-free price series."""
    out = np.full(len(x), np.nan)
    a, au, ad, seen = 1.0 / n, 0.0, 0.0, 0
    for t in range(1, len(x)):
        d = x[t] - x[t - 1]
        up, dn = max(d, 0.0), max(-d, 0.0)
        au, ad = (up, dn) if seen == 0 else ((1 - a) * au + a * up, (1 - a) * ad + a * dn)
        seen += 1
        if seen >= n:
            out[t] = 100.0 if ad == 0 else 100.0 - 100.0 / (1.0 + au / ad)
    return out


def sma_ref(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        cs = np.cumsum(np.insert(x, 0, 0.0))
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def signals_ref(C: np.ndarray, bench: np.ndarray, entry=10.0, exit_=65.0, ma=200):
    """Returns (rsi, sma, desired) as arrays shaped like C, using only plain loops over the state machine."""
    T, S = C.shape
    R, M, D = np.full((T, S), np.nan), np.full((T, S), np.nan), np.zeros((T, S), bool)
    regime = ~np.isnan(sma_ref(bench, ma)) & (bench > np.nan_to_num(sma_ref(bench, ma), nan=np.inf))
    for j in range(S):
        ok = np.flatnonzero(~np.isnan(C[:, j]))
        if len(ok) < 3:
            continue
        s0 = ok[0]
        r, m = rsi_ref(C[s0:, j]), sma_ref(C[s0:, j], ma)
        R[s0:, j], M[s0:, j] = r, m
        state = False
        for t in range(T - s0):
            trend = (not np.isnan(m[t])) and C[s0 + t, j] > m[t]
            leave = ((not np.isnan(r[t])) and r[t] > exit_) or not trend
            enter = trend and (not np.isnan(r[t])) and r[t] < entry
            state = False if leave else (True if enter else state)
            D[s0 + t, j] = state and bool(regime[s0 + t])
    return R, M, D


def simulate_ref(panel, D, R, cfg: Config):
    """Plain re-implementation of the documented rules: signal at the close, trade at the next open."""
    dates, syms = panel.close.index, list(panel.close.columns)
    O, C, V = panel.open.to_numpy(float), panel.close.to_numpy(float), panel.volume.to_numpy(float)
    Cff = panel.close.ffill().to_numpy(float)
    adv = (panel.close * panel.volume).rolling(20, min_periods=20).mean().to_numpy(float)
    slip = cfg.slippage_bps / 1e4
    first = int(dates.searchsorted(cfg.start))
    cash, pos, trades, eq = cfg.capital, {}, [], []
    p_sell, p_buy = [], []
    for i in range(first, len(dates)):
        for j in p_sell:
            if j in pos and not np.isnan(O[i, j]):
                p = pos.pop(j)
                fill = O[i, j] * (1 - slip)
                val = p["sh"] * fill
                ch = charges_ref("SELL", val)
                cash += val - ch
                trades.append((syms[j], p["d"], dates[i], p["sh"], p["px"], fill, ch + p["bch"]))
        p_sell = []
        if p_buy:
            eo = cash + sum(p["sh"] * (O[i, j] if not np.isnan(O[i, j]) else Cff[i, j]) for j, p in pos.items())
            target = eo / cfg.max_positions
            for j, adv_sig in p_buy:
                if j in pos or len(pos) >= cfg.max_positions or np.isnan(O[i, j]):
                    continue
                fill = O[i, j] * (1 + slip)
                budget = min(target, cash - cfg.cash_buffer * eo, adv_sig * cfg.max_adv_pct if not np.isnan(adv_sig) else np.inf)
                sh = int(budget / (fill * 1.0015)) if budget > 0 else 0
                if sh < 1:
                    continue
                val = sh * fill
                ch = charges_ref("BUY", val)
                if val + ch > cash:
                    continue
                cash -= val + ch
                pos[j] = {"sh": sh, "px": fill, "d": dates[i], "bch": ch}
            p_buy = []
        eq.append(cash + sum(p["sh"] * Cff[i, j] for j, p in pos.items()))
        p_sell = [j for j in pos if not D[i, j]]
        free = cfg.max_positions - (len(pos) - len(p_sell))
        if free > 0:
            cand = [j for j in np.flatnonzero(D[i]) if j not in pos and not np.isnan(C[i, j]) and adv[i, j] >= cfg.min_adv]
            cand.sort(key=lambda j: (R[i, j] if not np.isnan(R[i, j]) else np.inf, j))
            p_buy = [(j, adv[i, j]) for j in cand[:free]]
    T = pd.DataFrame(trades, columns=["symbol", "entry_date", "exit_date", "shares", "entry_price", "exit_price", "costs"])
    return T, pd.Series(eq, index=dates[first:]), pos


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/paper_verification")
    ap.add_argument("--warmup-from", default="2025-01-01")
    ap.add_argument("--rehearsal-from", default="2026-01-02")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    reg, strat = load_registration()
    fstart, today = pd.Timestamp(a.rehearsal_from), pd.Timestamp(date.today())
    results: list[tuple[str, str, str]] = []

    def record(name, ok, evidence):
        results.append((name, "PASS" if ok else "FAIL", evidence))
        print(("PASS " if ok else "FAIL ") + name + ": " + evidence[:300])

    members, src = load_members(reg["universe"], out)
    panel, frames = load_panel(reg, members, a.warmup_from, today)
    cfg = Config(capital=1_000_000.0, max_positions=10, start=fstart)
    # verification panel: symbols with a gap-free close history (the reference RSI assumes no gaps)
    gapfree = [s for s, f in frames.items() if f["close"].loc[f["close"].first_valid_index():].reindex(panel.dates).loc[f["close"].first_valid_index():].notna().all()]
    vpanel = build_panel({s: frames[s] for s in gapfree}, panel.benchmark)
    n_all, n_ok = len(frames), len(gapfree)

    # 1 data
    c = vpanel.close
    bad = int((c <= 0).sum().sum())
    ok = n_all >= 0.95 * len(members) and bad == 0 and c.index.is_monotonic_increasing and c.index.is_unique and (today - c.index[-1]).days <= 5
    record("1. Data and universe", ok, f"{n_all} of {len(members)} current Nifty 500 members have prices; {n_ok} have gap-free histories and form the verification panel; "
           f"latest price date {c.index[-1].date()}; non-positive prices {bad}; dates unique and increasing")

    Cn, bench = c.to_numpy(float), vpanel.benchmark.to_numpy(float)
    R, M, D = signals_ref(Cn, bench, reg["params"]["entry_thr"], reg["params"]["exit_thr"], reg["params"]["ma"])

    # 2 RSI
    from algo.indicators import rsi as rsi_engine, sma as sma_engine
    Re, Me = rsi_engine(c, 2).to_numpy(float), sma_engine(c, 200).to_numpy(float)
    both = np.isfinite(R) & np.isfinite(Re)
    d_rsi = float(np.abs(R[both] - Re[both]).max()) if both.any() else float("nan")
    only = int((np.isfinite(R) ^ np.isfinite(Re)).sum())
    both_m = np.isfinite(M) & np.isfinite(Me)
    d_sma = float(np.abs(M[both_m] - Me[both_m]).max())
    record("2. RSI(2) and 200-day average", d_rsi < 1e-7 and only == 0 and d_sma < 1e-6,
           f"independent recomputation over {int(both.sum()):,} stock-days: max RSI difference {d_rsi:.2e}, max 200-day average difference {d_sma:.2e}, cells defined by only one method {only}")

    # 3 signals
    sig = strat.signals(vpanel).desired.to_numpy(bool)
    mism = int((sig != D).sum())
    entries = int(((D[1:] & ~D[:-1]).sum()))
    record("3. Stock selection and buy/sell signals", mism == 0,
           f"engine and independent state machine disagree on {mism} of {D.size:,} stock-days; {entries:,} entry signals and {int((~D[1:] & D[:-1]).sum()):,} exit signals over the whole history; "
           f"rule: RSI(2) < {reg['params']['entry_thr']} and close above 200-day average and index above its 200-day average to enter; RSI(2) > {reg['params']['exit_thr']} or below the average to exit")
    di = vpanel.close.index
    rows = []
    for t in range(max(int(di.searchsorted(fstart)), 1), len(di)):
        for j in np.flatnonzero(D[t] & ~D[t - 1]):
            rows.append({"signal_date": di[t].date(), "symbol": vpanel.close.columns[j], "close": Cn[t, j], "rsi2": R[t, j], "sma200": M[t, j], "index_above_200d": bool(bench[t] > np.nanmean(bench[max(0, t - 199):t + 1]))})
    pd.DataFrame(rows).to_csv(out / "entry_signals_in_window.csv", index=False)

    # 4 reference simulation versus engine
    res = run_backtest(vpanel, strat, cfg)
    ref_t, ref_eq, ref_pos = simulate_ref(vpanel, D, R, cfg)
    eng = res.trades.copy()
    key = ["symbol", "entry_date", "exit_date", "shares"]
    m = eng[key].merge(ref_t[key], on=key, how="outer", indicator=True)
    only_e, only_r = int((m["_merge"] == "left_only").sum()), int((m["_merge"] == "right_only").sum())
    deq = float((res.equity - ref_eq).abs().max())
    pe = (res.open_positions.sort_values("symbol")[["symbol", "shares"]] if len(res.open_positions) else pd.DataFrame(columns=["symbol", "shares"])).reset_index(drop=True)
    pr = pd.DataFrame([(vpanel.close.columns[j], p["sh"]) for j, p in ref_pos.items()], columns=["symbol", "shares"]).sort_values("symbol").reset_index(drop=True)
    same_pos = pe.equals(pr)
    record("4. Orders, fills, cash and positions versus an independent simulator", only_e == 0 and only_r == 0 and deq < 1.0 and same_pos,
           f"{len(eng)} closed trades in the engine, {len(ref_t)} in the independent simulator, {only_e} only in engine, {only_r} only in simulator; max daily account-value difference Rs {deq:.4f}; "
           f"open positions identical: {same_pos} ({len(pe)} held)")

    # 5 sizing
    prev_eq = res.equity.shift(1).fillna(cfg.capital)
    w = (eng["entry_price"] * eng["shares"] / prev_eq.reindex(pd.to_datetime(eng["entry_date"]), method="ffill").to_numpy()) if len(eng) else pd.Series(dtype=float)
    adv = (vpanel.close * vpanel.volume).rolling(20, min_periods=20).mean().shift(1)
    advpct = [(r.entry_price * r.shares) / adv.loc[pd.Timestamp(r.entry_date), r.symbol] for r in eng.itertuples()] if len(eng) else [0]
    maxpos = int(res.n_positions.max())
    record("5. Position sizing (10% cap, at most 10 positions, 2% of daily traded value)", float(np.max(w)) <= 0.105 and maxpos <= 10 and float(np.nanmax(advpct)) <= 0.02 + 1e-9,
           f"largest position {float(np.max(w)):.2%} of the previous close's account value (cap 10%, 0.5 point allowed for the fill price); most positions held at once {maxpos} (cap 10); "
           f"largest order {float(np.nanmax(advpct)):.3%} of 20-day average daily traded value (cap 2%)")

    # 6 accounting from the trade table alone
    cash_t = pd.Series(0.0, index=res.equity.index)
    ledger = []
    for r in eng.itertuples():
        b, s = r.entry_price * r.shares, r.exit_price * r.shares
        ledger += [(pd.Timestamp(r.entry_date), -(b + charges_ref("BUY", b))), (pd.Timestamp(r.exit_date), s - charges_ref("SELL", s))]
    for r in res.open_positions.itertuples():
        b = r.entry_price * r.shares
        ledger.append((pd.Timestamp(r.entry_date), -(b + charges_ref("BUY", b))))
    flow = pd.Series(0.0, index=res.equity.index)
    for d, v in ledger:
        flow.loc[d] += v
    cash_rec = cfg.capital + flow.cumsum()
    pos_val = pd.Series(0.0, index=res.equity.index)
    Cff = vpanel.close.ffill()
    for r in list(eng.itertuples()) + list(res.open_positions.itertuples()):
        end = pd.Timestamp(r.exit_date) if hasattr(r, "exit_date") else res.equity.index[-1] + pd.Timedelta(days=1)
        span = (pos_val.index >= pd.Timestamp(r.entry_date)) & (pos_val.index < end)
        pos_val[span] += r.shares * Cff.loc[pos_val.index[span], r.symbol].to_numpy()
    d_acc = float((cash_rec + pos_val - res.equity).abs().max())
    unreal = float(res.open_positions["unrealised_pnl"].sum()) if len(res.open_positions) else 0.0
    open_buy_ch = sum(charges_ref("BUY", r.entry_price * r.shares) for r in res.open_positions.itertuples())
    pnl_identity = float(eng["net_pnl"].sum()) + unreal - open_buy_ch
    d_pnl = abs((res.equity.iloc[-1] - cfg.capital) - pnl_identity)
    record("6. Account balance, cash, open positions, profit and loss", d_acc < 1.0 and d_pnl < 1.0 and cash_rec.min() >= -1.0,
           f"account value rebuilt from the trade list differs from the engine by at most Rs {d_acc:.4f} on any day; closing cash Rs {cash_rec.iloc[-1]:,.0f}, open positions Rs {pos_val.iloc[-1]:,.0f}, account Rs {res.equity.iloc[-1]:,.0f}; "
           f"profit and loss identity (closed net P&L {eng['net_pnl'].sum():,.0f} + open {unreal:,.0f} - open-position buy charges {open_buy_ch:,.0f}) differs from account change by Rs {d_pnl:.4f}; lowest cash Rs {cash_rec.min():,.0f}")

    # 7 costs
    exp = np.array([charges_ref("BUY", r.entry_price * r.shares) + charges_ref("SELL", r.exit_price * r.shares) for r in eng.itertuples()]) if len(eng) else np.array([0.0])
    dcost = float(np.abs(exp - eng["costs"].to_numpy()).max()) if len(eng) else 0.0
    ex = eng.iloc[0] if len(eng) else None
    detail = ""
    if ex is not None:
        bv, sv = ex.entry_price * ex.shares, ex.exit_price * ex.shares
        detail = (f" Example {ex.symbol}: buy value Rs {bv:,.2f} -> STT {bv * STT:.2f}, exchange {bv * NSE_TXN:.2f}, SEBI {bv * SEBI:.2f}, GST {GST * bv * (NSE_TXN + SEBI):.2f}, stamp {bv * STAMP:.2f}; "
                  f"sell value Rs {sv:,.2f} -> STT {sv * STT:.2f}, exchange {sv * NSE_TXN:.2f}, SEBI {sv * SEBI:.2f}, GST {GST * sv * (NSE_TXN + SEBI):.2f}, DP {DP_BASE * (1 + GST):.2f}; total {exp[0]:.2f} vs engine {ex.costs:.2f}.")
    record("7. Brokerage, STT, exchange charges, GST, stamp duty, DP charge", dcost < 0.01,
           f"recomputed charges for all {len(eng)} closed trades; largest difference Rs {dcost:.6f}; brokerage is Rs 0 for delivery; total charges paid Rs {exp.sum():,.0f}." + detail)

    # 8 slippage
    so = np.array([r.entry_price / vpanel.open.loc[pd.Timestamp(r.entry_date), r.symbol] - 1 for r in eng.itertuples()]) if len(eng) else np.array([0.0])
    sx = np.array([1 - r.exit_price / vpanel.open.loc[pd.Timestamp(r.exit_date), r.symbol] for r in eng.itertuples()]) if len(eng) else np.array([0.0])
    ok8 = np.allclose(so, cfg.slippage_bps / 1e4, atol=1e-9) and np.allclose(sx, cfg.slippage_bps / 1e4, atol=1e-9)
    record("8. Slippage", ok8, f"every buy filled {so.mean() * 1e4:.3f} bps above the next open and every sell {sx.mean() * 1e4:.3f} bps below it (configured {cfg.slippage_bps} bps); range buys {so.min() * 1e4:.3f} to {so.max() * 1e4:.3f}, sells {sx.min() * 1e4:.3f} to {sx.max() * 1e4:.3f}")

    # 9 repeat runs, duplicates, restatement detection
    res2 = run_backtest(vpanel, strat, cfg)
    h = lambda r: hashlib.sha256(r.trades.to_csv(index=False).encode() + r.equity.to_csv().encode() + r.open_positions.to_csv(index=False).encode() + r.next_orders.to_csv(index=False).encode()).hexdigest()[:16]
    same = h(res) == h(res2)
    dup = bool(eng.duplicated(["symbol", "entry_date"]).any()) or bool(res.open_positions["symbol"].duplicated().any()) if len(res.open_positions) else bool(eng.duplicated(["symbol", "entry_date"]).any())
    overl = 0
    for s, g in eng.assign(entry_date=pd.to_datetime(eng["entry_date"]), exit_date=pd.to_datetime(eng["exit_date"])).sort_values("entry_date").groupby("symbol"):
        overl += int((g["entry_date"].iloc[1:].to_numpy() < g["exit_date"].iloc[:-1].to_numpy()).sum())
    txt = eng.to_csv(index=False)
    r0 = restated(txt, eng)
    r1 = restated(txt, eng.iloc[1:]) if len(eng) > 1 else 1
    try:
        class _R:  # a doctored result with a duplicated trade must be refused
            trades = pd.concat([eng.iloc[:1], eng.iloc[:1]]) if len(eng) else eng
            open_positions = res.open_positions
            equity = res.equity
        check_integrity(_R)
        refused = False
    except SystemExit:
        refused = True
    record("9. Repeated runs, duplicate records, restatement detection", same and not dup and overl == 0 and r0 == 0 and r1 == 1 and refused,
           f"two runs on the same data give identical output (fingerprint {h(res)} vs {h(res2)}); duplicate trade records {int(dup)}; overlapping holdings of one stock {overl}; "
           f"restatement check: 0 changes for identical history, {r1} detected when one earlier trade is dropped; a doctored ledger with a duplicate trade is refused: {refused}")

    # evidence files
    e = eng.assign(buy_value=eng["entry_price"] * eng["shares"], sell_value=eng["exit_price"] * eng["shares"], costs_recomputed=exp if len(eng) else [])
    e.to_csv(out / "simulated_trades.csv", index=False)
    res.open_positions.to_csv(out / "open_positions.csv", index=False)
    res.next_orders.to_csv(out / "next_session_orders.csv", index=False)
    res.equity.rename("account_value").to_csv(out / "account_value.csv")
    cash_rec.rename("cash_rebuilt").to_csv(out / "cash_rebuilt.csv")
    md = [f"# Paper-trading verification, {today.date()} (rehearsal window from {fstart.date()}, NO real orders, NO broker)", "",
          "| # | Test | Result |", "|---|---|---|"] + [f"| {i + 1} | {n} | **{s}** |" for i, (n, s, _) in enumerate(results)]
    md += ["", "## Evidence", ""] + [f"### {n}: {s}\n\n{ev}\n" for n, s, ev in results]
    md += ["## Actual simulated trades (first 15 of the window)", "", e.head(15)[["symbol", "entry_date", "shares", "entry_price", "exit_date", "exit_price", "costs", "net_pnl", "reason"]].to_markdown(index=False) if len(e) else "none", "",
           "## Orders generated for the next session", "", res.next_orders.to_markdown(index=False) if len(res.next_orders) else "none", "",
           "## Open positions", "", res.open_positions.to_markdown(index=False) if len(res.open_positions) else "none", ""]
    (out / "verification.md").write_text("\n".join(md), encoding="utf-8")
    return 0 if all(s == "PASS" for _, s, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
