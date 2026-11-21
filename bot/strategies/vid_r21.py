"""ROUND 21 bar rules from the Trading Lab videos (2026-11-15), pre-registered.

mode (signal decided on the bar's CLOSE, filled at the next open):
  vol_absorb  "Volume Doesn't Work Unless...": small candle (range <= 0.5 ATR) on big volume
              (>= 2 x 20-bar average) after a 5-bar rise -> SHORT (sellers absorbing);
              after a 5-bar fall -> LONG.
  vol_div     volume divergence (same video + "Ranked Indicators" S tier): close at a new
              20-bar high while the 10-bar average volume is < 0.8 x its value 10 bars ago
              -> SHORT; new 20-bar low on fading volume -> LONG.
  vol_thrust  "healthy" move: candle range >= 1.5 ATR on volume >= 2 x average -> follow it.
  vprofile    "Secret To Using The Volume Profile": volume-at-price over the last vp_n bars
              (each bar's volume spread evenly over its high-low range, 40 bins); value area
              = 70% of volume around the point of control (POC). First close below the value
              area low -> LONG, above the value area high -> SHORT. tp_mode "poc" = target the
              POC (the video's first target), "far" = the opposite value-area edge.
  rsi_div     "Ranked Indicators" C tier (RSI only for divergence): new 20-bar closing high
              with RSI(14) at least 5 points below its highest value of the prior 20 bars ->
              SHORT; mirror -> LONG.
  rsi_obos    RSI the "wrong" way the video criticises: RSI crosses up through 30 -> LONG,
              down through 70 -> SHORT.
  stoch       D tier: %K(14,3) crosses up through 20 -> LONG, down through 80 -> SHORT.
  macd        F tier: MACD(12,26,9) line crosses its signal line -> follow.
  donch       A tier: close beyond the prior 20-bar high/low -> follow.
  sma_cross   A tier: SMA50 crosses SMA200 (golden / death cross) -> follow.
  sma200_touch A tier (Munger quote): low touches a RISING SMA200 and the bar closes above
              it -> LONG (long only).
  hammer      ROUND 22 "Candlestick Patterns" (pattern ALONE, which the video says fails):
              control-shift candle (lower wick >= 2 x body, >= 60% of range, range >= 0.5 ATR)
              after a 5-bar fall -> LONG; upper-wick mirror after a 5-bar rise -> SHORT.
  strength    strength candle (body >= 80% of range and >= 1 ATR) -> follow it.
Volume = MT5 tick volume (real exchange volume is not available for CFDs / spot FX).
Exits: cfg.atr_sl_mult / atr_tp_mult x ATR (vprofile: target from the profile), optional
trend filter (trend = 1: longs only above EMA(cfg.ema_trend), shorts only below).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import StrategyCfg
from ..strategy import LONG, SHORT, Signal, atr, ema, flat, rsi
from . import ls_common as C

DEFAULTS = {"mode": "vol_div", "vp_n": 100, "tp_mode": "poc", "trend": 0, "side": "both"}


def _cross_up(x, lvl):
    return (x > lvl) & (np.r_[np.nan, x[:-1]] <= lvl)


def _cross_dn(x, lvl):
    return (x < lvl) & (np.r_[np.nan, x[:-1]] >= lvl)


def _vprofile(h, l, v, n, bins=40):
    """Rolling (VAL, POC, VAH) using bars i-n+1..i."""
    N = len(h)
    val, poc, vah = (np.full(N, np.nan) for _ in range(3))
    for i in range(n - 1, N):
        hh, ll = h[i - n + 1:i + 1], l[i - n + 1:i + 1]
        vv = v[i - n + 1:i + 1]
        top, bot = hh.max(), ll.min()
        if not top > bot:
            continue
        edges = np.linspace(bot, top, bins + 1)
        w = (top - bot) / bins
        prof = np.zeros(bins)
        lo_b = np.clip(((ll - bot) / w).astype(int), 0, bins - 1)
        hi_b = np.clip(((hh - bot) / w).astype(int), 0, bins - 1)
        for a, b, x in zip(lo_b, hi_b, vv):
            prof[a:b + 1] += x / (b - a + 1)
        p = int(np.argmax(prof))
        tot, acc, a, b = prof.sum(), prof[p], p, p
        while acc < 0.7 * tot and (a > 0 or b < bins - 1):
            up = prof[b + 1] if b < bins - 1 else -1
            dn = prof[a - 1] if a > 0 else -1
            if up >= dn:
                b += 1; acc += up
            else:
                a -= 1; acc += dn
        val[i], vah[i], poc[i] = edges[a], edges[b + 1], 0.5 * (edges[p] + edges[p + 1])
    return val, poc, vah


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p = C.params(scfg, DEFAULTS)
    out = df.copy()
    out["atr"] = atr(out, scfg.atr_period)
    o, h, l, c = (out[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    v = out["tick_volume"].to_numpy(float) if "tick_volume" in out else np.ones(len(out))
    a = out["atr"].to_numpy()
    va = pd.Series(v).rolling(20).mean().to_numpy()
    va_prev = np.r_[np.nan, va[:-1]]
    mode = str(p["mode"])
    lng = np.zeros(len(out), bool)
    sht = np.zeros(len(out), bool)
    tp = np.full(len(out), np.nan)
    cs = pd.Series(c)
    with np.errstate(invalid="ignore"):
        if mode == "vol_absorb":
            small = (h - l) <= 0.5 * a
            big = v >= 2 * va_prev
            rise, fall = c > cs.shift(5).to_numpy(), c < cs.shift(5).to_numpy()
            sht, lng = small & big & rise, small & big & fall
        elif mode == "vol_div":
            v10 = pd.Series(v).rolling(10).mean()
            fade = (v10 < 0.8 * v10.shift(10)).to_numpy()
            hi20 = cs.rolling(20).max().shift(1).to_numpy()
            lo20 = cs.rolling(20).min().shift(1).to_numpy()
            sht, lng = (c > hi20) & fade, (c < lo20) & fade
        elif mode == "vol_thrust":
            big = ((h - l) >= 1.5 * a) & (v >= 2 * va_prev)
            lng, sht = big & (c > o), big & (c < o)
        elif mode == "vprofile":
            val, poc, vah = _vprofile(h, l, v, int(p["vp_n"]))
            pval, pvah = np.r_[np.nan, val[:-1]], np.r_[np.nan, vah[:-1]]
            pc = np.r_[np.nan, c[:-1]]
            lng = (c < val) & ~(pc < pval)
            sht = (c > vah) & ~(pc > pvah)
            far = str(p["tp_mode"]) == "far"
            tp = np.where(lng, (vah if far else poc) - c, np.where(sht, c - (val if far else poc), np.nan))
        elif mode in ("rsi_div", "rsi_obos"):
            r = rsi(cs, 14).to_numpy()
            if mode == "rsi_obos":
                lng, sht = _cross_up(r, 30), _cross_dn(r, 70)
            else:
                rmax = pd.Series(r).rolling(20).max().shift(1).to_numpy()
                rmin = pd.Series(r).rolling(20).min().shift(1).to_numpy()
                hi20 = cs.rolling(20).max().shift(1).to_numpy()
                lo20 = cs.rolling(20).min().shift(1).to_numpy()
                sht, lng = (c > hi20) & (r < rmax - 5), (c < lo20) & (r > rmin + 5)
        elif mode == "stoch":
            hh = pd.Series(h).rolling(14).max()
            ll = pd.Series(l).rolling(14).min()
            k = (100 * (cs - ll) / (hh - ll)).rolling(3).mean().to_numpy()
            lng, sht = _cross_up(k, 20), _cross_dn(k, 80)
        elif mode == "macd":
            m = (ema(cs, 12) - ema(cs, 26))
            d = (m - ema(m, 9)).to_numpy()
            lng, sht = _cross_up(d, 0), _cross_dn(d, 0)
        elif mode == "donch":
            hi20 = pd.Series(h).rolling(20).max().shift(1).to_numpy()
            lo20 = pd.Series(l).rolling(20).min().shift(1).to_numpy()
            pc = np.r_[np.nan, c[:-1]]
            lng = (c > hi20) & ~(pc > np.r_[np.nan, hi20[:-1]])
            sht = (c < lo20) & ~(pc < np.r_[np.nan, lo20[:-1]])
        elif mode == "sma_cross":
            d = (cs.rolling(50).mean() - cs.rolling(200).mean()).to_numpy()
            lng, sht = _cross_up(d, 0), _cross_dn(d, 0)
        elif mode == "sma200_touch":
            s = cs.rolling(200).mean().to_numpy()
            rising = s > np.r_[np.full(20, np.nan), s[:-20]]
            lng = (l <= s) & (c > s) & rising
        elif mode == "hammer":
            rng, body = h - l, np.abs(c - o)
            lw, uw = np.minimum(o, c) - l, h - np.maximum(o, c)
            ok = rng >= 0.5 * a
            fall, rise = c < cs.shift(5).to_numpy(), c > cs.shift(5).to_numpy()
            lng = ok & (lw >= 2 * body) & (lw >= 0.6 * rng) & fall
            sht = ok & (uw >= 2 * body) & (uw >= 0.6 * rng) & rise
        elif mode == "strength":
            rng, body = h - l, np.abs(c - o)
            big = (body >= 0.8 * rng) & (body >= a)
            lng, sht = big & (c > o), big & (c < o)
        else:
            raise ValueError(f"unknown mode {mode}")
    lng, sht = np.nan_to_num(lng).astype(bool), np.nan_to_num(sht).astype(bool)
    if int(p["trend"]):
        e = ema(cs, scfg.ema_trend).to_numpy()
        lng, sht = lng & (c > e), sht & (c < e)
    out["ls_sig"] = np.where(lng & ~sht, 1.0, np.where(sht & ~lng, -1.0, 0.0))
    out["vp_tp"] = tp
    return out


def warmup(scfg: StrategyCfg) -> int:
    p = C.params(scfg, DEFAULTS)
    return max(220, int(p["vp_n"]) + 5, 3 * scfg.ema_trend if int(p["trend"]) else 0) + 10


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg) -> Signal:
    p = C.params(scfg, DEFAULTS)
    sig = C.signal_from_col(ind_window, scfg, p, warmup(scfg), f"VID {p['mode']}")
    if sig.direction == 0 or str(p["mode"]) != "vprofile":
        return sig
    tp = float(ind_window["vp_tp"].iat[-1])
    if not np.isfinite(tp) or tp <= 0:
        return flat("target on the wrong side")
    return Signal(sig.direction, sig.entry_hint, sig.sl_distance, tp, sig.atr, sig.reason)
