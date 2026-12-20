"""Long-term investing research: asset analysis, recurring-investment backtests and projections.

Data: Yahoo Finance through yfinance. Prices are daily closes adjusted for splits and dividends,
so every return here is a total return (dividends reinvested). Prices are cached in data/invest/ for 1 hour, profiles for 24 hours.

Nothing here is a recommendation. Scores are fixed, published rules applied to public data.
"""
from __future__ import annotations

import json
import math
import re
import threading
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "invest"
PRICE_TTL = 3600             # new prices at most an hour old; "Refresh now" forces a download
REFRESH_MIN = 60             # ignore repeat forced refreshes within a minute
INFO_TTL = 24 * 3600
BENCH = "SPY"
BENCH_NAME = "S&P 500"
RF_SYMBOL = "^IRX"            # 13-week US Treasury bill yield, the usual risk-free rate
SEARCH_TYPES = {"EQUITY": "Stock", "ETF": "ETF", "CRYPTOCURRENCY": "Crypto", "MUTUALFUND": "Fund", "INDEX": "Index"}
FREQ = {"weekly": 52, "biweekly": 26, "monthly": 12, "quarterly": 4}
_SYM = re.compile(r"^[A-Za-z0-9.\-^=]{1,20}$")

_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()
_mem: dict[tuple, tuple[float, object]] = {}


class DataError(Exception):
    """Raised when a symbol has no usable data; the message is shown to the user."""


# ------------------------------------------------------------------ helpers

def _yf():
    import yfinance as yf
    return yf


def clean_symbol(s: str) -> str:
    s = (s or "").strip().upper()
    if not _SYM.match(s):
        raise DataError("Enter a ticker such as SPY, AAPL or BTC-USD")
    return s


def _lock(key: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


def _file(kind: str, sym: str, ext: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9]", "_", sym)
    return CACHE / kind / f"{safe}.{ext}"


def _f(x, nd: int = 4):
    """JSON-safe float: None for missing, NaN or infinite values."""
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else round(x, nd)


def _years(s: pd.Series) -> float:
    return (s.index[-1] - s.index[0]).days / 365.25 if len(s) > 1 else 0.0


def _ppy(s: pd.Series) -> float:
    """Observations per year: about 252 for stocks, 365 for crypto."""
    y = _years(s)
    return len(s) / y if y > 0 else 252.0


def _cagr(s: pd.Series) -> float | None:
    y = _years(s)
    return (s.iloc[-1] / s.iloc[0]) ** (1 / y) - 1 if y > 0 and s.iloc[0] > 0 else None


def _iso(ts) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%d")


def _weekly(s: pd.Series) -> list[dict]:
    """Chart points, one a week, for long histories."""
    w = s.resample("W-FRI").last().dropna()
    if len(w) and w.index[-1] != s.index[-1]:
        w.iloc[-1] = s.iloc[-1]
    return [{"time": _iso(t), "value": _f(v, 4)} for t, v in w.items()]


# ------------------------------------------------------------------ data

def prices(symbol: str, force: bool = False) -> pd.Series:
    """Daily total-return close (split and dividend adjusted), cached on disk."""
    sym = clean_symbol(symbol)
    path = _file("prices", sym, "csv")
    with _lock("px:" + sym):
        age = time.time() - path.stat().st_mtime if path.exists() else None
        fresh = age is not None and age < (REFRESH_MIN if force else PRICE_TTL)
        if not fresh:
            try:
                h = _yf().Ticker(sym).history(period="max", interval="1d", auto_adjust=True)
            except Exception:  # network or Yahoo error: fall back to a stale copy below
                h = pd.DataFrame()
            if h is not None and len(h) and "Close" in h:
                s = h["Close"].copy()
                s.index = pd.DatetimeIndex(s.index).tz_localize(None).normalize()
                s = s[~s.index.duplicated(keep="last")].dropna()
                s = s[s > 0]
                if len(s) >= 2:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    s.rename("close").to_csv(path, index_label="date")
            elif force and path.exists():
                raise DataError(f"Could not reach Yahoo Finance to refresh {sym}. Showing the last saved prices.")
            elif not path.exists():
                raise DataError(f"No price history for {sym} on Yahoo Finance. Check the ticker "
                                "(crypto uses -USD, e.g. BTC-USD; non-US stocks need the exchange suffix, e.g. 7203.T).")
        if not path.exists():
            raise DataError(f"No price history for {sym}")
        mtime = path.stat().st_mtime
        hit = _mem.get(("px", sym))
        if hit and hit[0] == mtime:
            return hit[1]
        s = pd.read_csv(path, index_col="date", parse_dates=["date"])["close"].astype(float)
        if len(s) < 30:
            raise DataError(f"{sym} has too little history to analyze ({len(s)} days)")
        _mem[("px", sym)] = (mtime, s)
        return s


def info(symbol: str, force: bool = False) -> dict:
    """Company / fund profile and fundamentals from Yahoo, cached for a day."""
    sym = clean_symbol(symbol)
    path = _file("info", sym, "json")
    with _lock("info:" + sym):
        if path.exists() and time.time() - path.stat().st_mtime < (REFRESH_MIN if force else INFO_TTL):
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                pass
        try:
            d = _yf().Ticker(sym).info or {}
        except Exception:
            d = {}
        d = {k: v for k, v in d.items() if isinstance(v, (str, int, float, bool)) or v is None}
        if d:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(d), encoding="utf-8")
        elif path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return d


def risk_free(start, end) -> float:
    """Average 13-week T-bill yield over the window, as a fraction. 2% if unavailable."""
    try:
        s = prices(RF_SYMBOL)
        w = s[(s.index >= start) & (s.index <= end)]
        return float(w.mean()) / 100 if len(w) else 0.02
    except DataError:
        return 0.02


def search(q: str) -> list[dict]:
    q = (q or "").strip()
    if not q:
        return []
    try:
        try:
            res = _yf().Search(q, max_results=10, news_count=0, lists_count=0)
        except TypeError:
            res = _yf().Search(q, max_results=10)
        quotes = res.quotes or []
    except Exception as e:
        raise DataError(f"Yahoo Finance search is unavailable right now ({type(e).__name__})") from e
    out = []
    for r in quotes:
        t = r.get("quoteType")
        if t not in SEARCH_TYPES or not r.get("symbol"):
            continue
        out.append({"symbol": r["symbol"], "name": r.get("longname") or r.get("shortname") or r["symbol"],
                    "type": SEARCH_TYPES[t], "exchange": r.get("exchDisp") or r.get("exchange") or ""})
    return out[:8]


def display_name(sym: str) -> str:
    try:
        d = info(sym)
    except DataError:
        return sym
    return d.get("longName") or d.get("shortName") or sym


# ------------------------------------------------------------------ return and risk statistics

def _trailing(s: pd.Series, years: float) -> float | None:
    """Annualized return over the last `years` (plain return under one year); None if too short."""
    end = s.index[-1]
    start = end - pd.DateOffset(months=int(round(years * 12)))
    if s.index[0] > start + pd.Timedelta(days=7):
        return None
    base = s[:start]
    base = base.iloc[-1] if len(base) else s.iloc[0]
    r = s.iloc[-1] / base
    return r ** (1 / years) - 1 if years >= 1 else r - 1


def _ytd(s: pd.Series) -> float | None:
    prev = s[s.index < pd.Timestamp(year=s.index[-1].year, month=1, day=1)]
    return s.iloc[-1] / prev.iloc[-1] - 1 if len(prev) else None


