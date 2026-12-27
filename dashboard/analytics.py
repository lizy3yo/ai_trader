"""Performance analytics for backtest and live trade lists (fixed-size dollars, no compounding)."""
from __future__ import annotations

import math
import numpy as np
import pandas as pd

from . import registry

START = "2017-01-01"
PERIODS = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"),
           "2025-26": ("2025-01-01", "2027-01-01")}

_bt_cache: dict[str, tuple[float, pd.DataFrame]] = {}


def backtest_trades(key: str) -> pd.DataFrame:
    """Backtest trades with R = pnl / intended risk (so they can be re-scaled to any account)."""
    p = registry.backtest_csv(key)
    if not p.exists():
        return pd.DataFrame(columns=["open_time", "close_time", "direction", "R"])
    mtime = p.stat().st_mtime
    hit = _bt_cache.get(key)
    if hit and hit[0] == mtime:
        return hit[1]
    t = pd.read_csv(p, parse_dates=["open_time", "close_time"])
    t = t[(t["mode"] == "backtest") & (t["close_time"] >= START) & (t["risk_amount"] > 0)].copy()
    t["R"] = t["pnl"] / t["risk_amount"]
    t = t[["open_time", "close_time", "direction", "R"]].sort_values("close_time").reset_index(drop=True)
    _bt_cache[key] = (mtime, t)
    return t


