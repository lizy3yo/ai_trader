"""Nasdaq volatility breakout (US100Cash, 1-minute bars) - Larry Williams style day trade, DEMO forward test.

Research: tools/vbo_exam.py, tools/vbo_robust.py, tools/vbo_money.py (results/daytrade/). US100 2017-2026 with XM
spreads: +0.12 x risk per trade, per-day luck score 4.4, every year positive; bot-style fill +0.11 (t 4.1).

Rule (New York time; cash session 09:30-15:55):
  levels  buy = today's 09:30 open + k x yesterday's session range, sell = open - k x range (k 0.5).
  entry   the first 1-minute bar of the session whose high reaches the buy level (or low reaches the sell level) ->
          market order at the next open. If both levels are touched in the same minute, no trade that day.
          One trade a day at most (after a stop-out, no new trade).
  stop    at today's 09:30 open price, but never further than 2 x (0.5 x the 14-session average range).
  exit    no target; flat at 15:55 NY (exit_signal).
params: k, server_tz, open_min, close_min, atr_n
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import StrategyCfg
from ..strategy import LONG, SHORT, Signal, flat

DEFAULTS = {"k": 0.5, "server_tz": "Europe/Athens", "open_min": 570, "close_min": 955, "atr_n": 14}


def _p(scfg: StrategyCfg) -> dict:
    return {**DEFAULTS, **scfg.params}


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p = _p(scfg)
    out = df.copy()
    ny = out.index.tz_localize(p["server_tz"], ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York").tz_localize(None)
    mins = np.asarray(ny.hour * 60 + ny.minute, dtype=float)
    out["ny_min"] = np.nan_to_num(mins, nan=-1.0)
    out["vb_sig"] = 0
    out["vb_sl"] = np.nan
    out["atr"] = np.nan
    s0, s1 = int(p["open_min"]), int(p["close_min"])
    insess = (mins >= s0) & (mins < s1)
    day = pd.Series(ny.normalize(), index=out.index)
    h, l, o = out["high"].to_numpy(), out["low"].to_numpy(), out["open"].to_numpy()
    sess = pd.DataFrame({"day": day[insess].to_numpy(), "h": h[insess], "l": l[insess], "o": o[insess]})
    if sess.empty:
        return out
    g = sess.groupby("day").agg(h=("h", "max"), l=("l", "min"), o=("o", "first"), n=("o", "size"))
    g["rng"] = g.h - g.l
    g["prev_rng"] = g.rng.shift(1)
    g["unit"] = 0.5 * g.rng.rolling(int(p["atr_n"])).mean().shift(1)
    k = float(p["k"])
    sig = np.zeros(len(out), int)
    sld = np.full(len(out), np.nan)
    unit_col = np.full(len(out), np.nan)
    sess_pos = np.flatnonzero(insess)
    by_day = pd.Series(sess_pos).groupby(day.to_numpy()[insess]).apply(np.asarray)
    for d_, row in g.iterrows():
        if not (np.isfinite(row.prev_rng) and np.isfinite(row.unit)) or row.unit <= 0:
            continue
        idx = by_day.get(d_)
        if idx is None:
            continue
        if len(idx) == 0 or mins[idx[0]] != s0:           # need the real 09:30 bar as the open
            continue
        o0 = o[idx[0]]
        bl, sl = o0 + k * row.prev_rng, o0 - k * row.prev_rng
        for i in idx:
            up, dn = h[i] >= bl, l[i] <= sl
            if up and dn:
                break
            if up or dn:
                if mins[i] + 1 >= s1:                     # touch in the last minute: no time to trade
                    break
                d = 1 if up else -1
                ref = out["close"].iat[i]
                dist = (ref - o0) if d > 0 else (o0 - ref)
                dist = min(max(dist, 0.1 * row.unit), 2 * row.unit)
                sig[i], sld[i], unit_col[i] = d, dist, row.unit
                break
    out["vb_sig"] = sig
    out["vb_sl"] = sld
    out["atr"] = unit_col
    return out


def warmup(scfg: StrategyCfg) -> int:
    return 24000            # ~17 days of 1-minute bars: 15 full sessions for the range average


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg) -> Signal:
    last = ind_window.iloc[-1]
    d = int(last["vb_sig"])
    if d == 0 or not np.isfinite(last["vb_sl"]) or last["vb_sl"] <= 0:
        return flat()
    sl = float(last["vb_sl"])
    return Signal(LONG if d > 0 else SHORT, float(last["close"]), sl, 50.0 * sl, float(last["atr"]),
                  f"Nasdaq volatility breakout ({'buy' if d > 0 else 'sell'} level touched)")


def exit_signal(ind_window: pd.DataFrame, scfg: StrategyCfg, direction: int, bars_held: int) -> bool:
    """Flat at 15:55 New York (after the bar that ends at 15:55, or any later bar before the next open)."""
    p = _p(scfg)
    m = int(ind_window["ny_min"].iloc[-1])
    end = m + 1
    return end >= int(p["close_min"]) or (0 <= m < int(p["open_min"]))
