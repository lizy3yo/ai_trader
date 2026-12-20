"""Gold playbook (round 90): buy the pullback with the 4-hour trend, ride the staircase.

Rules (GOLD, 30-minute bars; the research twin is tools/round90.py):
  1. Trend: last FINISHED 4-hour bar (New York clock, 00/04/08/12/16/20) has
     EMA 8 > 13 > 21 -> buys only; 8 < 13 < 21 -> sells only.
  2. Setup: a push of >= `push_atr` x ATR(14); a pullback of `pb_min`-`pb_max` of
     the push; then a close above the highs of the `turn` bars before it, still
     below the push high (the turn). No signal from a bar that starts
     16:00-18:59 New York (rollover / thin market).
  3. Entry next bar open; stop 0.25 ATR beyond the pullback low (>= 0.5 ATR).
  4. No fixed target. Each new pullback-and-turn in the trade's direction raises
     the stop to 0.25 ATR beyond that new pullback low (trail_stop hook).
     Time cap = cfg.max_hold_bars (240 bars = 5 days).
Shorts are the exact mirror (prices negated).

The wave detector is path-dependent; it runs over every bar the engine hands
it (backtest: full history; live: the last `warmup` bars, enough to settle).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import StrategyCfg
from ..strategy import LONG, SHORT, Signal, atr, ema, flat, valid_atr

DEFAULTS = {
    "push_atr": 3.0,       # push size in ATRs
    "pb_min": 0.236,       # pullback depth window (share of the push)
    "pb_max": 0.5,
    "turn": 2,             # close above the highs of this many prior bars
    "stop_atr": 0.25,      # stop beyond the pullback low, in ATRs
    "min_stop_atr": 0.5,   # never closer than this to the entry
    "htf_min": 240,        # trend timeframe in minutes (4-hour)
    "side": "both",        # both / long / short
    "server_tz": "Europe/Athens",   # XM MT5 server clock
}
NY = "America/New_York"


def _p(scfg: StrategyCfg) -> dict:
    return {**DEFAULTS, **scfg.params}


def warmup(scfg: StrategyCfg) -> int:
    return 3000            # ~3 months of 30-minute bars: settles the 4-hour EMAs and the wave state


def _ny_times(index: pd.DatetimeIndex, tz: str) -> pd.DatetimeIndex:
    """Bar open times on the New York clock (DST-gap hours fall back to server - 7h)."""
    loc = index.tz_localize(tz, ambiguous="NaT", nonexistent="NaT")
    ny = loc.tz_convert(NY).tz_localize(None)
    fb = index - pd.Timedelta(hours=7)
    return pd.DatetimeIndex(np.where(ny.isna(), fb, ny))


def _waves(hi, lo, cl, a, ok, imp, rmin, rmax, nturn):
    """Push / pullback / turn detector (long side). Returns signal flags and pullback lows."""
    n = len(cl)
    sig = np.zeros(n, bool)
    pls = np.full(n, np.nan)
    if n == 0:
        return sig, pls
    L0, H1, state, PL, pli = lo[0], hi[0], 0, 0.0, 0
    for i in range(1, n):
        h, l, c = hi[i], lo[i], cl[i]
        if state == 0:
            if l < L0:
                L0, H1 = l, h
            elif h > H1:
                H1 = h
            ai = a[i]
            if ai > 0 and H1 - L0 >= imp * ai and H1 - l >= rmin * (H1 - L0):
                state, PL, pli = 1, l, i
            continue
        if h > H1:
            H1, state = h, 0
            continue
        if l < PL:
            PL, pli = l, i
        W = H1 - L0
        depth = (H1 - PL) / W
        if depth > rmax:
            L0, H1, state = PL, float(np.max(hi[pli:i + 1])), 0
            continue
        if depth >= rmin and i >= nturn and c > np.max(hi[i - nturn:i]) and c < H1 and ok[i]:
            sig[i], pls[i] = True, PL
            L0, H1, state = PL, h, 0
    return sig, pls


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p = _p(scfg)
    out = df.copy()
    out["atr"] = atr(out, scfg.atr_period)
    ny = _ny_times(out.index, p["server_tz"])
    hr = ny.hour.to_numpy()
    ok = ~((hr >= 16) & (hr <= 18))
    ok[:300] = False
    # higher-timeframe trend: buckets on the New York clock, used only once finished
    hm = int(p["htf_min"])
    mins = (ny.asi8 // 60_000_000_000)
    key = mins // hm
    close = out["close"].to_numpy(float)
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    lastb = np.r_[cut[1:], len(key)] - 1
    bc = close[lastb]
    e8, e13, e21 = (ema(pd.Series(bc), n).to_numpy() for n in (8, 13, 21))
    up4 = (e8 > e13) & (e13 > e21)
    dn4 = (e8 < e13) & (e13 < e21)
    bucket_end = (key[cut] + 1) * hm                     # minutes since epoch (NY clock)
    bar_close = mins + _tf_minutes(scfg.timeframe)
    kb = np.searchsorted(bucket_end, bar_close, side="right") - 1   # last bucket finished by this bar's close
    kc = np.maximum(kb, 0)
    out["trend_up"] = (kb >= 0) & up4[kc]
    out["trend_dn"] = (kb >= 0) & dn4[kc]
    hi, lo = out["high"].to_numpy(float), out["low"].to_numpy(float)
    a = out["atr"].to_numpy(float)
    args = (float(p["push_atr"]), float(p["pb_min"]), float(p["pb_max"]), int(p["turn"]))
    s_l, pl_l = _waves(hi, lo, close, a, ok, *args)
    s_s, pl_s = _waves(-lo, -hi, -close, a, ok, *args)
    out["sig_long"], out["pl_long"] = s_l, pl_l
    out["sig_short"], out["pl_short"] = s_s, -pl_s
    return out


def _tf_minutes(tf: str) -> int:
    return {"M1": 1, "M5": 5, "M15": 15, "M30": 30, "H1": 60, "H4": 240, "D1": 1440}[tf]


def _allowed(p: dict, d: int) -> bool:
    return p["side"] == "both" or (p["side"] == "long" and d == LONG) or (p["side"] == "short" and d == SHORT)


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg) -> Signal:
    if len(ind_window) < 400:
        return flat("not enough bars")
    p = _p(scfg)
    last = ind_window.iloc[-1]
    if not valid_atr(last):
        return flat("bad ATR")
    a, c = float(last["atr"]), float(last["close"])
    for d, sig, pl, trend in ((LONG, "sig_long", "pl_long", "trend_up"), (SHORT, "sig_short", "pl_short", "trend_dn")):
        if bool(last[sig]) and bool(last[trend]) and _allowed(p, d):
            stop = float(last[pl]) - d * float(p["stop_atr"]) * a
            dist = max((c - stop) * d, float(p["min_stop_atr"]) * a)
            return Signal(d, c, dist, 100.0 * a, a, f"playbook {'buy' if d == LONG else 'sell'} pullback")
    return flat("no setup")


def trail_stop(ind_window: pd.DataFrame, scfg: StrategyCfg, direction: int, current_sl: float) -> float | None:
    """New stop after a fresh pullback-and-turn in the trade's direction (only ever tightens)."""
    p = _p(scfg)
    last = ind_window.iloc[-1]
    a = float(last["atr"])
    if direction == LONG and bool(last["sig_long"]):
        ns = float(last["pl_long"]) - float(p["stop_atr"]) * a
        return ns if ns > current_sl else None
    if direction == SHORT and bool(last["sig_short"]):
        ns = float(last["pl_short"]) + float(p["stop_atr"]) * a
        return ns if ns < current_sl else None
    return None