def _f(x, nd=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    return round(float(x), nd)


def metrics(close_time: pd.Series, usd: pd.Series, capital: float,
            start: str | None = None, end: str | None = None) -> dict:
    """Industry-standard statistics for a list of closed trades in dollars."""
    n = len(usd)
    if n == 0:
        return {"trades": 0}
    ct = pd.to_datetime(close_time).reset_index(drop=True)
    u = pd.Series(usd).astype(float).reset_index(drop=True)
    first = pd.Timestamp(start) if start else ct.min()
    last = pd.Timestamp(end) if end else ct.max()
    months_idx = pd.period_range(first.to_period("M"), last.to_period("M"), freq="M")
    monthly = u.groupby(ct.dt.to_period("M")).sum().reindex(months_idx, fill_value=0.0)
    years = max(len(months_idx) / 12.0, 1 / 12)
    wins, losses = u[u > 0], u[u <= 0]
    gp, gl = wins.sum(), -losses.sum()
    eq = capital + u.cumsum()
    peak = np.maximum.accumulate(np.concatenate([[capital], eq.values]))[1:]
    dd = eq.values - peak
    max_dd = float(dd.min()) if len(dd) else 0.0
    max_dd_pct = float((dd / peak).min() * 100) if len(dd) else 0.0
    mret = monthly / capital
    sd = mret.std(ddof=1)
    down = mret[mret < 0]
    dsd = math.sqrt((down ** 2).sum() / max(len(mret), 1)) if len(down) else 0.0
    streak = cur = 0
    for v in u:
        cur = cur + 1 if v <= 0 else 0
        streak = max(streak, cur)
    net = float(u.sum())
    ann_ret = net / capital / years * 100
    return {
        "trades": n,
        "net_profit": _f(net),
        "return_pct": _f(net / capital * 100),
        "annual_return_pct": _f(ann_ret),
        "per_month": _f(monthly.mean()),
        "trades_per_month": _f(n / len(months_idx), 1),
        "win_rate": _f(len(wins) / n * 100, 1),
        "profit_factor": _f(gp / gl if gl > 0 else None),
        "expectancy": _f(u.mean()),
        "avg_win": _f(wins.mean() if len(wins) else None),
        "avg_loss": _f(losses.mean() if len(losses) else None),
        "payoff": _f(wins.mean() / -losses.mean() if len(wins) and len(losses) and losses.mean() < 0 else None),
        "largest_win": _f(u.max()),
        "largest_loss": _f(u.min()),
        "max_drawdown": _f(max_dd),
        "max_drawdown_pct": _f(max_dd_pct),
        "recovery_factor": _f(net / -max_dd if max_dd < 0 else None),
        "calmar": _f(ann_ret / -max_dd_pct if max_dd_pct < 0 else None),
        "sharpe": _f(mret.mean() / sd * math.sqrt(12) if sd and sd > 0 else None),
        "sortino": _f(mret.mean() / dsd * math.sqrt(12) if dsd > 0 else None),
        "months_up_pct": _f((monthly > 0).mean() * 100, 0),
        "best_month": _f(monthly.max()),
        "worst_month": _f(monthly.min()),
        "max_losing_streak": int(streak),
        "first": str(first.date()),
        "last": str(last.date()),
    }


def series(close_time: pd.Series, usd: pd.Series, capital: float) -> dict:
    """Daily equity + drawdown, monthly P&L and yearly P&L for charts."""
    if len(usd) == 0:
        return {"equity": [], "drawdown": [], "monthly": [], "yearly": []}
    ct = pd.to_datetime(close_time).reset_index(drop=True)
    u = pd.Series(usd).astype(float).reset_index(drop=True)
    daily = u.groupby(ct.dt.normalize()).sum().sort_index()
    eq = capital + daily.cumsum()
    peak = np.maximum(eq.cummax(), capital)
    dd = eq - peak
    monthly = u.groupby(ct.dt.to_period("M")).sum()
    yearly = u.groupby(ct.dt.year).sum()
    return {
        "equity": [{"time": d.strftime("%Y-%m-%d"), "value": round(v, 2)} for d, v in eq.items()],
        "drawdown": [{"time": d.strftime("%Y-%m-%d"), "value": round(v, 2)} for d, v in dd.items()],
        "monthly": [{"time": f"{p.year}-{p.month:02d}-01", "value": round(v, 2)} for p, v in monthly.items()],
        "yearly": [{"year": int(y), "value": round(v, 2)} for y, v in yearly.items()],
    }


def periods(close_time: pd.Series, usd: pd.Series) -> list[dict]:
    ct = pd.to_datetime(close_time).reset_index(drop=True)
    u = pd.Series(usd).astype(float).reset_index(drop=True)
    out = []
    last_month = ct.max().to_period("M") if len(ct) else None
    for name, (a, b) in PERIODS.items():
        m = (ct >= a) & (ct < b)
        months = pd.period_range(pd.Timestamp(a).to_period("M"),
                                 min(pd.Timestamp(b) - pd.Timedelta(days=1), ct.max() if len(ct) else pd.Timestamp(a)).to_period("M"),
                                 freq="M") if last_month is not None else []
        nm = max(len(months), 1)
        sub = u[m]
        out.append({"period": name, "trades": int(m.sum()), "net": _f(sub.sum()),
                    "per_month": _f(sub.sum() / nm), "per_trade": _f(sub.mean() if len(sub) else None),
                    "win_rate": _f((sub > 0).mean() * 100 if len(sub) else None, 1)})
    return out


def risk_dollars(key: str, capital: float) -> float:
    return capital * registry.base_settings(key)["risk_pct"] / 100.0


def backtest_report(capital: float, set_key: str = "income") -> dict:
    """Every strategy of one bot set and the set together, scaled to `capital` (each at its own risk per trade)."""
    out, parts = [], []
    end = None
    for s in registry.in_set(set_key):
        t = backtest_trades(s["key"])
        risk = risk_dollars(s["key"], capital)
        usd = t["R"] * risk
        tradable = capital >= s["min_capital"]
        if len(t):
            end = max(end, t["close_time"].max()) if end is not None else t["close_time"].max()
        entry = {**{k: s[k] for k in ("key", "name", "symbol", "timeframe", "style", "status",
                                       "rule", "evidence", "min_capital")},
                 "risk_per_trade": round(risk, 2), "risk_pct": registry.base_settings(s["key"])["risk_pct"], "tradable": tradable,
                 "metrics": metrics(t["close_time"], usd, capital, start=START),
                 "periods": periods(t["close_time"], usd),
                 "series": series(t["close_time"], usd, capital)}
        out.append(entry)
        if tradable and len(t):
            parts.append(pd.DataFrame({"close_time": t["close_time"], "usd": usd}))
    if parts:
        allt = pd.concat(parts).sort_values("close_time")
        port = {"metrics": metrics(allt["close_time"], allt["usd"], capital, start=START),
                "periods": periods(allt["close_time"], allt["usd"]),
                "series": series(allt["close_time"], allt["usd"], capital),
                "included": [s["key"] for s in out if s["tradable"]]}
    else:
        port = {"metrics": {"trades": 0}, "periods": [], "series": series([], [], capital), "included": []}
    return {"set": set_key, "set_name": registry.SET_BY_KEY[set_key]["name"], "capital": capital, "start": START, "end": str(end.date()) if end is not None else None,
            "strategies": out, "portfolio": port}
