"""Diagnostic analysis of the registered RSI(2) strategy (settings untouched). Counterfactual runs below use the SAME signals with
frictions switched off, only to explain where the loss came from. Nothing here is forward-test evidence."""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from algo import nse
from algo.costs import DeliveryCosts
from algo.engine import Config, run_backtest
from algo.indicators import rsi, sma
from algo.risk_limits import sector_map
from run_paper import load_members, load_panel, load_registration
from verify_paper import DP_BASE, GST, NSE_TXN, SEBI, STAMP, STT

NO_COSTS = DeliveryCosts(stt_rate=0, exch_txn_rate=0, sebi_rate=0, stamp_rate=0, gst_rate=0, dp_charge=0)


def components(side: str, value: float) -> dict:
    exch, sebi = value * NSE_TXN, value * SEBI
    return {"STT": value * STT, "Exchange (NSE)": exch, "SEBI fee": sebi, "GST on exchange + SEBI": GST * (exch + sebi),
            "Stamp duty": value * STAMP if side == "BUY" else 0.0, "DP charge (incl. GST)": DP_BASE * (1 + GST) if side == "SELL" else 0.0}


def enrich(t: pd.DataFrame, panel, slip: float, sectors: dict, bench: pd.Series, strat_rsi, strat_sma, regime: pd.Series) -> pd.DataFrame:
    t = t.copy()
    t["entry_date"], t["exit_date"] = pd.to_datetime(t["entry_date"]), pd.to_datetime(t["exit_date"])
    t["entry_open"], t["exit_open"] = t["entry_price"] / (1 + slip), t["exit_price"] / (1 - slip)
    t["raw_pnl"] = (t["exit_open"] - t["entry_open"]) * t["shares"]                 # open-to-open, before any friction
    t["slippage"] = t["raw_pnl"] - t["gross_pnl"]
    t["buy_value"], t["sell_value"] = t["entry_price"] * t["shares"], t["exit_price"] * t["shares"]
    t["raw_ret"] = t["exit_open"] / t["entry_open"] - 1
    t["net_ret"] = t["net_pnl"] / t["buy_value"]
    di = panel.close.index
    t["hold_sessions"] = di.searchsorted(t["exit_date"]) - di.searchsorted(t["entry_date"])
    t["sector"] = t["symbol"].map(lambda s: sectors.get(str(s).split(".")[0].upper(), "Unknown"))
    r63 = bench / bench.shift(63) - 1
    sig_day = lambda d: di[max(di.searchsorted(d) - 1, 0)]
    t["mkt_63d"] = [r63.loc[sig_day(d)] for d in t["entry_date"]]
    t["market"] = np.where(t["mkt_63d"] > 0.05, "rising (63-day index return > +5%)", np.where(t["mkt_63d"] < -0.05, "falling (< -5%)", "sideways (-5% to +5%)"))
    causes, entry_rsi, gap_in, gap_out = [], [], [], []
    for r in t.itertuples():
        sd, ed = sig_day(r.exit_date), sig_day(r.entry_date)
        x_r, x_c, x_m = strat_rsi.loc[sd, r.symbol], panel.close.loc[sd, r.symbol], strat_sma.loc[sd, r.symbol]
        causes.append("RSI(2) rose above 65 (the intended exit)" if x_r > 65 else "closed below its 200-day average (trend lost)" if not x_c > x_m
                      else "index fell below its 200-day average" if not regime.loc[sd] else "other")
        entry_rsi.append(strat_rsi.loc[ed, r.symbol])
        gap_in.append(r.entry_open / panel.close.loc[ed, r.symbol] - 1)
        gap_out.append(r.exit_open / panel.close.loc[sd, r.symbol] - 1)
    t["exit_cause"], t["entry_rsi"], t["gap_into_entry"], t["gap_at_exit"] = causes, entry_rsi, gap_in, gap_out
    return t