def trailing_table(s: pd.Series) -> dict:
    out = {"ytd": _ytd(s)}
    for k, y in (("1y", 1), ("3y", 3), ("5y", 5), ("10y", 10), ("15y", 15), ("20y", 20), ("30y", 30)):
        out[k] = _trailing(s, y)
    out["max"] = _cagr(s)
    return {k: _f(v) for k, v in out.items()}


def drawdown_info(s: pd.Series) -> dict:
    dd = s / s.cummax() - 1
    trough = dd.idxmin()
    peak = s[:trough].idxmax()
    after = s[trough:]
    rec = after[after >= s[peak]]
    peaks = dd.index[dd >= 0]
    gaps = np.diff(peaks.values).astype("timedelta64[D]").astype(int) if len(peaks) > 1 else np.array([0])
    tail = (s.index[-1] - peaks[-1]).days if len(peaks) and dd.iloc[-1] < 0 else 0
    return {
        "max_drawdown": _f(dd.min()), "peak": _iso(peak), "trough": _iso(trough),
        "recovered": _iso(rec.index[0]) if len(rec) else None,
        "recovery_days": int((rec.index[0] - trough).days) if len(rec) else None,
        "longest_underwater_days": int(max(int(gaps.max()) if len(gaps) else 0, tail)),
        "current_drawdown": _f(dd.iloc[-1]),
    }


def calendar_years(s: pd.Series) -> list[dict]:
    ye = s.groupby(s.index.year).last()
    prev = ye.shift(1)
    prev.iloc[0] = s.iloc[0]
    ret = ye / prev - 1
    first, last = s.index[0], s.index[-1]
    rows = []
    for y, r in ret.items():
        partial = (y == first.year and (first.month > 1 or first.day > 7)) or (y == last.year and (last.month < 12 or last.day < 24))
        rows.append({"year": int(y), "return": _f(r), "partial": bool(partial)})
    return rows


def rolling_table(s: pd.Series) -> list[dict]:
    m = s.resample("ME").last().dropna()
    rows = []
    for n in (1, 3, 5, 10, 15, 20):
        k = 12 * n
        if len(m) <= k + 6:
            continue
        r = ((m / m.shift(k)) ** (1 / n) - 1).dropna()
        rows.append({"years": n, "windows": int(len(r)), "worst": _f(r.min()), "median": _f(r.median()),
                     "best": _f(r.max()), "positive": _f((r > 0).mean())})
    return rows


def stats(s: pd.Series, bench: pd.Series | None = None) -> dict:
    """Industry-standard return and risk statistics for a total-return price series."""
    r = s.pct_change().dropna()
    ppy = _ppy(s)
    rf = risk_free(s.index[0], s.index[-1])
    ann_mean = r.mean() * ppy
    vol = r.std() * math.sqrt(ppy)
    down = math.sqrt((np.minimum(r, 0) ** 2).mean()) * math.sqrt(ppy)
    cagr = _cagr(s)
    dd = drawdown_info(s)
    m = s.resample("ME").last().pct_change().dropna()
    years = calendar_years(s)
    full = [y["return"] for y in years if not y["partial"] and y["return"] is not None]
    var95 = m.quantile(0.05) if len(m) >= 24 else None
    out = {
        "start": _iso(s.index[0]), "end": _iso(s.index[-1]), "years": _f(_years(s), 1),
        "cagr": _f(cagr), "total_return": _f(s.iloc[-1] / s.iloc[0] - 1),
        "volatility": _f(vol), "downside_deviation": _f(down),
        "sharpe": _f((ann_mean - rf) / vol if vol else None, 2),
        "sortino": _f((ann_mean - rf) / down if down else None, 2),
        "calmar": _f(cagr / abs(dd["max_drawdown"]) if cagr is not None and dd["max_drawdown"] else None, 2),
        "risk_free": _f(rf),
        **dd,
        "best_year": _f(max(full)) if full else None, "worst_year": _f(min(full)) if full else None,
        "years_positive": _f(np.mean([x > 0 for x in full])) if full else None,
        "best_month": _f(m.max()), "worst_month": _f(m.min()), "months_positive": _f((m > 0).mean()),
        "var95_month": _f(var95), "cvar95_month": _f(m[m <= var95].mean()) if var95 is not None else None,
        "skew": _f(m.skew(), 2), "growth_10k": _f(10000 * s.iloc[-1] / s.iloc[0], 0),
    }
    if bench is not None:
        bm = bench.resample("ME").last().pct_change().dropna()
        j = pd.concat([m, bm], axis=1, join="inner").dropna()
        if len(j) >= 24:
            a, b = j.iloc[:, 0], j.iloc[:, 1]
            beta = a.cov(b) / b.var()
            up, dn = b > 0, b < 0
            bcagr_w = (1 + b).prod() ** (12 / len(b)) - 1
            acagr_w = (1 + a).prod() ** (12 / len(a)) - 1
            out.update({
                "beta": _f(beta, 2), "correlation": _f(a.corr(b), 2),
                "alpha": _f(acagr_w - (rf + beta * (bcagr_w - rf))),
                "up_capture": _f(a[up].mean() / b[up].mean() if up.any() else None, 2),
                "down_capture": _f(a[dn].mean() / b[dn].mean() if dn.any() else None, 2),
                "tracking_error": _f((a - b).std() * math.sqrt(12)),
            })
    return out


# ------------------------------------------------------------------ fundamentals

def fundamentals(d: dict) -> dict:
    """Normalized fundamentals. Ratios as fractions (0.25 = 25%) unless the key says x."""
    price = d.get("currentPrice") or d.get("regularMarketPrice") or d.get("navPrice") or d.get("previousClose")
    div_yield = None
    if d.get("dividendRate") and price:
        div_yield = d["dividendRate"] / price
    elif d.get("yield") is not None:
        div_yield = d["yield"]
    elif d.get("dividendYield") is not None:
        div_yield = d["dividendYield"] / 100
    mcap = d.get("marketCap")
    fcf = d.get("freeCashflow")
    de = d.get("debtToEquity")
    er = d.get("netExpenseRatio")
    if er is None and d.get("annualReportExpenseRatio") is not None:
        er = d["annualReportExpenseRatio"] * 100
    return {k: _f(v) for k, v in {
        "price": price, "market_cap": mcap, "enterprise_value": d.get("enterpriseValue"),
        "pe": d.get("trailingPE"), "forward_pe": d.get("forwardPE"),
        "peg": d.get("trailingPegRatio") or d.get("pegRatio"),
        "price_to_book": d.get("priceToBook"), "price_to_sales": d.get("priceToSalesTrailing12Months"),
        "ev_ebitda": d.get("enterpriseToEbitda"),
        "gross_margin": d.get("grossMargins"), "operating_margin": d.get("operatingMargins"),
        "net_margin": d.get("profitMargins"), "roe": d.get("returnOnEquity"), "roa": d.get("returnOnAssets"),
        "revenue_growth": d.get("revenueGrowth"), "earnings_growth": d.get("earningsGrowth"),
        "revenue": d.get("totalRevenue"), "free_cash_flow": fcf,
        "fcf_yield": fcf / mcap if fcf and mcap else None,
        "debt_to_equity": de / 100 if de is not None else None,
        "current_ratio": d.get("currentRatio"), "total_cash": d.get("totalCash"), "total_debt": d.get("totalDebt"),
        "dividend_yield": div_yield, "payout_ratio": d.get("payoutRatio"),
        "five_year_avg_yield": d["fiveYearAvgDividendYield"] / 100 if d.get("fiveYearAvgDividendYield") is not None else None,
        "beta_yahoo": d.get("beta"), "eps": d.get("trailingEps"), "forward_eps": d.get("forwardEps"),
        "target_mean": d.get("targetMeanPrice"), "target_low": d.get("targetLowPrice"), "target_high": d.get("targetHighPrice"),
        "analysts": d.get("numberOfAnalystOpinions"), "recommendation_mean": d.get("recommendationMean"),
        "expense_ratio": er / 100 if er is not None else None, "fund_assets": d.get("totalAssets"),
        "high_52w": d.get("fiftyTwoWeekHigh"), "low_52w": d.get("fiftyTwoWeekLow"),
        "held_institutions": d.get("heldPercentInstitutions"), "held_insiders": d.get("heldPercentInsiders"),
    }.items()}


