"""Add to a winning Keltner trade (pyramiding unit of lt_keltner, traded as its own bot).

Follows the lt_keltner long rule on paper: close crosses above EMA(n) + k x ATR -> long at the next open, over after a
close below EMA(n) or a 3-ATR stop. Once a close is add x ATR(entry) above that entry, buy ONE unit at the next open with
its own cfg.atr_sl_mult x ATR stop; out after a close below EMA(n). Research: rounds 20, 21, 26, 110. Longs only.
params: n, k, add, base_stop
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import StrategyCfg
from ..strategy import atr, ema
from . import lt_common as C

DEFAULTS = {"n": 24, "k": 2.0, "add": 2.0, "base_stop": 3.0}


def _p(scfg: StrategyCfg) -> dict:
    return {**DEFAULTS, **scfg.params}


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p = _p(scfg)
    out = df.copy()
    c = out["close"]
    mid = ema(c, int(p["n"]))
    a = atr(out, scfg.atr_period)
    hi = mid + float(p["k"]) * a
    cross = ((c > hi) & (c.shift(1) <= hi.shift(1))).to_numpy()
    below = (c < mid).to_numpy()
    o, lo, cl, av = out["open"].to_numpy(), out["low"].to_numpy(), c.to_numpy(), a.to_numpy()
    sig = np.zeros(len(out), dtype="int64")
    entry = None                                   # paper base trade: (entry price, ATR at its signal)
    added = False
    for i in range(1, len(out)):
        if entry is None:
            if cross[i - 1] and np.isfinite(av[i - 1]):
                entry, added = (o[i], av[i - 1]), False   # filled at this bar's open
            else:
                continue
        px, a0 = entry
        if lo[i] <= px - float(p["base_stop"]) * a0 or below[i]:
            entry = None
        elif not added and cl[i] - px >= float(p["add"]) * a0:
            sig[i], added = 1, True
    out["lt_xl"], out["lt_xs"] = c < mid, False
    return C.finish(out, pd.Series(sig, index=out.index), scfg.atr_period)


def warmup(scfg: StrategyCfg) -> int:
    return 400          # long enough to hold the start of any running base trade


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg):
    p = _p(scfg)
    return C.make_signal(ind_window, scfg, f"add to winner: Keltner trade +{p['add']}ATR")


def exit_signal(ind_window: pd.DataFrame, scfg: StrategyCfg, direction: int, bars_held: int) -> bool:
    return C.exit_hook(ind_window, direction)