def stats(t: pd.DataFrame, col: str = "net_pnl") -> dict:
    w, l = t[t[col] > 0][col], t[t[col] <= 0][col]
    return {"trades": len(t), "win rate": f"{(t[col] > 0).mean():.1%}", "average win": f"{w.mean():,.0f}" if len(w) else "-", "average loss": f"{l.mean():,.0f}" if len(l) else "-",
            "payoff (avg win / avg loss)": f"{abs(w.mean() / l.mean()):.2f}" if len(w) and len(l) and l.mean() else "-",
            "profit factor": f"{w.sum() / abs(l.sum()):.2f}" if len(l) and l.sum() else "-", "expectancy per trade": f"{t[col].mean():,.0f}", "total": f"{t[col].sum():,.0f}"}


def md_table(df: pd.DataFrame, index=True, fmt=",.1f") -> str:
    return df.to_markdown(index=index, floatfmt=fmt)


def drawdown(eq: pd.Series) -> dict:
    peak = eq.cummax()
    dd = eq / peak - 1
    trough = dd.idxmin()
    start = eq.loc[:trough].idxmax()
    rec = eq.loc[trough:][eq.loc[trough:] >= eq.loc[start]]
    return {"max drawdown": f"{dd.min():.1%}", "peak date": str(start.date()), "peak value": f"{eq.loc[start]:,.0f}", "trough date": str(trough.date()), "trough value": f"{eq.loc[trough]:,.0f}",
            "recovered": f"{rec.index[0].date()}" if len(rec) else "not recovered", "peak-to-trough days": (trough - start).days}