# ------------------------------------------------------------------ scorecard

def _lin(x, worst, best):
    """0 at `worst`, 100 at `best`, linear and clipped (works for lower-is-better too)."""
    if x is None:
        return None
    t = (x - worst) / (best - worst)
    return max(0.0, min(100.0, t * 100))


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def grade(score):
    if score is None:
        return None
    return "A" if score >= 80 else "B" if score >= 65 else "C" if score >= 50 else "D" if score >= 35 else "F"


def _pc(x, nd=1):
    return "n/a" if x is None else f"{x * 100:.{nd}f}%"


def scorecard(kind: str, a: dict, b: dict | None, f: dict, roll: list[dict], history_years: float) -> dict:
    """Rules-based grades. `a`, `b` are stats() of the asset and the S&P 500 over the same window."""
    cats = []

    def add(name, score, detail, rule):
        if score is not None:
            cats.append({"name": name, "score": round(score), "grade": grade(score), "detail": detail, "rule": rule})

    if b:
        ex = None if a["cagr"] is None or b["cagr"] is None else a["cagr"] - b["cagr"]
        add("Long-term return", _lin(ex, -0.08, 0.08),
            f"{_pc(a['cagr'])} a year vs S&P 500 {_pc(b['cagr'])} ({a['years']:.0f} yrs)",
            "Yearly return minus the S&P 500's over the same years. Equal = 50; 8 points ahead = 100.")
        vr = a["volatility"] / b["volatility"] if a["volatility"] and b["volatility"] else None
        add("Risk", _avg([_lin(vr, 2.5, 0.6), _lin(a["max_drawdown"], -0.85, -0.2)]),
            f"Swings {vr:.1f}x the S&P 500, worst fall {_pc(a['max_drawdown'], 0)}" if vr else "",
            "Volatility vs the S&P 500 (0.6x = 100, 2.5x = 0) averaged with the worst peak-to-trough fall (-20% = 100, -85% = 0).")
        sd = None if a["sharpe"] is None or b["sharpe"] is None else a["sharpe"] - b["sharpe"]
        add("Return per unit of risk", _lin(sd, -0.5, 0.5),
            f"Sharpe {a['sharpe']:.2f} vs S&P 500 {b['sharpe']:.2f}" if sd is not None else "",
            "Sharpe ratio (return above T-bills per unit of volatility) minus the S&P 500's. Equal = 50.")
    r5 = next((r for r in roll if r["years"] == 5), None) or next((r for r in roll if r["years"] == 3), None)
    add("Consistency", _avg([_lin(r5["positive"], 0.6, 1.0) if r5 else None, _lin(a["years_positive"], 0.5, 0.85)]),
        (f"{_pc(r5['positive'], 0)} of {r5['years']}-yr holding periods gained, " if r5 else "")
        + f"{_pc(a['years_positive'], 0)} of calendar years up",
        "Share of rolling 5-year holding periods that made money (100% = 100, 60% = 0) and of calendar years that were up (85% = 100, 50% = 0).")
    if kind == "Stock":
        fpe = f["forward_pe"] if f["forward_pe"] is not None else f["pe"]
        add("Valuation", _avg([(_lin(fpe, 45, 12) if fpe and fpe > 0 else (5 if fpe is not None else None)),
                               _lin(f["peg"], 3.5, 1.0) if f["peg"] and f["peg"] > 0 else None,
                               _lin(f["fcf_yield"], 0.0, 0.06)]),
            f"Forward P/E {fpe:.1f}" + (f", PEG {f['peg']:.2f}" if f["peg"] else "") if fpe else "Earnings are negative",
            "Cheaper scores higher: forward P/E (12 = 100, 45 = 0), PEG (1.0 = 100, 3.5 = 0), free-cash-flow yield (6% = 100, 0% = 0).")
        add("Profitability", _avg([_lin(f["roe"], 0, 0.25), _lin(f["net_margin"], 0, 0.25), _lin(f["operating_margin"], 0, 0.3)]),
            f"Return on equity {_pc(f['roe'], 0)}, net margin {_pc(f['net_margin'], 0)}",
            "Return on equity (25% = 100), net margin (25% = 100), operating margin (30% = 100); 0% or below = 0.")
        add("Financial health", _avg([_lin(f["debt_to_equity"], 2.5, 0.3), _lin(f["current_ratio"], 0.7, 2.0),
                                      (100 if f["free_cash_flow"] > 0 else 0) if f["free_cash_flow"] is not None else None]),
            (f"Debt/equity {f['debt_to_equity']:.2f}x, " if f["debt_to_equity"] is not None else "")
            + ("positive free cash flow" if (f["free_cash_flow"] or 0) > 0 else "negative free cash flow"),
            "Debt to equity (0.3x = 100, 2.5x = 0), current ratio (2.0 = 100, 0.7 = 0), free cash flow above zero (100) or not (0).")
        add("Growth", _avg([_lin(f["revenue_growth"], -0.05, 0.2), _lin(f["earnings_growth"], -0.1, 0.25)]),
            f"Revenue {_pc(f['revenue_growth'], 0)}, earnings {_pc(f['earnings_growth'], 0)} year on year",
            "Latest year-on-year revenue growth (20% = 100, -5% = 0) and earnings growth (25% = 100, -10% = 0).")
    if kind in ("ETF", "Fund") and f["expense_ratio"] is not None:
        add("Cost", _lin(f["expense_ratio"], 0.01, 0.0005), f"Expense ratio {f['expense_ratio'] * 100:.2f}% a year",
            "Yearly fund fee: 0.05% = 100, 1.00% = 0. Fees compound against you every year.")
    add("Track record", _lin(history_years, 3, 20), f"{history_years:.0f} years of price history",
        "Years of data behind every other score: 20+ = 100, 3 = 0. Short histories make all statistics less reliable.")
    overall = _avg([c["score"] for c in cats])
    return {"overall": round(overall) if overall is not None else None, "grade": grade(overall), "categories": cats}


# ------------------------------------------------------------------ analysis

def refresh(symbol: str) -> dict:
    """Download the latest prices and profile now (and the S&P 500 for the comparison), then re-analyze."""
    sym = clean_symbol(symbol)
    prices(sym, force=True)
    info(sym, force=True)
    try:
        prices(BENCH, force=True)
    except DataError:
        pass                                    # comparison keeps its last saved prices
    return analyze(sym)


