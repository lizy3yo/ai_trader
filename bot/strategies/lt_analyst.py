"""Analyst: on every closed bar, ask 10 yes/no questions about the trend and buy only when enough of them say up.

Votes (+1 up / -1 down): close vs EMA20, EMA20 vs EMA50, close vs EMA200, change over 5 / 20 / 100 bars, side of the last
20-bar breakout, MACD vs its signal line, DI+ vs DI-, close vs EMA120 (the trend of a 6x bigger chart).
score = average vote. Buy when score >= `enter`; out at the next open once score <= `leave`; cfg.atr_sl_mult x ATR backup stop
(plain 14-bar average range). Longs only: the sell side failed. Research: results/ROUND112_PLAN.md. params: enter, leave
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import StrategyCfg
from ..strategy import ema
from . import lt_common as C

DEFAULTS = {"enter": 1.0, "leave": 0.0}
VOTES = ("price above EMA20", "EMA20 above EMA50", "price above EMA200", "up over 20 bars", "up over 100 bars", "last breakout was up",
         "MACD up", "buyers stronger (DI)", "bigger chart up", "up over 5 bars")


def votes(df: pd.DataFrame) -> pd.DataFrame:
    """One column per vote, +1 / 0 / -1, decided on each bar's close."""
    h, lo, c = df["high"], df["low"], df["close"]
    hh, ll = h.rolling(20).max().shift(1), lo.rolling(20).min().shift(1)
    brk = pd.Series(np.where(c > hh, 1.0, np.where(c < ll, -1.0, np.nan)), index=c.index).ffill()
    macd = ema(c, 12) - ema(c, 26)
    up, dn = h.diff().fillna(0), -lo.diff().fillna(0)
    di = (up.where((up > dn) & (up > 0), 0.0) - dn.where((dn > up) & (dn > 0), 0.0)).ewm(alpha=1 / 14, adjust=False).mean()
    v = [c - ema(c, 20), ema(c, 20) - ema(c, 50), c - ema(c, 200), c.diff(20), c.diff(100), brk, macd - ema(macd, 9), di,
         c - ema(c, 120), c.diff(5)]
    return pd.DataFrame(dict(zip(VOTES, (np.sign(x) for x in v)))).fillna(0.0)


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p = {**DEFAULTS, **scfg.params}
    out = df.copy()
    pc = out["close"].shift(1)
    tr = pd.concat([out["high"] - out["low"], (out["high"] - pc).abs(), (out["low"] - pc).abs()], axis=1).max(axis=1)
    out["score"] = votes(out).mean(axis=1)
    out["atr"] = tr.rolling(scfg.atr_period).mean()
    out["lt_sig"] = (out["score"] >= float(p["enter"]) - 1e-9).astype("int64")
    out["lt_xl"], out["lt_xs"] = out["score"] <= float(p["leave"]) + 1e-9, False
    return out


def warmup(scfg: StrategyCfg) -> int:
    return 1200          # EMA200 needs a long run-in


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg):
    return C.make_signal(ind_window, scfg, f"analyst: {10 * (1 + ind_window['score'].iat[-1]) / 2:.0f} of 10 votes up")


def exit_signal(ind_window: pd.DataFrame, scfg: StrategyCfg, direction: int, bars_held: int) -> bool:
    return C.exit_hook(ind_window, direction)