def analyze(panel, strat, cfg, sectors, label, idx500=None):
    res = run_backtest(panel, strat, cfg)
    bench = panel.benchmark
    r_, s_ = rsi(panel.close, 2), sma(panel.close, 200)
    regime = (bench > sma(bench, 200)).fillna(False)
    slip = cfg.slippage_bps / 1e4
    t = enrich(res.trades, panel, slip, sectors, bench, r_, s_, regime)
    eq = res.equity
    out, md = {}, []
    open_p = res.open_positions
    unreal = float(open_p["unrealised_pnl"].sum()) if len(open_p) else 0.0
    open_buy = {k: 0.0 for k in components("BUY", 1)}
    for r in open_p.itertuples():
        for k, v in components("BUY", r.entry_price * r.shares).items():
            open_buy[k] += v
    comp = {k: 0.0 for k in components("BUY", 1)}
    for r in t.itertuples():
        for side, val in (("BUY", r.buy_value), ("SELL", r.sell_value)):
            for k, v in components(side, val).items():
                comp[k] += v
    charges = sum(comp.values())
    change = eq.iloc[-1] - cfg.capital

    md += [f"## {label}", "", f"Account {cfg.capital:,.0f} -> {eq.iloc[-1]:,.0f} ({change / cfg.capital:+.2%}) from {eq.index[0].date()} to {eq.index[-1].date()}; {len(t)} closed trades, {len(open_p)} still open.", ""]

    # 1/3 where the loss came from
    wf = pd.DataFrame([
        ("Profit/loss on closed trades, open-to-open, before ANY friction", t["raw_pnl"].sum()),
        ("minus slippage (5 bps on each buy and each sell)", -t["slippage"].sum()),
        ("= GROSS profit/loss (what the signals earned at realistic fills)", t["gross_pnl"].sum()),
        ("minus charges on closed trades (all components below)", -charges),
        ("= NET profit/loss on closed trades", t["net_pnl"].sum()),
        ("plus open positions: unrealised profit/loss", unreal),
        ("minus buy-side charges already paid on open positions", -sum(open_buy.values())),
        ("= change in account value", change)], columns=["Step", "Rupees"])
    md += ["### 1. Gross versus net", "", md_table(wf, index=False), "",
           (f"Share of the net loss on closed trades that is friction (slippage + charges): {(t['slippage'].sum() + charges) / abs(t['net_pnl'].sum()):.0%}; share that is the signals themselves losing money before any friction: "
           f"{max(0.0, -t['raw_pnl'].sum()) / abs(t['net_pnl'].sum()):.0%}." if t["net_pnl"].sum() < 0 else "Net result on closed trades is positive."), ""]
    cb = pd.DataFrame({"Rupees": comp}).assign(**{"% of buy+sell value": lambda d: d["Rupees"] / (t["buy_value"].sum() + t["sell_value"].sum()) * 100})
    cb.loc["Brokerage"] = [0.0, 0.0]
    cb.loc["Slippage (not a charge; paid through the fill price)"] = [t["slippage"].sum(), t["slippage"].sum() / (t["buy_value"].sum() + t["sell_value"].sum()) * 100]
    cb.loc["TOTAL charges (excluding slippage)"] = [charges, charges / (t["buy_value"].sum() + t["sell_value"].sum()) * 100]
    cb.loc["TOTAL friction (charges + slippage)"] = [charges + t["slippage"].sum(), (charges + t["slippage"].sum()) / (t["buy_value"].sum() + t["sell_value"].sum()) * 100]
    cb.loc["Check: charges recorded by the engine"] = [t["costs"].sum(), np.nan]
    md += ["### 2. Cost breakdown", "", md_table(cb[["Rupees", "% of buy+sell value"]], fmt=",.3f"), "",
           f"Traded value {t['buy_value'].sum() + t['sell_value'].sum():,.0f} ({(t['buy_value'].sum() + t['sell_value'].sum()) / cfg.capital:.1f}x starting capital). "
           f"Average round trip: charges {charges / len(t):,.0f} ({charges / t['buy_value'].sum() * 100:.3f}% of the buy value) plus slippage {t['slippage'].sum() / len(t):,.0f} ({t['slippage'].sum() / t['buy_value'].sum() * 100:.3f}%).", ""]

    # counterfactuals
    runs = {"actual (registered settings)": res}
    runs["no charges, with slippage"] = run_backtest(panel, strat, Config(**{**cfg.__dict__, "costs": NO_COSTS}))
    runs["charges, no slippage"] = run_backtest(panel, strat, Config(**{**cfg.__dict__, "slippage_bps": 0.0}))
    runs["no charges, no slippage (frictionless)"] = run_backtest(panel, strat, Config(**{**cfg.__dict__, "costs": NO_COSTS, "slippage_bps": 0.0}))
    cf = pd.DataFrame([(k, r.equity.iloc[-1], r.equity.iloc[-1] / cfg.capital - 1, len(r.trades)) for k, r in runs.items()], columns=["Diagnostic run (same signals)", "Final account", "Return", "Closed trades"])
    cf["Return"] = (cf["Return"] * 100).round(2).astype(str) + "%"
    md += ["### 3. Counterfactual: same signals with frictions removed (diagnostic only)", "", md_table(cf, index=False), ""]

    # 5 stats
    md += ["### 4. Trade statistics", "", md_table(pd.DataFrame({"net (after all costs)": stats(t, "net_pnl"), "gross (after slippage, before charges)": stats(t, "gross_pnl"), "open-to-open (no friction)": stats(t, "raw_pnl")}).T), ""]
    md += [f"Average return per trade: open-to-open {t['raw_ret'].mean() * 100:.3f}%, net {t['net_ret'].mean() * 100:.3f}%; median net {t['net_ret'].median() * 100:.3f}%; worst single trade {t['net_ret'].min() * 100:.1f}% ({t.loc[t['net_ret'].idxmin(), 'symbol']}), best {t['net_ret'].max() * 100:.1f}% ({t.loc[t['net_ret'].idxmax(), 'symbol']}).", ""]
    md += ["### 5. Account drawdown", "", md_table(pd.DataFrame({"": drawdown(pd.concat([pd.Series([cfg.capital], index=[eq.index[0] - pd.Timedelta(days=1)]), eq]))}).T), ""]

    # holding period
    bins = pd.cut(t["hold_sessions"], [0, 1, 2, 3, 5, 10, 1000], labels=["1 session", "2", "3", "4-5", "6-10", "11+"])
    hp = t.groupby(bins, observed=True).agg(trades=("net_pnl", "size"), win_rate=("net_pnl", lambda x: (x > 0).mean() * 100), avg_raw_ret_pct=("raw_ret", lambda x: x.mean() * 100),
                                            avg_net_ret_pct=("net_ret", lambda x: x.mean() * 100), raw_pnl=("raw_pnl", "sum"), net_pnl=("net_pnl", "sum"))
    md += ["### 6. Holding period", "", f"Average {t['hold_sessions'].mean():.1f} trading sessions ({t['days_held'].mean():.1f} calendar days); median {t['hold_sessions'].median():.0f}; longest {t['hold_sessions'].max()}.", "", md_table(hp.round(2)), ""]

    # exit cause
    ec = t.groupby("exit_cause").agg(trades=("net_pnl", "size"), win_rate=("net_pnl", lambda x: (x > 0).mean() * 100), avg_raw_ret_pct=("raw_ret", lambda x: x.mean() * 100), raw_pnl=("raw_pnl", "sum"), net_pnl=("net_pnl", "sum"))
    md += ["### 7. Why trades ended", "", md_table(ec.round(2)), "",
           f"Average overnight gap into the entry fill (open versus the signal day's close): {t['gap_into_entry'].mean() * 100:+.2f}%; average gap at the exit fill: {t['gap_at_exit'].mean() * 100:+.2f}%. Average RSI(2) on the signal day: {t['entry_rsi'].mean():.1f}.", ""]

    # stocks and sectors
    bs = t.groupby("symbol").agg(sector=("sector", "first"), trades=("net_pnl", "size"), raw_pnl=("raw_pnl", "sum"), net_pnl=("net_pnl", "sum")).sort_values("net_pnl")
    bsec = t.groupby("sector").agg(trades=("net_pnl", "size"), stocks=("symbol", "nunique"), win_rate=("net_pnl", lambda x: (x > 0).mean() * 100), raw_pnl=("raw_pnl", "sum"), net_pnl=("net_pnl", "sum")).sort_values("net_pnl")
    tot_loss = bs.loc[bs.net_pnl < 0, "net_pnl"].sum()
    md += ["### 8. Stocks", "", f"{(bs.net_pnl < 0).sum()} of {len(bs)} stocks lost money. The 5 worst stocks account for {bs.head(5).net_pnl.sum() / tot_loss:.0%} of all losses on losing stocks; the 5 best made {bs.tail(5).net_pnl.sum():,.0f}.", "",
           "Worst 10:", "", md_table(bs.head(10).round(0)), "", "Best 10:", "", md_table(bs.tail(10).iloc[::-1].round(0)), ""]
    known = (t["sector"] != "Unknown").mean()
    md += ["### 9. Sectors (today's NSE classification)", "", f"Sector known for {known:.0%} of trades.", "", md_table(bsec.round(1)), ""]

    # markets
    mk = t.groupby("market").agg(trades=("net_pnl", "size"), win_rate=("net_pnl", lambda x: (x > 0).mean() * 100), avg_raw_ret_pct=("raw_ret", lambda x: x.mean() * 100),
                                 avg_net_ret_pct=("net_ret", lambda x: x.mean() * 100), raw_pnl=("raw_pnl", "sum"), net_pnl=("net_pnl", "sum"))
    md += ["### 10. Market conditions at entry (index = Nifty 50 price, the strategy's own market filter series)", "", "Rising/sideways/falling is the index's return over the previous 63 sessions (thresholds +5% / -5%, fixed before looking).", "", md_table(mk.round(2)), ""]
    di = eq.index
    days = pd.DataFrame({"above200": regime.reindex(di), "r63": (bench / bench.shift(63) - 1).reindex(di)})
    md += [f"Trading days in the window: {len(di)}; index above its 200-day average (strategy allowed to hold) on {int(days.above200.sum())} days ({days.above200.mean():.0%}); the strategy is forced flat the rest of the time.", ""]
    m = pd.DataFrame({"account return %": eq.resample("ME").last().pct_change().mul(100), "index return % (Nifty 50)": bench.reindex(di).resample("ME").last().pct_change().mul(100)})
    m.iloc[0, 0] = (eq.resample("ME").last().iloc[0] / cfg.capital - 1) * 100
    m["trades entered"] = t.groupby(t["entry_date"].dt.to_period("M")).size().reindex(m.index.to_period("M")).fillna(0).astype(int).to_numpy()
    m["net P&L from trades exited"] = t.groupby(t["exit_date"].dt.to_period("M"))["net_pnl"].sum().reindex(m.index.to_period("M")).fillna(0).to_numpy()
    m["days index above 200d"] = days.above200.resample("ME").sum().astype(int).to_numpy()
    m.index = m.index.strftime("%Y-%m")
    md += ["### 11. Month by month", "", md_table(m.round(2)), ""]
    return res, t, bs, bsec, m, "\n".join(md)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/rsi2_analysis")
    ap.add_argument("--history-from", default="2016-01-01")
    ap.add_argument("--window-from", default="2026-01-02")
    ap.add_argument("--long-from", default="2018-01-01")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    reg, strat = load_registration()
    today = pd.Timestamp(date.today())
    members, src = load_members(reg["universe"], out)
    df, _ = nse.fetch_constituents(reg["universe"])
    sectors = sector_map(df)
    panel, frames = load_panel(reg, members, a.history_from, today)
    head = [f"# RSI(2) diagnostic analysis, {today.date()} (registered settings untouched; NOT forward-test evidence)", "",
            f"Settings: {reg['params']}. Universe: {len(frames)} of {len(members)} current Nifty 500 stocks had prices ({src}); sector labels for {len(sectors)} stocks. "
            "Costs are Zerodha delivery rates; slippage 5 bps each side; position cap 10% and 10 positions.", ""]
    cfg = Config(capital=1_000_000.0, max_positions=10, start=pd.Timestamp(a.window_from))
    res, t, bs, bsec, mon, md = analyze(panel, strat, cfg, sectors, f"The 2026 replay ({a.window_from} to {panel.dates[-1].date()})")
    t.to_csv(out / "trades_enriched_2026.csv", index=False)
    bs.to_csv(out / "by_stock_2026.csv")
    bsec.to_csv(out / "by_sector_2026.csv")
    mon.to_csv(out / "by_month_2026.csv")
    # same strategy, longer history (survivorship-biased: today's members only)
    lcfg = Config(capital=1_000_000.0, max_positions=10, start=pd.Timestamp(a.long_from))
    lres = run_backtest(panel, strat, lcfg)
    bench = panel.benchmark
    slip = lcfg.slippage_bps / 1e4
    lt = lres.trades.assign(entry_date=lambda d: pd.to_datetime(d.entry_date), exit_date=lambda d: pd.to_datetime(d.exit_date))
    lt["raw_pnl"] = (lt["exit_price"] / (1 - slip) - lt["entry_price"] / (1 + slip)) * lt["shares"]
    lt["buy_value"] = lt["entry_price"] * lt["shares"]
    lt["year"] = lt["exit_date"].dt.year
    y = lt.groupby("year").agg(trades=("net_pnl", "size"), win_rate=("net_pnl", lambda x: (x > 0).mean() * 100), raw_pnl=("raw_pnl", "sum"), gross_pnl=("gross_pnl", "sum"), charges=("costs", "sum"), net_pnl=("net_pnl", "sum"), avg_raw_ret_pct=("raw_pnl", lambda x: 0.0))
    y["avg_raw_ret_pct"] = lt.groupby("year").apply(lambda g: g["raw_pnl"].sum() / g["buy_value"].sum() * 100, include_groups=False)
    eqy = lres.equity.resample("YE").last()
    y["account return %"] = (eqy.pct_change().mul(100).set_axis(eqy.index.year)).reindex(y.index)
    y.loc[y.index[0], "account return %"] = (eqy.iloc[0] / lcfg.capital - 1) * 100
    y["index return % (Nifty 50)"] = (bench.resample("YE").last().pct_change().mul(100).set_axis(bench.resample("YE").last().index.year)).reindex(y.index)
    y["days index above 200d"] = ((bench > sma(bench, 200)).resample("YE").sum().set_axis(bench.resample("YE").last().index.year)).reindex(y.index)
    y.to_csv(out / "by_year_long.csv")
    md += "\n" + "\n".join(["", f"## Same strategy, year by year since {a.long_from} (today's index members only, so flattering: stocks that fell out of the index are missing)", "",
           f"Total: {len(lt)} trades; open-to-open profit {lt['raw_pnl'].sum():,.0f}, gross {lt['gross_pnl'].sum():,.0f}, charges {lt['costs'].sum():,.0f}, net {lt['net_pnl'].sum():,.0f}; account {lcfg.capital:,.0f} -> {lres.equity.iloc[-1]:,.0f}.", "", md_table(y.round(2)), ""])
    (out / "analysis.md").write_text("\n".join(head) + "\n" + md + "\n", encoding="utf-8")
    print("\n".join(head) + md[:3000])


if __name__ == "__main__":
    sys.exit(main())
