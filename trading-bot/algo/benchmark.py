"""Benchmark total-return series with explicit provenance: official TRI > estimate from dividend yield > assumed constant."""
from __future__ import annotations

import pandas as pd

from . import nse


def load_benchmark_tr(price: pd.Series, index_name: str, manifest=None, fetch_tri=None, fetch_dy=None, const_div: float = 0.013,
                      same_index: bool = True, fetch_proxy=None, proxy_tickers=(), price_proxy_ticker: str | None = None, proxy_note: str = ""):
    """Returns (TRI level aligned to the price dates, status). `price` is the price index used for the same dates."""
    fetch_tri = fetch_tri or nse.fetch_tri
    fetch_dy = fetch_dy or nse.fetch_dividend_yield
    dates = price.index
    label = f"{index_name} total return index"
    try:
        df = fetch_tri(index_name, dates[0] - pd.Timedelta(days=5), dates[-1])
    except Exception:
        df = pd.DataFrame()
    if df is not None and len(df) and df["gross_tri"].notna().sum() > 100:
        tri = df["gross_tri"].dropna()
        lvl = tri.reindex(dates.union(tri.index)).ffill().reindex(dates)
        cover = len(tri.index.intersection(dates)) / len(dates)
        corr = lvl.pct_change().corr(price.pct_change())
        years = (dates[-1] - dates[0]).days / 365.25
        uplift = ((lvl.iloc[-1] / lvl.iloc[0]) / (price.iloc[-1] / price.iloc[0])) ** (1 / years) - 1
        # same_index=False (e.g. Nifty 500 TRI vs the Nifty 50 price series): prices legitimately diverge, so only check coverage and correlation
        ok = cover >= 0.97 and ((corr >= 0.98 and 0.0 <= uplift <= 0.05) if same_index else corr >= 0.95)
        status = "VERIFIED" if ok else "INCOMPLETE"
        if manifest is not None:
            manifest.add(label, status, f"NSE Indices ({index_name} gross TRI)",
                         note=f"coverage {cover:.0%}; daily correlation with price index {corr:.3f}; implied dividend uplift {uplift:.2%}/yr",
                         series=tri)
        return lvl, status
    rejected = []                                                          # why each proxy was not used, shown in the report
    for tk in (proxy_tickers if fetch_proxy is not None else ()):          # market-traded ETF whose NAV tracks the TRI (less a small fee)
        try:
            px = fetch_proxy(tk)
        except Exception:
            px = None
        if px is None or len(px) < 100:
            rejected.append(f"{tk}: download failed or too short")
            continue
        dropped = 0
        if same_index:                                                     # an ETF tracks its index: a price far off its usual ratio is a bad print
            ratio = (px / price.reindex(px.index)).dropna()
            off = (ratio / ratio.rolling(21, center=True, min_periods=5).median() - 1).abs()
            bad = off[off > 0.05].index
            if len(bad) <= 0.01 * len(ratio):                              # many bad days = bad source; leave it for the checks to reject
                px, dropped = px.drop(bad), len(bad)
        cleaned = f"; {dropped} bad price days dropped (more than 5% off the usual ETF/index ratio)" if dropped else ""
        lvl = px.reindex(px.index.union(dates)).ffill().reindex(dates)
        cover = px.reindex(dates).notna().mean()
        corr = lvl.pct_change().corr(price.pct_change())
        years = (dates[-1] - dates[0]).days / 365.25
        uplift = ((lvl.iloc[-1] / lvl.iloc[0]) / (price.iloc[-1] / price.iloc[0])) ** (1 / years) - 1
        if cover >= 0.97 and corr >= (0.98 if same_index else 0.95) and (not same_index or 0.0 <= uplift <= 0.05):
            if manifest is not None:
                manifest.add(label, "UNCONFIRMED", f"{tk} adjusted price (ETF proxy via Yahoo)",
                             note=f"official TRI not downloadable; ETF NAV tracks the TRI less a small fee; correlation {corr:.3f}; implied dividend uplift {uplift:.2%}/yr{cleaned}. {proxy_note}".strip(), series=px)
            return lvl * (price.iloc[0] / lvl.iloc[0]), "UNCONFIRMED"
        rejected.append(f"{tk} rejected: coverage {cover:.1%}, correlation {corr:.3f}, dividend uplift {uplift:.2%}/yr{cleaned}")
    if price_proxy_ticker and fetch_proxy is not None:
        try:
            pp = fetch_proxy(price_proxy_ticker)
        except Exception:
            pp = None
        if pp is not None and len(pp) > 100 and pp.reindex(dates).notna().mean() >= 0.97:
            lv = pp.reindex(pp.index.union(dates)).ffill().reindex(dates)
            ret = lv.pct_change().fillna(0.0) + const_div / 252
            if manifest is not None:
                manifest.add(label, "ESTIMATED", f"{price_proxy_ticker} price index + constant {const_div:.1%} dividend yield",
                             note=f"official TRI not downloadable; dividends are an assumption. {proxy_note}".strip(), series=pp)
            return price.iloc[0] * (1 + ret).cumprod(), "ESTIMATED"
    try:
        dy = fetch_dy(index_name, dates[0] - pd.Timedelta(days=5), dates[-1])
    except Exception:
        dy = pd.Series(dtype=float)
    if dy is not None and len(dy) > 100:
        dyd = dy.reindex(dates.union(dy.index)).ffill().reindex(dates)
        ret = price.pct_change().fillna(0.0) + dyd.fillna(const_div * 100) / 100 / 252
        lvl = price.iloc[0] * (1 + ret).cumprod()
        if manifest is not None:
            manifest.add(label, "ESTIMATED", f"price index + NSE dividend-yield history ({index_name})",
                         note="official TRI not downloadable; daily yield/252 added to the price return", series=dy)
        return lvl, "ESTIMATED"
    ret = price.pct_change().fillna(0.0) + const_div / 252
    lvl = price.iloc[0] * (1 + ret).cumprod()
    if manifest is not None:
        manifest.add(label, "ASSUMED", f"price index + constant {const_div:.1%} dividend yield", note="; ".join(["no TRI or dividend-yield data could be downloaded"] + rejected))
    return lvl, "ASSUMED"


PRICE_PROXY = {"nifty200": "^CNX200", "nifty500": "^CRSLDX"}


def load_universe_benchmarks(index: str, index_name: str, nsei: pd.Series, manifest, fetch):
    """(primary, secondary) total-return series. Primary is the universe's own index; Nifty 50 is secondary and reported only."""
    nifty50 = dict(fetch_proxy=fetch, proxy_tickers=("NIFTYBEES.NS",))
    if index == "nifty50":
        return load_benchmark_tr(nsei, index_name, manifest, **nifty50)[0], None
    ptk = PRICE_PROXY[index]
    tri, st = load_benchmark_tr(nsei, index_name, manifest, fetch_proxy=fetch, price_proxy_ticker=ptk, same_index=False,
                                proxy_note=f"{ptk} price index used as the proxy.")
    if st == "ASSUMED":
        tri, _ = load_benchmark_tr(nsei, index_name, manifest, proxy_note=f"MISMATCH: the Nifty 50 ETF is the benchmark for a {index_name} universe.", **nifty50)
    secondary, _ = load_benchmark_tr(nsei, "NIFTY 50", manifest, **nifty50)
    return tri, secondary