def analyze(symbol: str) -> dict:
    sym = clean_symbol(symbol)
    s = prices(sym)
    d = info(sym)
    kind = SEARCH_TYPES.get(d.get("quoteType"), "Crypto" if sym.endswith("-USD") else "Stock")
    spy = prices(BENCH)
    common = max(s.index[0], spy.index[0])
    sc, bc = s[s.index >= common], spy[spy.index >= common]
    bc = bc[bc.index <= sc.index[-1]]
    full = stats(s, spy)
    # Comparison window: the last 10 years, or the whole overlap if shorter.
    w0 = max(common, s.index[-1] - pd.DateOffset(years=10))
    a_w, b_w = stats(s[s.index >= w0], spy), stats(spy[(spy.index >= w0) & (spy.index <= s.index[-1])])
    roll = rolling_table(s)
    fund = fundamentals(d)
    growth = (sc / sc.iloc[0] * 10000)
    bgrowth = (bc / bc.iloc[0] * 10000)
    dd = s / s.cummax() - 1
    bdd = bc / bc.cummax() - 1
    years = calendar_years(s)
    byears = {y["year"]: y["return"] for y in calendar_years(spy)}
    for y in years:
        y["bench"] = byears.get(y["year"]) if y["year"] >= common.year else None
    return {
        "symbol": sym, "kind": kind,
        "profile": {
            "name": d.get("longName") or d.get("shortName") or sym, "currency": d.get("currency") or "USD",
            "exchange": d.get("fullExchangeName") or d.get("exchange") or "", "sector": d.get("sector") or d.get("category"),
            "industry": d.get("industry") or d.get("fundFamily"), "country": d.get("country"),
            "summary": d.get("longBusinessSummary") or d.get("description") or "",
            "website": d.get("website"), "employees": d.get("fullTimeEmployees"),
            "recommendation": d.get("recommendationKey"),
        },
        "fundamentals": fund,
        "stats": full,
        "window": {"start": _iso(w0), "asset": a_w, "bench": b_w},
        "trailing": trailing_table(s), "bench_trailing": trailing_table(spy[spy.index <= s.index[-1]]),
        "rolling": roll, "years": years,
        "scorecard": scorecard(kind, a_w, b_w, fund, roll, full["years"]),
        "series": {"growth": _weekly(growth), "bench_growth": _weekly(bgrowth),
                   "drawdown": _weekly(dd[dd.index >= common]), "bench_drawdown": _weekly(bdd)},
        "chart_start": _iso(common), "bench": BENCH_NAME,
        "as_of": _iso(s.index[-1]),
        "updated": int(_file("prices", sym, "csv").stat().st_mtime * 1000),   # when prices were last downloaded
        "last_price": _f(s.iloc[-1], 4),
    }


# ------------------------------------------------------------------ recurring-investment backtest

def _schedule(idx: pd.DatetimeIndex, freq: str) -> np.ndarray:
    """True on the first trading day of each period (the start day itself is the initial deposit)."""
    days = (idx - pd.Timestamp("1970-01-05")).days      # 1970-01-05 is a Monday
    key = {"weekly": days // 7, "biweekly": (idx - idx[0]).days // 14,
           "monthly": idx.year * 100 + idx.month, "quarterly": idx.year * 10 + idx.quarter}[freq]
    first = ~pd.Index(key).duplicated()
    first = np.asarray(first)
    first[0] = False
    return first


def simulate(px: pd.DataFrame, weights: np.ndarray, initial: float, amount: float, freq: str,
             step_up: float, rebalance: str, fee: float) -> pd.DataFrame:
    """Buy on each contribution day at the close, split by target weights. Returns value, invested, nav."""
    idx = px.index
    P = px.to_numpy(dtype=float)
    n = len(idx)
    contrib = _schedule(idx, freq)
    if rebalance == "annual":
        reb = np.r_[False, idx.year[1:] != idx.year[:-1]]
    elif rebalance == "quarterly":
        q = idx.year * 10 + idx.quarter
        reb = np.r_[False, q[1:] != q[:-1]]
    else:
        reb = np.zeros(n, bool)
    gap = np.r_[0, np.diff(idx.values).astype("timedelta64[D]").astype(int)]
    fee_f = (1 - fee) ** (gap / 365.25)
    age = ((idx - idx[0]).days / 365.25).astype(int)
    shares = np.zeros(P.shape[1])
    units, nav, invested = 0.0, 1.0, 0.0
    val_o, inv_o, nav_o, flow_o = np.empty(n), np.empty(n), np.empty(n), np.zeros(n)
    first_cash = initial if initial > 0 else amount
    for i in range(n):
        price = P[i]
        if i:
            shares *= fee_f[i]
        val = float(shares @ price)
        if units > 0:
            nav = val / units
        if reb[i] and val > 0:
            shares = val * weights / price
        c = first_cash if i == 0 else (amount * (1 + step_up) ** age[i] if contrib[i] else 0.0)
        if c > 0:
            shares += c * weights / price
            units += c / nav
            invested += c
            flow_o[i] = c
        val_o[i], inv_o[i], nav_o[i] = float(shares @ price), invested, nav
    return pd.DataFrame({"value": val_o, "invested": inv_o, "nav": nav_o, "flow": flow_o}, index=idx)


