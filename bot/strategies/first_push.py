"""First push: a Nasdaq day trade on the 5-minute chart (US100Cash). DEMO forward test.
Research: results/ROUND157_PLAN.md, tools/round157.py (entry E0). Checked against it by tools/push_check.py.

New York time. One trade a day at most:
  range   average high-low range of the last avg_days full sessions (09:30-15:55).
  entry   the first 5-minute candle that closes push x range or more away from today's 09:30 open: buy above it, sell below it.
          The candle must close by 14:30. If the bot starts after that candle, there is no trade that day.
  stop    stop_atr x ATR(14) of the 5-minute chart (Wilder average). Target: target_r x the stop.
  exit    flat at 15:55 (exit_signal).
No trades on US stock market holidays and half days: the session is short, so the 15:55 exit would never come that day.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

import numpy as np
import pandas as pd

from ..config import TIMEFRAME_MINUTES, StrategyCfg
from ..strategy import LONG, SHORT, Signal, atr, flat

DEFAULTS = {"push": 0.35, "avg_days": 14, "stop_atr": 2.0, "target_r": 5.0, "open_min": 570, "last_min": 870, "close_min": 955, "server_tz": "Europe/Athens"}


def _p(scfg: StrategyCfg) -> dict:
    return {**DEFAULTS, **scfg.params}


@lru_cache(maxsize=64)
def _short_days(year: int) -> frozenset:
    """US stock market holidays and half days of one year, and December 31, when XM closes the index early."""
    def nth(month, weekday, n):
        d = date(year, month, 1)
        return d + timedelta((weekday - d.weekday()) % 7 + 7 * (n - 1))

    def seen(d):                                             # a Saturday holiday is kept on Friday, a Sunday one on Monday
        return d + timedelta({5: -1, 6: 1}.get(d.weekday(), 0))
    a, b, c = year % 19, year // 100, year % 100             # Easter Sunday
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    easter = date(year, (h + k - 7 * m + 114) // 31, (h + k - 7 * m + 114) % 31 + 1)
    last_may = date(year, 5, 31)
    thanks = nth(11, 3, 4)
    out = {nth(1, 0, 3), nth(2, 0, 3), easter - timedelta(2), last_may - timedelta(last_may.weekday()), seen(date(year, 7, 4)), nth(9, 0, 1),
           thanks, thanks + timedelta(1), date(year, 7, 3), date(year, 12, 24), date(year, 12, 31), seen(date(year, 12, 25))}
    new_year = date(year, 1, 1)
    out.add(new_year + timedelta(1) if new_year.weekday() == 6 else new_year)
    if year >= 2022:
        out.add(seen(date(year, 6, 19)))
    return frozenset(out)


def warmup(scfg: StrategyCfg) -> int:
    return 7000              # about 25 trading days of 5-minute candles: 14 full sessions, also around holidays


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p, tf = _p(scfg), TIMEFRAME_MINUTES[scfg.timeframe]
    out = df.copy()
    out["atr"] = atr(out, scfg.atr_period)
    ny = out.index.tz_localize(p["server_tz"], ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York").tz_localize(None)
    mins = np.nan_to_num(np.asarray(ny.hour * 60 + ny.minute, float), nan=-1).astype(int)
    out["ny_min"], sig = mins, np.zeros(len(out), int)
    s0, s1 = int(p["open_min"]), int(p["close_min"])
    pos = np.flatnonzero((mins >= s0) & (mins < s1))
    if len(pos):
        o, h, lo, c = (out[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        day = ny.values.astype("datetime64[D]")[pos]
        cut = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
        ranges: list[float] = []                             # full sessions so far
        n = int(p["avg_days"])
        for a, z in zip(cut, np.r_[cut[1:], len(pos)]):
            i = pos[a:z]
            if mins[i[0]] == s0:
                d = day[a].astype(date)
                if len(ranges) >= n and d not in _short_days(d.year):
                    away = c[i] - o[i[0]]
                    hit = np.flatnonzero((np.abs(away) >= float(p["push"]) * np.mean(ranges[-n:])) & (mins[i] + tf <= int(p["last_min"])))
                    if len(hit):
                        sig[i[hit[0]]] = LONG if away[hit[0]] > 0 else SHORT
                if len(i) > 0.8 * (s1 - s0) / tf:
                    ranges.append(h[i].max() - lo[i].min())
    out["push_sig"] = sig
    return out


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg) -> Signal:
    last, p = ind_window.iloc[-1], _p(scfg)
    d, a = int(last["push_sig"]), float(last["atr"])
    if d == 0 or not np.isfinite(a) or a <= 0:
        return flat()
    sl = float(p["stop_atr"]) * a
    return Signal(LONG if d > 0 else SHORT, float(last["close"]), sl, float(p["target_r"]) * sl, a, f"first push {'up' if d > 0 else 'down'} from the New York open")


def exit_signal(ind_window: pd.DataFrame, scfg: StrategyCfg, direction: int, bars_held: int) -> bool:
    """Flat at 15:55 New York, or at the first candle after it if the bot was away."""
    p, m = _p(scfg), int(ind_window["ny_min"].iloc[-1])
    return m >= 0 and (m + TIMEFRAME_MINUTES[scfg.timeframe] >= int(p["close_min"]) or m < int(p["open_min"]))
