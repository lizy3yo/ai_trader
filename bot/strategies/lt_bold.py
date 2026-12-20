"""Bold crypto trend entry: chase strength with a tight stop and jump straight back in after a stop-out. Longs only.

A campaign starts when a bar closes strong, above EMA(n):
  kelt   close crosses above EMA(n) + k x ATR
  brk    close crosses above the highest high of the last `bars` bars
  spike  one bar closes more than k x ATR above the previous close
Buy at the next open with a cfg.atr_sl_mult x ATR stop (ATR of the starting bar). If stopped while no bar has closed below
EMA(n), buy again after the next new closing high, up to `tries` more times. Out after a close below EMA(n).
Research: results/ROUND111_PLAN.md. params: entry, n, k, bars, tries
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import StrategyCfg
from ..strategy import atr, ema
from . import lt_common as C

DEFAULTS = {"entry": "kelt", "n": 24, "k": 2.0, "bars": 120, "tries": 5}


def _p(scfg: StrategyCfg) -> dict:
    return {**DEFAULTS, **scfg.params}


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p = _p(scfg)
    out = df.copy()
    c = out["close"]
    mid = ema(c, int(p["n"]))
    a = atr(out, scfg.atr_period)
    if p["entry"] == "kelt":
        on = c > mid + float(p["k"]) * a
    elif p["entry"] == "brk":
        on = c > out["high"].rolling(int(p["bars"])).max().shift(1)
    elif p["entry"] == "spike":
        on = c.diff() > float(p["k"]) * a.shift(1)
    else:
        raise ValueError(f"unknown entry {p['entry']!r}")
    on &= c > mid
    start = (on & ~on.shift(1, fill_value=False)).to_numpy()
    below = (c < mid).to_numpy()
    o, lo, cl, av = out["open"].to_numpy(), out["low"].to_numpy(), c.to_numpy(), a.to_numpy()
    n = len(out)
    sig, dist = np.zeros(n, dtype="int64"), av.copy()
    live = False                        # a campaign is running
    stop, peak, a0, left, buy = np.nan, np.nan, np.nan, 0, False
    for i in range(n):
        if live:
            if buy:                     # ordered on the previous close, filled at this open
                stop, buy = o[i] - scfg.atr_sl_mult * a0, False
            if np.isfinite(stop) and lo[i] <= stop:
                stop = np.nan
                if left == 0:
                    live = False
            if below[i]:
                live = False
            elif live:
                if not np.isfinite(stop) and cl[i] > peak:
                    sig[i], dist[i], buy, left = 1, a0, True, left - 1
                peak = max(peak, cl[i])
        if not live and start[i] and np.isfinite(av[i]) and not below[i]:
            live, a0, peak, left, buy, stop = True, av[i], cl[i], int(p["tries"]), True, np.nan
            sig[i], dist[i] = 1, a0
    out["lt_xl"], out["lt_xs"] = c < mid, False
    out["lt_sig"], out["atr"] = sig, dist
    return out


def warmup(scfg: StrategyCfg) -> int:
    return 600          # long enough to hold the start of any running campaign


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg):
    return C.make_signal(ind_window, scfg, f"bold {_p(scfg)['entry']} buy")


def exit_signal(ind_window: pd.DataFrame, scfg: StrategyCfg, direction: int, bars_held: int) -> bool:
    return C.exit_hook(ind_window, direction)