def xirr(dates: pd.DatetimeIndex, flows: np.ndarray) -> float | None:
    """Money-weighted annual return: the rate that makes deposits (negative) and the end value net to zero."""
    t = (dates - dates[0]).days.to_numpy() / 365.25

    def npv(r):
        return float(np.sum(flows / (1 + r) ** t))
    lo, hi = -0.99, 10.0
    if npv(lo) * npv(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def summarize(sim: pd.DataFrame) -> dict:
    v, inv = sim["value"], sim["invested"]
    fl = sim["flow"]
    nz = fl[fl > 0]
    dates = nz.index.append(pd.DatetimeIndex([v.index[-1]]))
    flows = np.r_[-nz.to_numpy(), v.iloc[-1]]
    short = v - inv
    me = sim.resample("ME").last()
    nav = sim["nav"][sim["invested"] > 0]
    dd = drawdown_info(nav)
    return {
        "invested": _f(inv.iloc[-1], 2), "value": _f(v.iloc[-1], 2), "gain": _f(v.iloc[-1] - inv.iloc[-1], 2),
        "gain_pct": _f(v.iloc[-1] / inv.iloc[-1] - 1) if inv.iloc[-1] else None,
        "multiple": _f(v.iloc[-1] / inv.iloc[-1], 2) if inv.iloc[-1] else None,
        "irr": _f(xirr(dates, flows)), "twr": _f(_cagr(nav)),
        "max_drawdown": dd["max_drawdown"], "dd_peak": dd["peak"], "dd_trough": dd["trough"], "dd_recovered": dd["recovered"],
        "max_drop_usd": _f((v - v.cummax()).min(), 2),
        "worst_vs_invested": _f(short.min(), 2), "worst_vs_invested_date": _iso(short.idxmin()),
        "months_below_invested": int((me["value"] < me["invested"]).sum()), "months": int(len(me)),
        "deposits": int((fl > 0).sum()),
    }


def yearly_table(sim: pd.DataFrame) -> list[dict]:
    rows, prev_val, prev_inv = [], 0.0, 0.0
    for y, g in sim.groupby(sim.index.year):
        val, inv = g["value"].iloc[-1], g["invested"].iloc[-1]
        added = inv - prev_inv
        rows.append({"year": int(y), "added": _f(added, 2), "invested": _f(inv, 2), "value": _f(val, 2),
                     "market_gain": _f(val - prev_val - added, 2), "total_gain": _f(val - inv, 2)})
        prev_val, prev_inv = val, inv
    return rows


# ------------------------------------------------------------------ projection (Monte Carlo)

def project(monthly: np.ndarray, initial: float, amount: float, freq: str, step_up: float, years: int,
            inflation: float, goal: float | None, assumption: str, exp_return: float, exp_vol: float,
            sims: int = 5000, seed: int = 7) -> dict:
    """Simulated future values. Historical = 12-month block bootstrap of the portfolio's own monthly
    returns (keeps momentum and crash clustering). Custom = lognormal with the given median yearly
    return and volatility. Contributions are converted to a monthly equivalent and added at month end."""
    H = years * 12
    rng = np.random.default_rng(seed)
    if assumption == "historical":
        if len(monthly) < 36:
            raise DataError("The portfolio needs at least 3 years of shared history for a historical projection. "
                            "Use a custom return assumption instead.")
        block = 12
        nb = math.ceil(H / block)
        starts = rng.integers(0, len(monthly) - block + 1, size=(sims, nb))
        R = monthly[starts[..., None] + np.arange(block)].reshape(sims, -1)[:, :H]
    else:
        mu = math.log(1 + exp_return) / 12
        sd = exp_vol / math.sqrt(12)
        R = np.expm1(rng.normal(mu, sd, size=(sims, H)))
    c_month = amount * FREQ[freq] / 12
    step = (1 + step_up) ** (np.arange(H) // 12)
    G = np.cumprod(1 + R, axis=1)                    # growth of $1 invested at the start
    # Value of the contribution stream with c = 1 per month: S_t = S_{t-1}(1+r_t) + step_t
    S = np.empty_like(G)
    acc = np.zeros(sims)
    for t in range(H):
        acc = acc * (1 + R[:, t]) + step[t]
        S[:, t] = acc
    V = initial * G + c_month * S
    invested = initial + c_month * np.cumsum(step)
    defl = (1 + inflation) ** (np.arange(1, H + 1) / 12)
    today = pd.Timestamp(date.today())
    pts = list(range(11, H, 12)) if H >= 12 else [H - 1]
    if pts[-1] != H - 1:
        pts.append(H - 1)
    qs = (10, 25, 50, 75, 90)
    P = np.percentile(V[:, pts], qs, axis=0)
    band = []
    for j, t in enumerate(pts):
        band.append({"time": _iso(today + pd.DateOffset(months=t + 1)), "year": round((t + 1) / 12, 2),
                     "invested": _f(invested[t], 0), **{f"p{q}": _f(P[i, j], 0) for i, q in enumerate(qs)},
                     **{f"r{q}": _f(P[i, j] / defl[t], 0) for i, q in enumerate(qs)}})
    final = V[:, -1]
    ann = np.power(G[:, -1], 1 / years) - 1
    out = {
        "years": years, "sims": sims, "assumption": assumption, "band": band,
        "invested": _f(invested[-1], 0), "inflation": inflation,
        "final": {f"p{q}": _f(np.percentile(final, q), 0) for q in qs},
        "final_real": {f"p{q}": _f(np.percentile(final, q) / defl[-1], 0) for q in qs},
        "annual_return": {f"p{q}": _f(np.percentile(ann, q)) for q in qs},
        "prob_loss": _f((final < invested[-1]).mean()),
        "prob_double": _f((final >= 2 * invested[-1]).mean()),
    }
    if goal and goal > 0:
        goal_nom = goal * defl[-1]
        need = np.maximum((goal_nom - initial * G[:, -1]) / S[:, -1], 0)   # per-path monthly amount that hits the goal
        per = 12 / FREQ[freq]
        out["goal"] = {
            "target_today": _f(goal, 0), "target_nominal": _f(goal_nom, 0),
            "probability": _f((final >= goal_nom).mean()),
            "need_50": _f(np.percentile(need, 50) * per, 2), "need_75": _f(np.percentile(need, 75) * per, 2),
            "need_90": _f(np.percentile(need, 90) * per, 2),
        }
    return out


# ------------------------------------------------------------------ portfolio plan

def _num(d, k, default, lo=None, hi=None):
    try:
        v = float(d.get(k, default))
    except (TypeError, ValueError):
        raise DataError(f"'{k}' must be a number")
    if math.isnan(v) or (lo is not None and v < lo) or (hi is not None and v > hi):
        raise DataError(f"'{k}' must be between {lo} and {hi}")
    return v


def plan(body: dict) -> dict:
    holds = body.get("holdings") or []
    if not holds:
        raise DataError("Add at least one holding to the portfolio")
    if len(holds) > 25:
        raise DataError("A portfolio can hold up to 25 assets")
    syms = [clean_symbol(h.get("symbol")) for h in holds]
    if len(set(syms)) != len(syms):
        raise DataError("Each ticker can appear only once")
    w = np.array([_num(h, "weight", 0, 0, 100) for h in holds])
    if w.sum() <= 0:
        raise DataError("Weights must add up to more than 0%")
    if abs(w.sum() - 100) > 0.5:
        raise DataError(f"Weights add up to {w.sum():.1f}%. Make them total 100%.")
    w = w / w.sum()
    initial = _num(body, "initial", 0, 0, 1e9)
    amount = _num(body, "amount", 0, 0, 1e8)
    freq = body.get("frequency", "monthly")
    if freq not in FREQ:
        raise DataError("Frequency must be weekly, every 2 weeks, monthly or quarterly")
    if initial <= 0 and amount <= 0:
        raise DataError("Enter a starting amount or a recurring amount")
    step_up = _num(body, "step_up", 0, 0, 50) / 100
    fee = _num(body, "fee", 0, 0, 5) / 100
    rebalance = body.get("rebalance", "annual")
    years = int(_num(body, "years", 20, 1, 50))
    inflation = _num(body, "inflation", 3, 0, 20) / 100
    goal = _num(body, "goal", 0, 0, 1e11)
    assumption = body.get("assumption", "historical")
    exp_return = _num(body, "exp_return", 8, -20, 50) / 100
    exp_vol = _num(body, "exp_vol", 15, 1, 150) / 100

    series = {s: prices(s) for s in syms}
    spy = prices(BENCH)
    starts = {s: x.index[0] for s, x in series.items()}
    start = max([*starts.values(), spy.index[0]])
    limiter = max(starts, key=starts.get)
    # Why the backtest starts when it does, shown under the results.
    reason = (f"{limiter} has prices from {starts[limiter]:%b %Y}" if starts[limiter] >= spy.index[0]
              else f"S&P 500 fund data (SPY) starts {spy.index[0]:%b %Y}")
    req = body.get("start")
    if req and str(req) != "max":
        try:
            chosen = pd.Timestamp(f"{int(req)}-01-01")
        except ValueError:
            raise DataError("Start year must be a year such as 2010")
        if chosen > start:
            start, reason = chosen, f"you chose to start in {int(req)}"
    px = pd.concat(series, axis=1).sort_index().ffill()
    px = px[px.index >= start].dropna()
    if len(px) < 60:
        raise DataError("Not enough shared history for these holdings from that start year")
    bpx = spy.reindex(px.index.union(spy.index)).ffill().reindex(px.index).to_frame()
    sim = simulate(px, w, initial, amount, freq, step_up, rebalance, fee)
    bsim = simulate(bpx, np.array([1.0]), initial, amount, freq, step_up, "none", 0.0)
    nav = sim["nav"][sim["invested"] > 0]
    monthly = nav.resample("ME").last().pct_change().dropna().to_numpy()
    proj = project(monthly, initial, amount, freq, step_up, years, inflation, goal or None,
                   assumption, exp_return, exp_vol)
    mret = px.resample("ME").last().pct_change().dropna()
    corr = mret.corr().round(2) if len(syms) > 1 and len(mret) >= 12 else None
    asset_stats = []
    for s, wt in zip(syms, w):
        x = px[s]
        asset_stats.append({"symbol": s, "name": display_name(s), "weight": _f(wt), "history_from": _iso(starts[s]),
                            "cagr": _f(_cagr(x)), "volatility": _f(x.pct_change().std() * math.sqrt(_ppy(x))),
                            "max_drawdown": _f((x / x.cummax() - 1).min())})
    weekly = sim.resample("W-FRI").last().dropna()
    bweekly = bsim.resample("W-FRI").last().dropna()
    warnings = []
    span = (px.index[-1] - px.index[0]).days / 365.25
    if span < 15:
        warnings.append(f"The backtest covers only {span:.1f} years ({reason}). "
                        "One market period dominates every number here.")
    med = proj["annual_return"]["p50"]
    if assumption == "historical" and med is not None and med > 0.13:
        warnings.append(f"The historical projection assumes the future repeats a stretch that returned about "
                        f"{med * 100:.0f}% a year. Very few assets keep that up for decades; also run a custom "
                        "assumption (for example 7% a year) to see a cautious case.")
    return {
        "warnings": warnings,
        "start": _iso(px.index[0]), "end": _iso(px.index[-1]), "start_reason": reason,
        "settings": {"initial": initial, "amount": amount, "frequency": freq, "step_up": step_up, "fee": fee,
                     "rebalance": rebalance, "per_year": FREQ[freq]},
        "summary": summarize(sim), "bench_summary": summarize(bsim), "bench": BENCH_NAME,
        "portfolio_stats": stats(nav, spy),
        "assets": asset_stats,
        "correlation": {"symbols": syms, "matrix": corr.values.tolist()} if corr is not None else None,
        "yearly": yearly_table(sim),
        "series": {
            "value": [{"time": _iso(t), "value": _f(v, 2)} for t, v in weekly["value"].items()],
            "invested": [{"time": _iso(t), "value": _f(v, 2)} for t, v in weekly["invested"].items()],
            "bench": [{"time": _iso(t), "value": _f(v, 2)} for t, v in bweekly["value"].items()],
        },
        "projection": proj,
    }


# ------------------------------------------------------------------ logos

LOGO_URL = "https://financialmodelingprep.com/image-stock/{}.png"   # free, no key; 404 when unknown
LOGO_MISS_TTL = 7 * 86400


def _tile(raw: bytes) -> bytes:
    """Square 128px logo tile. White-on-transparent logos get a dark plate, others a white one;
    fully opaque logos keep their own background colour around the edges."""
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    a = np.asarray(im).astype(float)
    vis = a[..., 3] > 50
    opaque = vis.mean() > 0.97
    if opaque:
        plate = tuple(int(x) for x in a[0, 0, :3])
    else:
        lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])[vis].mean() if vis.any() else 0
        plate = (35, 42, 52) if lum > 200 else (255, 255, 255)
    size, pad = 128, 0 if opaque else 16
    im.thumbnail((size - 2 * pad, size - 2 * pad), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), plate + (255,))
    out.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    buf = io.BytesIO()
    out.convert("RGB").save(buf, "PNG", optimize=True)
    return buf.getvalue()


