"""Nasdaq lead (US100Cash, 1-minute bars) - port of the backtested rule for a DEMO forward test.

Research: tools/video_batch_test.gold_scalp_market (entry) + tools/video_usual_test.simulate (exits),
results in results/NASDAQ_LEAD_CHECK.md (341 trades Jul-Nov 2026, +0.22R, unproven).

Entry (all times New York, converted from the broker's server time):
  1. structure: 1-hour and 15-minute swing trend agree (close above the last confirmed swing high = up,
     below the last swing low = down; swings are 2-bar fractals, known 2 bars later).
  2. zone: price touches an untouched 15-minute swing zone on the trend side (swing low .. max(open, close)
     of that bar for longs; min(open, close) .. swing high for shorts), searched among the last 40 zones.
  3. trigger: within 120 one-minute bars, a 1-minute swing low (high) is swept and a later 1-minute close
     comes back above (below) the swept level -> enter at the next bar's open.
  4. sanity (as the backtest): the sweep leaves risk > 0 and a confirmed 15-minute swing beyond the entry exists.
  No zone touches and no entries 16:00-19:00 NY. After a signal the scan skips 30 bars (backtest behaviour).
Usual exits: only in the direction of the last COMPLETED 1-hour bar vs its EMA(200); stop k x ATR(14) of
COMPLETED 15-minute bars (k 1.5), target rr x stop (rr 1.5), flat at 16:00 NY (exit_signal).

params: k, rr, ema_h1, atr15, server_tz, zone_lookback, sweep_bars, skip_after, block_start, block_end, flat_min
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import StrategyCfg
from ..strategy import FLAT, LONG, SHORT, Signal, flat

DEFAULTS = {"k": 1.5, "rr": 1.5, "ema_h1": 200, "atr15": 14, "server_tz": "Europe/Athens",
            "zone_lookback": 40, "sweep_bars": 120, "skip_after": 30,
            "block_start": 16 * 60, "block_end": 19 * 60, "flat_min": 16 * 60}


def _p(scfg: StrategyCfg) -> dict:
    return {**DEFAULTS, **scfg.params}


def _swings(h: np.ndarray, l: np.ndarray, k: int = 2):
    """Latest confirmed fractal swing high / low known at the close of bar i (nan if none)."""
    n = len(h)
    sh, sl = np.full(n, np.nan), np.full(n, np.nan)
    last_h = last_l = np.nan
    for i in range(n):
        j = i - k
        if j >= k:
            if h[j] == h[j - k:j + k + 1].max():
                last_h = h[j]
            if l[j] == l[j - k:j + k + 1].min():
                last_l = l[j]
        sh[i], sl[i] = last_h, last_l
    return sh, sl


def _tf(x: pd.DataFrame, rule: str) -> pd.DataFrame:
    y = x[["open", "high", "low", "close"]].resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    y["end"] = y.index + pd.Timedelta(rule)
    return y


def _trend_state(y: pd.DataFrame) -> np.ndarray:
    h, l, c = y.high.to_numpy(), y.low.to_numpy(), y.close.to_numpy()
    sh, sl = _swings(h, l)
    st, s = np.zeros(len(c)), 0
    for i in range(1, len(c)):
        if np.isfinite(sh[i - 1]) and c[i] > sh[i - 1]:
            s = 1
        elif np.isfinite(sl[i - 1]) and c[i] < sl[i - 1]:
            s = -1
        st[i] = s
    return st


def _to_ny(idx: pd.DatetimeIndex, tz: str) -> pd.DatetimeIndex:
    ny = idx.tz_localize(tz, ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York")
    return ny.tz_localize(None)


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p = _p(scfg)
    out = df.copy()
    n_all = len(out)
    out["nq_sig"] = 0
    out["nq_sl"] = np.nan
    out["atr"] = np.nan
    ny_all = _to_ny(out.index, p["server_tz"])
    out["ny_min"] = np.nan_to_num(np.asarray(ny_all.hour * 60 + ny_all.minute, dtype=float), nan=-1.0)
    ok = ~ny_all.isna()
    if ok.sum() < 300:
        return out
    pos = np.flatnonzero(ok)                       # rows with a valid NY time (DST gaps dropped)
    x = out.iloc[pos][["open", "high", "low", "close"]].copy()
    x.index = ny_all[pos]
    t = x.index.to_numpy()
    o, h, l, c = (x[k].to_numpy() for k in ("open", "high", "low", "close"))
    mins = (x.index.hour * 60 + x.index.minute).to_numpy()
    N = len(c)

    h1, m15 = _tf(x, "60min"), _tf(x, "15min")
    s1, s15 = _trend_state(h1), _trend_state(m15)
    h1_end, m15_end = h1.end.to_numpy(), m15.end.to_numpy()
    i1 = np.searchsorted(h1_end, t, side="right") - 1
    tr1 = np.where(i1 >= 0, s1[np.clip(i1, 0, None)], 0)
    i15 = np.searchsorted(m15_end, t, side="right") - 1
    tr15 = np.where(i15 >= 0, s15[np.clip(i15, 0, None)], 0)

    # usual-exit inputs: 1-hour EMA trend side and 15-minute ATR (simple mean of true range)
    ema = h1.close.ewm(span=int(p["ema_h1"]), adjust=False).mean().to_numpy()
    h1_tr = np.sign(h1.close.to_numpy() - ema)
    h1_tr[:int(p["ema_h1"])] = 0
    pc = m15.close.shift()
    trg = np.maximum(m15.high - m15.low, np.maximum((m15.high - pc).abs(), (m15.low - pc).abs()))
    atr15 = trg.rolling(int(p["atr15"])).mean().to_numpy()

    H, L, O, C = (m15[k].to_numpy() for k in ("high", "low", "open", "close"))
    zones, sh15, sl15 = [], [], []
    for j in range(2, len(H) - 2):
        conf = m15_end[j + 2]
        if L[j] == L[j - 2:j + 3].min():
            zones.append((conf, 1, L[j], max(O[j], C[j])))
            sl15.append((conf, L[j]))
        if H[j] == H[j - 2:j + 3].max():
            zones.append((conf, -1, min(O[j], C[j]), H[j]))
            sh15.append((conf, H[j]))
    zt = np.array([z[0] for z in zones], dtype="datetime64[ns]")
    # "a confirmed 15-minute swing beyond the entry exists" = running max of swing highs (min of lows) so far
    sh_t = np.array([s[0] for s in sh15], dtype="datetime64[ns]")
    sh_run = np.maximum.accumulate(np.array([s[1] for s in sh15], float)) if sh15 else np.array([])
    sl_t = np.array([s[0] for s in sl15], dtype="datetime64[ns]")
    sl_run = np.minimum.accumulate(np.array([s[1] for s in sl15], float)) if sl15 else np.array([])
    msh, msl = _swings(h, l)

    sig = np.zeros(N, int)
    sld = np.full(N, np.nan)
    atr_col = np.full(N, np.nan)
    used = set()
    bs, be = int(p["block_start"]), int(p["block_end"])
    one = np.timedelta64(1, "m")
    i = 30
    while i < N:                                    # the newest closed bar must be scanned too (live)
        d_ = tr1[i] if tr1[i] == tr15[i] else 0
        if d_ == 0 or bs <= mins[i] < be:
            i += 1
            continue
        kz = np.searchsorted(zt, t[i], side="right")
        hit = None
        for zi in range(kz - 1, max(-1, kz - int(p["zone_lookback"])), -1):
            zc, side, zlo, zhi = zones[zi]
            if side != d_ or zi in used:
                continue
            if zlo <= (l[i] if d_ > 0 else h[i]) <= zhi or (d_ > 0 and l[i] <= zhi and h[i] >= zlo) \
                    or (d_ < 0 and h[i] >= zlo and l[i] <= zhi):
                hit = zi
                break
        if hit is None:
            i += 1
            continue
        used.add(hit)
        jsig, sweep_ext, swept = None, None, None
        for j in range(i, min(i + int(p["sweep_bars"]), N)):
            lvl = msl[j - 1] if d_ > 0 else msh[j - 1]
            if not np.isfinite(lvl):
                continue
            if sweep_ext is None:
                if (d_ > 0 and l[j] < lvl) or (d_ < 0 and h[j] > lvl):
                    sweep_ext, swept = (l[j] if d_ > 0 else h[j]), lvl
                continue
            sweep_ext = min(sweep_ext, l[j]) if d_ > 0 else max(sweep_ext, h[j])
            if (d_ > 0 and c[j] > swept) or (d_ < 0 and c[j] < swept):
                jsig = j
                break
        if jsig is None:
            i += 1
            continue
        te = t[jsig] + one                          # the entry bar opens when bar jsig closes
        emin = (mins[jsig] + 1) % 1440
        if bs <= emin < be:
            i += 1
            continue
        est = c[jsig]                               # next open is unknown live: use this close
        risk = (est - sweep_ext) if d_ > 0 else (sweep_ext - est)
        if d_ > 0:
            ks = int(np.searchsorted(sh_t, te, side="right")) - 1
            beyond = ks >= 0 and sh_run[ks] > est
        else:
            ks = int(np.searchsorted(sl_t, te, side="right")) - 1
            beyond = ks >= 0 and sl_run[ks] < est
        if risk <= 0 or not beyond:
            i = jsig + 1
            continue
        k1 = int(np.searchsorted(h1_end, te, side="right")) - 1
        k15 = int(np.searchsorted(m15_end, te, side="right")) - 1
        if k1 >= 0 and k15 >= 0 and h1_tr[k1] == d_ and np.isfinite(atr15[k15]) and atr15[k15] > 0:
            sig[jsig] = d_
            sld[jsig] = float(p["k"]) * atr15[k15]
            atr_col[jsig] = atr15[k15]
        i = jsig + 1 + int(p["skip_after"])

    out.iloc[pos, out.columns.get_loc("nq_sig")] = sig
    out.iloc[pos, out.columns.get_loc("nq_sl")] = sld
    out.iloc[pos, out.columns.get_loc("atr")] = atr_col
    assert len(out) == n_all
    return out


def warmup(scfg: StrategyCfg) -> int:
    # 1-hour EMA(200) needs a long run-in on 1-minute bars (430 hours keeps the start-up error < 2%)
    return 26000


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg) -> Signal:
    p = _p(scfg)
    last = ind_window.iloc[-1]
    d = int(last["nq_sig"])
    if d == FLAT or not np.isfinite(last["nq_sl"]) or last["nq_sl"] <= 0:
        return flat()
    sl = float(last["nq_sl"])
    return Signal(LONG if d > 0 else SHORT, float(last["close"]), sl, float(p["rr"]) * sl, float(last["atr"]),
                  f"Nasdaq lead: 1m sweep + close back in a 15m zone ({'long' if d > 0 else 'short'})")


def exit_signal(ind_window: pd.DataFrame, scfg: StrategyCfg, direction: int, bars_held: int) -> bool:
    """Flat at 16:00 New York: close after the bar that ends at 16:00 (or any bar in 16:00-19:00)."""
    p = _p(scfg)
    m = int(ind_window["ny_min"].iloc[-1])
    end_min = (m + 1) % 1440
    return int(p["flat_min"]) <= end_min < int(p["block_end"])