def logo(symbol: str) -> bytes | None:
    """Logo tile (PNG) for a ticker, built from the raw logo and cached. None when no logo exists."""
    sym = clean_symbol(symbol)
    tile = _file("logo_tiles", sym, "png")
    if tile.exists():
        return tile.read_bytes()
    raw = _raw_logo(sym)
    if raw is None:
        return None
    try:
        data = _tile(raw)
    except Exception:          # unreadable image: serve it as delivered
        return raw
    tile.parent.mkdir(parents=True, exist_ok=True)
    tile.write_bytes(data)
    return data


def _raw_logo(sym: str) -> bytes | None:
    remote = sym.replace("-USD", "USD") if sym.endswith("-USD") else sym
    path, miss = _file("logos", sym, "png"), _file("logos", sym, "none")
    with _lock("logo:" + sym):
        if path.exists():
            return path.read_bytes()
        if miss.exists() and time.time() - miss.stat().st_mtime < LOGO_MISS_TTL:
            return None
        import requests
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            r = requests.get(LOGO_URL.format(remote), timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        except requests.RequestException:
            return None                                  # offline: try again next time
        if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/") and len(r.content) > 100:
            path.write_bytes(r.content)
            return r.content
        if r.status_code == 404:                        # remember real misses only, not rate limits
            miss.touch()
        return None


# ------------------------------------------------------------------ A-Z directory

ETFS = [
    ("VOO", "Vanguard S&P 500 ETF", "US large companies"), ("SPY", "SPDR S&P 500 ETF Trust", "US large companies"),
    ("IVV", "iShares Core S&P 500 ETF", "US large companies"), ("SPLG", "SPDR Portfolio S&P 500 ETF", "US large companies"),
    ("RSP", "Invesco S&P 500 Equal Weight ETF", "US large companies"), ("DIA", "SPDR Dow Jones Industrial Average ETF", "US large companies"),
    ("VTI", "Vanguard Total Stock Market ETF", "US total market"), ("ITOT", "iShares Core S&P Total US Stock Market ETF", "US total market"),
    ("SCHB", "Schwab US Broad Market ETF", "US total market"), ("SCHX", "Schwab US Large-Cap ETF", "US large companies"),
    ("QQQ", "Invesco QQQ Trust (Nasdaq 100)", "US growth"), ("QQQM", "Invesco Nasdaq 100 ETF", "US growth"),
    ("VUG", "Vanguard Growth ETF", "US growth"), ("SCHG", "Schwab US Large-Cap Growth ETF", "US growth"),
    ("MGK", "Vanguard Mega Cap Growth ETF", "US growth"), ("SPYG", "SPDR Portfolio S&P 500 Growth ETF", "US growth"),
    ("VOOG", "Vanguard S&P 500 Growth ETF", "US growth"), ("VTV", "Vanguard Value ETF", "US value"),
    ("SPYV", "SPDR Portfolio S&P 500 Value ETF", "US value"), ("VOOV", "Vanguard S&P 500 Value ETF", "US value"),
    ("VO", "Vanguard Mid-Cap ETF", "US mid and small"), ("IJH", "iShares Core S&P Mid-Cap ETF", "US mid and small"),
    ("VB", "Vanguard Small-Cap ETF", "US mid and small"), ("IJR", "iShares Core S&P Small-Cap ETF", "US mid and small"),
    ("IWM", "iShares Russell 2000 ETF", "US mid and small"),
    ("SCHD", "Schwab US Dividend Equity ETF", "Dividend"), ("VIG", "Vanguard Dividend Appreciation ETF", "Dividend"),
    ("VYM", "Vanguard High Dividend Yield ETF", "Dividend"), ("DGRO", "iShares Core Dividend Growth ETF", "Dividend"),
    ("JEPI", "JPMorgan Equity Premium Income ETF", "Income"), ("JEPQ", "JPMorgan Nasdaq Equity Premium Income ETF", "Income"),
    ("VT", "Vanguard Total World Stock ETF", "World"), ("ACWI", "iShares MSCI ACWI ETF", "World"),
    ("VXUS", "Vanguard Total International Stock ETF", "Outside the US"), ("VEA", "Vanguard FTSE Developed Markets ETF", "Outside the US"),
    ("IEFA", "iShares Core MSCI EAFE ETF", "Outside the US"), ("EFA", "iShares MSCI EAFE ETF", "Outside the US"),
    ("VWO", "Vanguard FTSE Emerging Markets ETF", "Emerging markets"), ("IEMG", "iShares Core MSCI Emerging Markets ETF", "Emerging markets"),
    ("EEM", "iShares MSCI Emerging Markets ETF", "Emerging markets"), ("VGK", "Vanguard FTSE Europe ETF", "Outside the US"),
    ("EWJ", "iShares MSCI Japan ETF", "Outside the US"), ("INDA", "iShares MSCI India ETF", "Emerging markets"),
    ("MCHI", "iShares MSCI China ETF", "Emerging markets"),
    ("XLK", "Technology Select Sector SPDR", "Sector"), ("VGT", "Vanguard Information Technology ETF", "Sector"),
    ("SMH", "VanEck Semiconductor ETF", "Sector"), ("SOXX", "iShares Semiconductor ETF", "Sector"),
    ("XLF", "Financial Select Sector SPDR", "Sector"), ("XLV", "Health Care Select Sector SPDR", "Sector"),
    ("XLE", "Energy Select Sector SPDR", "Sector"), ("XLY", "Consumer Discretionary Select Sector SPDR", "Sector"),
    ("XLP", "Consumer Staples Select Sector SPDR", "Sector"), ("XLI", "Industrial Select Sector SPDR", "Sector"),
    ("XLU", "Utilities Select Sector SPDR", "Sector"), ("VNQ", "Vanguard Real Estate ETF", "Real estate"),
    ("ARKK", "ARK Innovation ETF", "Thematic"),
    ("BND", "Vanguard Total Bond Market ETF", "Bonds"), ("AGG", "iShares Core US Aggregate Bond ETF", "Bonds"),
    ("BNDX", "Vanguard Total International Bond ETF", "Bonds"), ("TLT", "iShares 20+ Year Treasury Bond ETF", "Bonds"),
    ("IEF", "iShares 7-10 Year Treasury Bond ETF", "Bonds"), ("SHY", "iShares 1-3 Year Treasury Bond ETF", "Bonds"),
    ("TIP", "iShares TIPS Bond ETF", "Bonds"), ("LQD", "iShares iBoxx Investment Grade Corporate Bond ETF", "Bonds"),
    ("HYG", "iShares iBoxx High Yield Corporate Bond ETF", "Bonds"), ("SGOV", "iShares 0-3 Month Treasury Bond ETF", "Cash-like"),
    ("BIL", "SPDR Bloomberg 1-3 Month T-Bill ETF", "Cash-like"),
    ("GLD", "SPDR Gold Shares", "Gold and metals"), ("IAU", "iShares Gold Trust", "Gold and metals"),
    ("GLDM", "SPDR Gold MiniShares", "Gold and metals"), ("SLV", "iShares Silver Trust", "Gold and metals"),
    ("IBIT", "iShares Bitcoin Trust ETF", "Crypto funds"), ("FBTC", "Fidelity Wise Origin Bitcoin Fund", "Crypto funds"),
    ("ETHA", "iShares Ethereum Trust ETF", "Crypto funds"),
]
CRYPTO = [
    ("BTC-USD", "Bitcoin"), ("ETH-USD", "Ethereum"), ("BNB-USD", "BNB"), ("SOL-USD", "Solana"), ("XRP-USD", "XRP"),
    ("ADA-USD", "Cardano"), ("DOGE-USD", "Dogecoin"), ("TRX-USD", "TRON"), ("AVAX-USD", "Avalanche"),
    ("DOT-USD", "Polkadot"), ("LINK-USD", "Chainlink"), ("LTC-USD", "Litecoin"), ("BCH-USD", "Bitcoin Cash"),
    ("XLM-USD", "Stellar"), ("ATOM-USD", "Cosmos"), ("UNI7083-USD", "Uniswap"), ("NEAR-USD", "NEAR Protocol"),
    ("AAVE-USD", "Aave"), ("ETC-USD", "Ethereum Classic"), ("XMR-USD", "Monero"), ("HBAR-USD", "Hedera"),
    ("ALGO-USD", "Algorand"), ("FIL-USD", "Filecoin"),
]
GLOBAL_STOCKS = [
    ("TSM", "Taiwan Semiconductor"), ("ASML", "ASML Holding"), ("NVO", "Novo Nordisk"), ("SAP", "SAP"),
    ("TM", "Toyota Motor"), ("SONY", "Sony Group"), ("SHOP", "Shopify"), ("ARM", "Arm Holdings"),
    ("MELI", "MercadoLibre"), ("SPOT", "Spotify"), ("BABA", "Alibaba"), ("NVS", "Novartis"), ("AZN", "AstraZeneca"),
    ("SHEL", "Shell"), ("BP", "BP"), ("UL", "Unilever"), ("HSBC", "HSBC Holdings"), ("BHP", "BHP Group"),
    ("RY", "Royal Bank of Canada"), ("TD", "Toronto-Dominion Bank"),
]
_dir_cache: list[dict] | None = None


def directory() -> list[dict]:
    """Browsable list for the A-Z view: S&P 500 members, popular ETFs, large non-US stocks, top crypto."""
    global _dir_cache
    if _dir_cache is None:
        rows = []
        try:
            m = pd.read_csv(ROOT / "data" / "sp500_members.csv")
            rows += [{"symbol": str(r.Symbol).replace(".", "-"), "name": r.Security, "type": "Stock",
                      "group": r["GICS Sector"], "index": "S&P 500"} for _, r in m.iterrows()]
        except (OSError, KeyError):
            pass
        rows += [{"symbol": s, "name": n, "type": "Stock", "group": "Outside the US", "index": ""} for s, n in GLOBAL_STOCKS]
        rows += [{"symbol": s, "name": n, "type": "ETF", "group": g, "index": ""} for s, n, g in ETFS]
        rows += [{"symbol": s, "name": n, "type": "Crypto", "group": "Cryptocurrency", "index": ""} for s, n in CRYPTO]
        seen, out = set(), []
        for r in rows:
            if r["symbol"] not in seen:
                seen.add(r["symbol"])
                out.append(r)
        _dir_cache = sorted(out, key=lambda r: r["symbol"])
    return _dir_cache


# ------------------------------------------------------------------ Top 10 by scorecard

RANKINGS = CACHE / "rankings.json"
RANK_TTL = 24 * 3600
RANK_MIN_YEARS = 3              # same minimum history Morningstar requires for a rating
RANK_WORKERS = 6
_rank = {"running": False, "done": 0, "total": 0, "started": None, "rows": {}, "updated": None}
_rank_lock = threading.Lock()


def _score_row(item: dict, min_years: float = RANK_MIN_YEARS) -> dict | None:
    """Analyze one asset and keep only what the ranking table needs."""
    try:
        a = analyze(item["symbol"])
    except Exception:          # bad or missing data for one ticker never stops the run
        return None
    sc, w, full = a["scorecard"], a["window"], a["stats"]
    if sc["overall"] is None or (full["years"] or 0) < min_years:
        return None
    aw, bw = w["asset"], w["bench"]
    return {"symbol": a["symbol"], "name": a["profile"]["name"] or item.get("name") or a["symbol"],
            "type": item.get("type") or a["kind"],
            "group": item.get("group") or "", "score": sc["overall"], "grade": sc["grade"],
            "categories": [{"name": c["name"], "grade": c["grade"]} for c in sc["categories"]],
            "years": aw["years"], "history": full["years"], "cagr": aw["cagr"],
            "excess": None if aw["cagr"] is None or bw["cagr"] is None else _f(aw["cagr"] - bw["cagr"]),
            "max_drawdown": aw["max_drawdown"], "volatility": aw["volatility"], "sharpe": aw["sharpe"],
            "price": a["last_price"], "currency": a["profile"]["currency"]}


def _rank_run() -> None:
    from concurrent.futures import ThreadPoolExecutor
    items = directory()
    try:
        prices(BENCH)
        prices(RF_SYMBOL)
    except DataError:
        pass
    rows: dict[str, dict] = {}
    try:
        with ThreadPoolExecutor(RANK_WORKERS) as ex:
            for item, row in zip(items, ex.map(_score_row, items)):
                with _rank_lock:
                    _rank["done"] += 1
                    if row:
                        rows[item["symbol"]] = row
                        _rank["rows"] = dict(rows)
        updated = int(time.time() * 1000)
        RANKINGS.parent.mkdir(parents=True, exist_ok=True)
        RANKINGS.write_text(json.dumps({"updated": updated, "rows": rows}), encoding="utf-8")
        with _rank_lock:
            _rank.update(rows=rows, updated=updated)
    finally:
        with _rank_lock:
            _rank["running"] = False


def _rank_start() -> None:
    with _rank_lock:
        if _rank["running"]:
            return
        _rank.update(running=True, done=0, total=len(directory()), started=int(time.time() * 1000))
    threading.Thread(target=_rank_run, name="invest-rankings", daemon=True).start()


BENCH_FUND = "VOO"               # S&P 500 reference row pinned above every ranking table
_fav_cache: dict[str, tuple[float, dict | None]] = {}


def _ranked() -> dict[str, list[dict]]:
    """Rows per type, best first, each with its rank within the type."""
    with _rank_lock:
        rows = list(_rank["rows"].values())
    out = {}
    for t in ("Stock", "ETF", "Crypto"):
        xs = sorted((r for r in rows if r["type"] == t),
                    key=lambda r: (r["score"], r["sharpe"] or -9, r["cagr"] or -9), reverse=True)
        out[t] = [{**r, "rank": i + 1, "of": len(xs)} for i, r in enumerate(xs)]
    return out


def _row_for(sym: str, ranked: dict[str, list[dict]]) -> dict | None:
    """Ranking row for any ticker: from the daily ranking, else scored now (kept for an hour)."""
    for xs in ranked.values():
        for r in xs:
            if r["symbol"] == sym:
                return r
    hit = _fav_cache.get(sym)
    if hit and time.time() - hit[0] < PRICE_TTL:
        return hit[1]
    row = _score_row({"symbol": sym}, min_years=0)
    _fav_cache[sym] = (time.time(), row)
    return row


def benchmark_row(ranked: dict[str, list[dict]] | None = None) -> dict | None:
    r = _row_for(BENCH_FUND, ranked if ranked is not None else _ranked())
    return {**r, "name": "S&P 500 (Vanguard S&P 500 ETF)"} if r else None


def top10(n: int = 10, only: str | None = None) -> dict:
    """Best overall scorecard per asset type (n = 0 for the whole list). Scores the whole A-Z list in the
    background once a day; while a run is going, the last finished (or the partial first) ranking is shown."""
    with _rank_lock:
        if not _rank["rows"] and RANKINGS.exists():
            try:
                d = json.loads(RANKINGS.read_text(encoding="utf-8"))
                _rank.update(rows=d["rows"], updated=d["updated"])
            except (OSError, ValueError, KeyError):
                pass
        stale = _rank["updated"] is None or time.time() * 1000 - _rank["updated"] > RANK_TTL * 1000
    if stale:
        _rank_start()
    with _rank_lock:
        state = {k: _rank[k] for k in ("running", "done", "total", "updated")}
    ranked = _ranked()
    lists = {t: {"scored": len(xs), "top": (xs if n == 0 else xs[:n]) if (only is None or only == t) else []}
             for t, xs in ranked.items()}
    return {**state, "min_years": RANK_MIN_YEARS, "universe": len(directory()), "lists": lists,
            "benchmark": benchmark_row(ranked)}


# ------------------------------------------------------------------ favorites

FAVORITES = CACHE / "favorites.json"


def load_favorites() -> list[str]:
    try:
        return [clean_symbol(s) for s in json.loads(FAVORITES.read_text(encoding="utf-8"))]
    except (OSError, ValueError, DataError, TypeError):
        return []


def save_favorites(symbols) -> list[str]:
    if not isinstance(symbols, list):
        raise DataError("Favorites must be a list of tickers")
    out = []
    for s in symbols[:200]:
        s = clean_symbol(str(s))
        if s not in out:
            out.append(s)
    FAVORITES.parent.mkdir(parents=True, exist_ok=True)
    FAVORITES.write_text(json.dumps(out), encoding="utf-8")
    return out


def favorites() -> dict:
    """Saved favorites with the same columns as the ranking table (best score first)."""
    syms = load_favorites()
    ranked = _ranked()
    rows = [r for r in (_row_for(s, ranked) for s in syms) if r]
    missing = [s for s in syms if s not in {r["symbol"] for r in rows}]
    rows.sort(key=lambda r: (r["score"], r["sharpe"] or -9), reverse=True)
    return {"symbols": syms, "rows": rows, "missing": missing, "benchmark": benchmark_row(ranked)}


# ------------------------------------------------------------------ saved portfolio

PORTFOLIO = CACHE / "portfolio.json"
DEFAULT_PORTFOLIO = {"holdings": [], "settings": {
    "initial": 1000, "amount": 200, "frequency": "monthly", "step_up": 0, "fee": 0, "rebalance": "annual",
    "start": "max", "years": 20, "inflation": 3, "goal": 0, "assumption": "historical", "exp_return": 8, "exp_vol": 15}}


def load_portfolio() -> dict:
    try:
        d = json.loads(PORTFOLIO.read_text(encoding="utf-8"))
        return {"holdings": d.get("holdings", []), "settings": {**DEFAULT_PORTFOLIO["settings"], **d.get("settings", {})}}
    except (OSError, ValueError):
        return json.loads(json.dumps(DEFAULT_PORTFOLIO))


def save_portfolio(d: dict) -> dict:
    holds = []
    for h in (d.get("holdings") or [])[:25]:
        sym = clean_symbol(h.get("symbol"))
        holds.append({"symbol": sym, "name": str(h.get("name") or sym)[:120],
                      "type": str(h.get("type") or "")[:20], "weight": _num(h, "weight", 0, 0, 100)})
    allowed = DEFAULT_PORTFOLIO["settings"].keys()
    settings = {k: v for k, v in (d.get("settings") or {}).items() if k in allowed and isinstance(v, (int, float, str))}
    out = {"holdings": holds, "settings": {**DEFAULT_PORTFOLIO["settings"], **settings}}
    PORTFOLIO.parent.mkdir(parents=True, exist_ok=True)
    PORTFOLIO.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out
