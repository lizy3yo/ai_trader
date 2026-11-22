"""ROUND 24 (2026-11-22): 30 Trading Lab videos sent by the user, transcribed to videos/*.txt.
Rules pre-registered in results/R24_PROTOCOL.md before any result was seen. Engine: tools/r24_lib.py
(+ tools/video_r21_test.py costs/fills). A = the video's own exits, B = usual exits (1.5 ATR stop, 2R,
EMA200 direction), coin = random side with the same entry bar, stop distance and exit bar.

  python tools/video_r24_test.py            # all trade rules -> results/video_r24/summary.txt
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402

OUT = ROOT / "results/video_r24"
MARKETS = E.MARKETS


def last_swing_low(sl_idx, i, k, l, below=None):
    """Most recent pivot low confirmed by bar i (index p with p + k <= i), optionally below a price."""
    j = np.searchsorted(sl_idx, i - k, side="right") - 1
    while j >= 0:
        p = sl_idx[j]
        if below is None or l[p] < below:
            return p
        j -= 1
    return -1


# ------------------------------------------------------------------ 1 "If Your Chart Does This... BUY"
def chart_buy(B, k=3, wait=30, atr_stop=True):
    h, l, c, a = B["h"], B["l"], B["c"], B["atr"]
    r = R23.rsi(c)
    e50 = L.ema(c, 50)
    pv = L.daily_pivot(B)
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig = []
    for d in (1, -1):
        piv = sl if d > 0 else sh
        ext = l if d > 0 else h
        opp = h if d > 0 else l
        for j in range(3, len(piv)):
            p1, p2, p3 = piv[j - 2], piv[j - 1], piv[j]
            x1, x2, x3 = ext[p1] * d, ext[p2] * d, ext[p3] * d
            if not (x1 > x2 > x3):                                 # three lower lows (higher highs)
                continue
            p0 = piv[j - 3]
            drops = []
            for a_, b_ in ((p0, p1), (p1, p2), (p2, p3)):
                top = opp[a_:b_ + 1].max() if d > 0 else opp[a_:b_ + 1].min()
                drops.append((top - ext[b_]) * d)
            if not (drops[0] > drops[1] > drops[2] > 0):           # drops getting smaller
                continue
            if not ((r[p3] - r[p2]) * d > 0):                      # RSI divergence
                continue
            res = opp[p2:p3 + 1].max() if d > 0 else opp[p2:p3 + 1].min()
            start = p3 + k
            for i in range(start, min(start + wait, B["n"] - 1)):
                if (c[i] - ext[p3]) * d < 0:                       # broke the last low -> cancel
                    break
                lvl = max(e50[i], pv[i], res) if d > 0 else min(e50[i], pv[i], res)
                if np.isfinite(lvl) and (c[i] - lvl) * d > 0:
                    st = ext[p3] - d * (a[i] if atr_stop else 0.0)
                    sig.append((i, d, st, [], {}))
                    break
    ex = {1: (c < e50) & (c < pv), -1: (c > e50) & (c > pv)}
    return sig, lambda d: ex[d]


# ------------------------------------------------------------------ 3 ATR stop vs swing-low stop
def atr_stop_test(B, k=3, atr_buffer=True, fixed_target=False):
    """Generic trend entry: close crosses above EMA20 while above EMA200 (mirror for shorts).
    Stop = last swing low (- 1 ATR if atr_buffer). Target = 2R, or (fixed_target) entry + 2 x the plain
    swing-low distance in both versions, so only the stop moves."""
    h, l, c, a = B["h"], B["l"], B["c"], B["atr"]
    e20, e200 = L.ema(c, 20), B["ema200"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig = []
    for i in range(210, B["n"] - 1):
        for d in (1, -1):
            if not ((c[i] - e20[i]) * d > 0 >= (c[i - 1] - e20[i - 1]) * d and (c[i] - e200[i]) * d > 0):
                continue
            if d > 0:
                p = last_swing_low(sl, i, k, l, below=c[i])
                if p < 0:
                    continue
                lvl = l[p]
            else:
                p = last_swing_low(sh, i, k, -h, below=-c[i])     # swing high above price
                if p < 0:
                    continue
                lvl = h[p]
            st = lvl - d * (a[i] if atr_buffer else 0.0)
            if fixed_target:
                sig.append((i, d, st, [("FIX", lvl)], {}))
            else:
                sig.append((i, d, st, [(2.0, 1.0)], {"in_R": True}))
    return sig


def run_atr_stop(B, atr_buffer, fixed_target):
    """Like L.run_market but supports the fixed price target (2 x plain swing distance)."""
    out = []
    for sig_i, d, st, tg, opts in atr_stop_test(B, atr_buffer=atr_buffer, fixed_target=fixed_target):
        if fixed_target:
            lvl = tg[0][1]
            out.append((sig_i, d, st, [(lambda fp, lvl=lvl, d=d: fp + 2 * (fp - lvl), 1.0)], {"fix": True}))
        else:
            out.append((sig_i, d, st, tg, opts))
    rows, busy = [], -1
    o, sp, n = B["o"], B["sp"], B["n"]
    for sig_i, d, st, tg, opts in out:
        fi = sig_i + 1                 # every signal scored on its own (no one-at-a-time), so both stop
        if fi >= n:                    # versions are judged on exactly the same entries
            continue
        fp = o[fi] + (sp[fi] if d > 0 else 0.0)
        if (fp - st) * d <= 0:
            continue
        risk = abs(fp - st)
        if opts.get("fix"):
            t = tg[0][0](fp)
        else:
            t = fp + d * 2.0 * risk
        if (t - fp) * d <= 0:
            continue
        R, ex = L.walk_custom(B, fi, d, fp, st, None, [(t, 1.0)], end=fi + 500)
        if not np.isfinite(R):
            continue
        rows.append({"ny": pd.Timestamp(B["t"][fi]), "dir": d, "R": R, "R_usual": L.usual_R(B, fi, sig_i, d, fp)[0],
                     "coin": L.coin_matched(B, fi, ex, risk), "cost": sp[fi] / risk, "bars": ex - fi,
                     "stop_hit": float(R < 0), "sig": sig_i})
    return rows


# ------------------------------------------------------------------ 5 DEMA + SuperTrend
def fib_bb(B, n=200, mult=3.0):
    tp = (B["h"] + B["l"] + B["c"]) / 3
    v = np.maximum(B.get("v", np.ones(B["n"])), 1)
    basis = (pd.Series(tp * v).rolling(n).sum() / pd.Series(v).rolling(n).sum()).to_numpy()
    dev = mult * pd.Series(tp).rolling(n).std(ddof=0).to_numpy()
    return basis + dev, basis - dev


def dema_st(B, fbb=False):
    c = B["c"]
    dm = L.dema(c, 200)
    tr, up, dn = L.supertrend(B, 12, 3.0)
    sig = []
    for i in range(400, B["n"] - 1):
        for d in (1, -1):
            flip = tr[i] == d and tr[i - 1] == -d
            cross = tr[i] == d and (c[i] - dm[i]) * d > 0 and (c[i - 1] - dm[i - 1]) * d <= 0
            if (flip and (c[i] - dm[i]) * d > 0) or cross:
                st = up[i] if d > 0 else dn[i]
                sig.append((i, d, st, [], {}))
    opts = {}
    if fbb:
        u, lo = fib_bb(B)
        opts = {"dyn_up": u, "dyn_dn": lo}
    sig = [(i, d, st, tg, opts) for i, d, st, tg, _ in sig]
    ex = {1: tr == -1, -1: tr == 1}
    return sig, lambda d: ex[d]


# ------------------------------------------------------------------ 6 RSI scalping (Chandelier + RSI/SMA)
def rsi_scalp(B, k=3):
    h, l, c = B["h"], B["l"], B["c"]
    ce = L.chandelier(B, 1, 2.3, True)
    r = R23.rsi(c, 25)                                       # Wilder RSI = TradingView RSI
    rm = L.sma(r, 150)
    e200 = B["ema200"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    above = r > rm
    crossed = pd.Series((above & ~np.r_[False, above[:-1]]).astype(float)).rolling(5).max().to_numpy() > 0
    below = r < rm
    crossed_dn = pd.Series((below & ~np.r_[False, below[:-1]]).astype(float)).rolling(5).max().to_numpy() > 0
    sig = []
    for i in range(300, B["n"] - 1):
        for d in (1, -1):
            if not (ce[i] == d and ce[i - 1] == -d):
                continue
            if d > 0 and not (above[i] and crossed[i] and c[i] > e200[i]):
                continue
            if d < 0 and not (below[i] and crossed_dn[i] and c[i] < e200[i]):
                continue
            if d > 0:
                p = last_swing_low(sl, i, k, l, below=c[i])
                st = l[p] if p >= 0 else np.nan
            else:
                p = last_swing_low(sh, i, k, -h, below=-c[i])
                st = h[p] if p >= 0 else np.nan
            if not np.isfinite(st):
                continue
            sig.append((i, d, st, [(1.0, .25), (1.5, .25), (2.0, .25), (3.0, .25)], {"in_R": True}))
    return sig, None


# ------------------------------------------------------------------ 7 confirmation indicators
def fmus_all(B):
    c = B["c"]
    m, s = L.macd(c)
    r = R23.rsi(c)
    pv = L.daily_pivot(B)
    mas = [L.ema(c, 20), L.ema(c, 50), L.ema(c, 55), L.ema(c, 75), L.sma(c, 100), L.sma(c, 200)]
    up = np.all([c > x for x in mas], 0) & (L.ema(c, 20) > L.ema(c, 50)) & (r > 50) & (m > s) & (c > pv)
    dn = np.all([c < x for x in mas], 0) & (L.ema(c, 20) < L.ema(c, 50)) & (r < 50) & (m < s) & (c < pv)
    return np.where(up, 1, np.where(dn, -1, 0))


def confirm(B, base, filt):
    c = B["c"]
    if base == "ema":
        e50, e200 = L.ema(c, 50), L.ema(c, 200)
        st_ = np.sign(e50 - e200)
        flips = [(i, int(st_[i])) for i in range(201, B["n"] - 1) if st_[i] != st_[i - 1] and st_[i] != 0]
        a = B["atr"]
        stops = {i: c[i] - d * 1.5 * a[i] for i, d in flips}   # no stop in the video -> wide 1.5 ATR
        ex = {1: st_ < 0, -1: st_ > 0}
    else:
        tr, up, dn = L.supertrend(B, 10, 3.0)
        flips = [(i, int(tr[i])) for i in range(20, B["n"] - 1) if tr[i] != tr[i - 1] and tr[i - 1] != 0]
        stops = {i: (up[i] if d > 0 else dn[i]) for i, d in flips}
        ex = {1: tr == -1, -1: tr == 1}
    if filt == "ribbon":
        f = L.donchian_ribbon(B)
    elif filt == "fmus":
        f = fmus_all(B)
    else:
        f = None
    sig = [(i, d, stops[i], [], {}) for i, d in flips if f is None or f[i] == d]
    return sig, lambda d: ex[d]


# ------------------------------------------------------------------ 9 Fibonacci retracement guide
def fib_guide(B, k=3, min_leg=3.0, life=100, hold=300):
    h, l, o, c, a = B["h"], B["l"], B["o"], B["c"], B["atr"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig = []
    LV = (0.236, 0.5, 0.618, 0.786)
    for d in (1, -1):
        tops = sh if d > 0 else sl
        bots = sl if d > 0 else sh
        for ph in tops:
            j = np.searchsorted(bots, ph, side="left") - 1
            if j < 0:
                continue
            pl = bots[j]
            hi_, lo_ = (h[ph], l[pl]) if d > 0 else (l[ph], h[pl])
            rng = (hi_ - lo_) * d
            ai = a[ph + k] if ph + k < B["n"] else np.nan
            if not (np.isfinite(ai) and rng >= min_leg * ai):
                continue
            lv = [hi_ - d * x * rng for x in LV]
            start = ph + k + 1
            done = False
            for i in range(start, min(start + life, B["n"] - 2)):
                if ((h[i] if d > 0 else l[i]) - hi_) * d > 0:
                    break                                          # new extreme -> a new leg starts
                if (c[i] - lo_) * d < 0:
                    break                                          # below 100% -> trend over
                for x in lv:
                    touched = (l[i] <= x) if d > 0 else (h[i] >= x)
                    held = (c[i] - x) * d > 0
                    if touched and held:
                        j2 = i + 1                                 # confirmation candle
                        if (c[j2] - o[j2]) * d > 0 and (c[j2] - x) * d > 0:
                            st = x - d * a[j2]
                            ext = lo_ + d * 1.618 * rng
                            sig.append((j2, d, st, [(hi_, 0.5), (ext, 0.5)], {"be": True}))
                            done = True
                        break
                if done:
                    break
    return sig, None


# ------------------------------------------------------------------ 10 "Double Your Account" (SSL + CMF + volatility osc.)
def ssl_cmf(B, ema_filter=False, k=3):
    """SSL channel(20) bullish cross + Chaikin Money Flow(20) > 0 + Volatility Oscillator(100) spike above its
    upper band; stop at the recent swing low; exit on the opposite SSL cross. Tip: only with the EMA200."""
    h, l, c, o = B["h"], B["l"], B["c"], B["o"]
    v = np.maximum(B.get("v", np.ones(B["n"])), 1)
    sh_, sl_ = L.sma(h, 20), L.sma(l, 20)
    hlv = np.zeros(B["n"], int)
    for i in range(1, B["n"]):
        hlv[i] = 1 if c[i] > sh_[i] else (-1 if c[i] < sl_[i] else hlv[i - 1])
    rngv = np.where(h > l, h - l, np.nan)
    mfm = np.nan_to_num(((c - l) - (h - c)) / rngv)
    cmf = (pd.Series(mfm * v).rolling(20).sum() / pd.Series(v).rolling(20).sum()).to_numpy()
    spike = c - o
    band = pd.Series(spike).rolling(100).std().to_numpy()
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig = []
    for i in range(210, B["n"] - 1):
        for d in (1, -1):
            if not (hlv[i] == d and hlv[i - 1] == -d):
                continue
            if not (cmf[i] * d > 0 and spike[i] * d > band[i]):
                continue
            if ema_filter and (c[i] - B["ema200"][i]) * d <= 0:
                continue
            p = last_swing_low(sl, i, k, l, below=c[i]) if d > 0 else last_swing_low(sh, i, k, -h, below=-c[i])
            if p < 0:
                continue
            sig.append((i, d, l[p] if d > 0 else h[p], [], {}))
    ex = {1: hlv == -1, -1: hlv == 1}
    return sig, lambda d: ex[d]


# ------------------------------------------------------------------ 11 candlestick guide (patterns at support / resistance)
def sr_levels(B, k=5, tol=0.3, look=300):
    """Support (resistance) level per bar: the nearest pivot low (high) below (above) price that was
    touched by at least 2 pivots within tol x ATR in the last `look` bars (all confirmed by bar i)."""
    h, l, c, a, n = B["h"], B["l"], B["c"], B["atr"], B["n"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sup, res = np.full(n, np.nan), np.full(n, np.nan)
    for arr, piv, out, d in ((l, sl, sup, 1), (h, sh, res, -1)):
        for i in range(look, n):
            j1 = np.searchsorted(piv, i - k, side="right")
            j0 = np.searchsorted(piv, i - look, side="left")
            ps = piv[j0:j1]
            if len(ps) < 2 or not np.isfinite(a[i]):
                continue
            vals = arr[ps]
            best = np.nan
            for v_ in vals:
                if (c[i] - v_) * d <= 0:
                    continue
                if (np.abs(vals - v_) <= tol * a[i]).sum() >= 2:
                    if not np.isfinite(best) or abs(c[i] - v_) < abs(c[i] - best):
                        best = v_
            out[i] = best
    return sup, res


def candles(B, which):
    """Video patterns, each at a 2-touch support (long) / resistance (short) unless noted. The video gives no
    stop or target -> A: stop beyond the pattern's extreme - 1 ATR (the channel's own stop rule), target 2R."""
    o, h, l, c, a, n = B["o"], B["h"], B["l"], B["c"], B["atr"], B["n"]
    body, rng_ = np.abs(c - o), h - l
    lw, uw = np.minimum(o, c) - l, h - np.maximum(o, c)
    if which not in ("momentum", "marubozu"):
        if "_sr" not in B:
            B["_sr"] = sr_levels(B)
        sup, res = B["_sr"]
    sig = []
    for i in range(310, n - 1):
        ai = a[i]
        if not (np.isfinite(ai) and ai > 0):
            continue
        for d in (1, -1):
            if which not in ("momentum", "marubozu"):
                lv = sup[i] if d > 0 else res[i]
                if not np.isfinite(lv):
                    continue
                near = (abs(l[i] - lv) <= 0.3 * ai) if d > 0 else (abs(h[i] - lv) <= 0.3 * ai)
                if not near:
                    continue
            ok, ext = False, (l[i] if d > 0 else h[i])
            if which == "engulfing":
                ok = ((c[i - 1] - o[i - 1]) * d < 0 and (c[i] - o[i]) * d > 0 and
                      (o[i] - c[i - 1]) * d <= 0 and (c[i] - o[i - 1]) * d > 0)
                ext = min(l[i], l[i - 1]) if d > 0 else max(h[i], h[i - 1])
            elif which == "multi_wick":
                w = lw if d > 0 else uw
                ok = all(w[x] >= body[x] and w[x] > 0 for x in (i - 2, i - 1, i))
                ext = l[i - 2:i + 1].min() if d > 0 else h[i - 2:i + 1].max()
            elif which == "doji":                                  # doji after a move, then 2 candles confirm
                j = i - 2
                ok = (rng_[j] > 0 and body[j] <= 0.1 * rng_[j] and (c[j] - c[j - 5]) * d < 0 and
                      (c[i - 1] - o[i - 1]) * d > 0 and (c[i] - o[i]) * d > 0)
                ext = l[j:i + 1].min() if d > 0 else h[j:i + 1].max()
            elif which == "hammer":
                w, w2 = (lw, uw) if d > 0 else (uw, lw)
                ok = rng_[i] > 0 and w[i] >= 2 * body[i] and w2[i] <= 0.3 * rng_[i] and body[i] >= 0.1 * rng_[i]
            elif which == "tweezer":
                ok = ((c[i - 1] - o[i - 1]) * d < 0 and (c[i] - o[i]) * d > 0 and
                      (abs(l[i] - l[i - 1]) if d > 0 else abs(h[i] - h[i - 1])) <= 0.1 * ai and
                      ((lw if d > 0 else uw)[i - 1] > 0) and ((lw if d > 0 else uw)[i] > 0))
                ext = min(l[i], l[i - 1]) if d > 0 else max(h[i], h[i - 1])
            elif which == "momentum":                              # sideways market, then a 2-3x candle
                prev = rng_[i - 10:i].mean()
                box = h[i - 20:i].max() - l[i - 20:i].min()
                ok = rng_[i] >= 2 * prev and box <= 4 * ai and (c[i] - o[i]) * d > 0.6 * rng_[i]
            elif which == "marubozu":
                ok = (c[i] - o[i]) * d > 0 and body[i] >= ai and lw[i] + uw[i] <= 0.05 * rng_[i]
            if ok:
                sig.append((i, d, ext - d * ai, [(2.0, 1.0)], {"in_R": True}))
    return sig, None


# ------------------------------------------------------------------ registry + main
def tests():
    """(rule label, timeframes, function(B) -> (signals, exit_fn)). Labels start with the video number."""
    T = [
        ("01 CHART-DOES-THIS (3 shrinking drops + RSI div + EMA50/pivot/level break)", ("m15", "h1", "h4", "d1"),
         lambda B: chart_buy(B)),
        ("05a DEMA200 + SUPERTREND(12,3), exit on flip", ("m15", "h1", "h4"), lambda B: dema_st(B)),
        ("05b DEMA200 + SUPERTREND + Fib-Bollinger exit", ("m15", "h1", "h4"), lambda B: dema_st(B, True)),
        ("06 RSI SCALP (Chandelier 1/2.3 + RSI25>SMA150 + EMA200, 4 targets)", ("m5", "m15", "h1"), lambda B: rsi_scalp(B)),
        ("07a SUPERTREND(10,3) base", ("m15", "h1", "h4", "d1"), lambda B: confirm(B, "st", None)),
        ("07b SUPERTREND + Donchian ribbon filter", ("m15", "h1", "h4", "d1"), lambda B: confirm(B, "st", "ribbon")),
        ("07c SUPERTREND + all-green (FMUS-style) filter", ("m15", "h1", "h4", "d1"), lambda B: confirm(B, "st", "fmus")),
        ("07d EMA50/200 cross base", ("h1", "h4", "d1"), lambda B: confirm(B, "ema", None)),
        ("07e EMA50/200 cross + Donchian ribbon filter", ("h1", "h4", "d1"), lambda B: confirm(B, "ema", "ribbon")),
        ("07f EMA50/200 cross + all-green filter", ("h1", "h4", "d1"), lambda B: confirm(B, "ema", "fmus")),
        ("09 FIB GUIDE (respected level + confirmation, half at 0%, rest 161.8%)", ("m15", "h1", "h4", "d1"),
         lambda B: fib_guide(B)),
        ("10a SSL(20) + CMF + volatility osc., exit opposite SSL", ("m15", "h1", "h4"), lambda B: ssl_cmf(B)),
        ("10b same + EMA200 filter (video tip)", ("m15", "h1", "h4"), lambda B: ssl_cmf(B, True)),
    ]
    for w in ("engulfing", "multi_wick", "doji", "hammer", "tweezer", "momentum", "marubozu"):
        T.append((f"11 CANDLE {w} (at 2-touch S/R; stop beyond -1 ATR, 2R)", ("m15", "h1", "h4", "d1"),
                  (lambda B, w=w: candles(B, w))))
    T += EXTRA_TESTS
    return T


EXTRA_TESTS: list = []          # rules from the later videos are appended below


def summarize(df, title):
    L_ = [title, ""]
    for rule, g0 in df.groupby("rule", sort=True):
        for tf, g in g0.groupby("tf", sort=False):
            L_.append(f"== {rule}  [{tf}]")
            for lab, col in (("A video exits", "R"), ("B usual exits", "R_usual")):
                n, mu, t, w = E.stats(g[col].to_numpy(float))
                gg = g[np.isfinite(g[col])]
                if n < 3:
                    L_.append(f"   {lab}: {n} trades")
                    continue
                mp = gg.groupby("market")[col].mean()
                half = gg.sort_values("ny")
                h1, h2 = half[col].iloc[:len(half) // 2].mean(), half[col].iloc[len(half) // 2:].mean()
                L_.append(f"   {lab}: {n:>5} trades  win {100*w:3.0f}%  avg {mu:+.3f}R  t {t:+5.1f}  total {gg[col].sum():+8.1f}R"
                          f"  | 1st half {h1:+.3f} 2nd half {h2:+.3f} | markets + {int((mp > 0).sum())}/{len(mp)}")
            L_.append(f"   coin (random side, same entry/stop/exit bar): {g.coin.mean():+.3f}R | median spread {g.cost.median():.2f}R"
                      f" | median bars held {g.bars.median():.0f} | {g.ny.min():%Y-%m} -> {g.ny.max():%Y-%m}")
            best = g.groupby("market").R.agg(["count", "mean"])
            best = best[best["count"] >= 20].sort_values("mean")
            if len(best):
                L_.append(f"   best market (A): {best.index[-1]} {best['mean'].iloc[-1]:+.3f}R on {int(best['count'].iloc[-1])};"
                          f" worst: {best.index[0]} {best['mean'].iloc[0]:+.3f}R")
            L_.append("")
    return "\n".join(L_)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1] if len(sys.argv) > 1 else None
    rows = []
    T = [t + ("mkt",) for t in tests()] + [t + ("lim",) for t in LIMIT_TESTS]
    pre = None if only is None else tuple(only.split(","))
    T = [t for t in T if pre is None or t[0].startswith(pre)]
    mk = [x for x in os.environ.get("R24_MARKETS", "").split(",") if x] or MARKETS
    for m in mk:
        for tf in ("m5", "m15", "m30", "h1", "h4", "d1"):
            todo = [t for t in T if tf in t[1]]
            if not todo:
                continue
            B = R23.load(m, tf)
            if B is None:
                continue
            for label, _, fn, kind in todo:
                if kind == "lim":
                    rs = limit_rows(B, fn(B))
                else:
                    sig, ex = fn(B)
                    rs = L.run_market(B, sig, ex)
                for r in rs:
                    r.update(rule=label, tf=tf.upper(), market=m)
                    rows.append(r)
        print(f"[r24] {m} done ({len(rows)} rows)", flush=True)
    # ATR-stop video: same entries, stop at the swing low vs swing low - 1 ATR
    if pre is None or "03" in pre:
        for m in mk:
            for tf in ("m15", "h1", "h4", "d1"):
                B = R23.load(m, tf)
                if B is None:
                    continue
                for ab in (False, True):
                    for ft in (False, True):
                        lab = (f"03 STOP {'swing low - 1 ATR' if ab else 'at swing low'}"
                               f" / target {'fixed price' if ft else '2R'}")
                        for r in run_atr_stop(B, ab, ft):
                            r.update(rule=lab, tf=tf.upper(), market=m)
                            rows.append(r)
        print("[r24] 03 ATR stop done", flush=True)
    df = pd.DataFrame(rows)
    tag = (only or "all").replace(",", "_") + ("_" + "_".join(mk) if len(mk) < len(MARKETS) else "")
    df.to_csv(OUT / f"trades_{tag}.csv", index=False)
    txt = summarize(df, "ROUND 24 - Trading Lab videos, exact rules (A = video exits, B = usual exits: 1.5 ATR stop, 2R, "
                        "EMA200 direction).\nReal spread + swap, stop-first, exits at the next open after a close signal.")
    if "03 STOP" in " ".join(df.rule.unique()):
        s = df[df.rule.str.startswith("03")].groupby("rule").agg(trades=("R", "size"), stopped=("stop_hit", "mean"),
                                                               avgR=("R", "mean"))
        txt += "\n03 stop-out rate on identical entries:\n" + s.to_string() + "\n"
    print(txt)
    (OUT / f"summary_{tag}.txt").write_text(txt, encoding="utf-8")


# ------------------------------------------------------------------ limit-order helper (E.run_orders = fill-order safe)
def limit_rows(B, orders):
    rows = E.run_orders(B, orders)
    for r in rows:
        r["bars"] = np.nan
    return rows


# ------------------------------------------------------------------ 12 "Secret Formula" S/R: H1 zones, lower-chart break
def sr_formula(B, k=2, wait=20):
    """H1 2-touch levels (zones = +-0.3 H1 ATR). Price tags a resistance zone, then within `wait` bars a close
    below the last minor swing low AND below EMA20 AND below the daily pivot -> short next open. Stop above the
    highest high since the touch (+0.1 ATR). Target: the nearest H1 support below. Mirror for longs."""
    if B.get("_h1") is None:
        B["_h1"] = R23.load(B["m"], "h1")
    H = B["_h1"]
    if "_sr" not in H:
        H["_sr"] = sr_levels(H)
    sup1, res1 = H["_sr"]
    hend = H["t"] + np.timedelta64(60, "m")
    tclose = B["t"] + np.timedelta64(B["tf"], "m")
    idx = R23.latest_done(hend, tclose)
    ok = idx >= 0
    sup = np.where(ok, sup1[np.maximum(idx, 0)], np.nan)
    res = np.where(ok, res1[np.maximum(idx, 0)], np.nan)
    ha = np.where(ok, H["atr"][np.maximum(idx, 0)], np.nan)
    h, l, c, a = B["h"], B["l"], B["c"], B["atr"]
    e20, pv = L.ema(c, 20), L.daily_pivot(B)
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig, i, n = [], 300, B["n"]
    while i < n - 1:
        took = False
        for d in (-1, 1):
            lv = res[i] if d < 0 else sup[i]
            if not (np.isfinite(lv) and np.isfinite(ha[i])):
                continue
            tag = (h[i] >= lv - 0.3 * ha[i]) if d < 0 else (l[i] <= lv + 0.3 * ha[i])
            if not tag:
                continue
            for j in range(i + 1, min(i + wait, n - 1)):
                p = last_swing_low(sl, j, k, l) if d < 0 else last_swing_low(sh, j, k, -h)
                if p < 0:
                    break
                brk = (c[j] < l[p]) if d < 0 else (c[j] > h[p])
                if brk and (c[j] - e20[j]) * d > 0 and (c[j] - pv[j]) * d > 0:
                    st = (h[i:j + 1].max() + 0.1 * a[j]) if d < 0 else (l[i:j + 1].min() - 0.1 * a[j])
                    tg = sup[j] if d < 0 else res[j]
                    if np.isfinite(tg) and (tg - c[j]) * d > 0:
                        sig.append((j, d, st, [(tg, 1.0)], {}))
                        i, took = j, True
                    break
            if took:
                break
        i += 1
    return sig, None


# ------------------------------------------------------------------ 13 "Amazing Entries" risk entry (supply/demand limit)
def sd_risk_entry(B, k=3, life=50):
    """Downtrend (EMA50 < EMA200) + bearish break of structure (close below the last swing low). Supply zone =
    the swing-high candle before the break (wick high to body low). SELL LIMIT at the zone's middle, stop just
    above the zone (+0.1 ATR), target = the low of the break leg (next support). Mirror for longs."""
    o, h, l, c, a = B["o"], B["h"], B["l"], B["c"], B["atr"]
    e50, e200 = L.ema(c, 50), B["ema200"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    orders, used = [], set()
    for i in range(210, B["n"] - 1):
        for d in (-1, 1):
            if (e50[i] - e200[i]) * d <= 0:
                continue
            p = last_swing_low(sl, i, k, l) if d < 0 else last_swing_low(sh, i, k, -h)
            if p < 0 or (d, p) in used:
                continue
            brk = (c[i] < l[p] <= c[i - 1]) if d < 0 else (c[i] > h[p] >= c[i - 1])
            if not brk:
                continue
            q = last_swing_low(sh, i, k, -h) if d < 0 else last_swing_low(sl, i, k, l)
            if q < 0 or q < p - 200:
                continue
            used.add((d, p))
            if d < 0:
                top, bot = h[q], min(o[q], c[q])
                tgt = l[q:i + 1].min()
            else:
                top, bot = l[q], max(o[q], c[q])
                tgt = h[q:i + 1].max()
            mid = (top + bot) / 2
            stop = top - d * 0.1 * a[i]
            orders.append((i, i + 1, i + life, i + life + 300, d, mid, stop, tgt))
    return orders


# ------------------------------------------------------------------ 14 "Most Powerful Strategy" (false breakout + 2 lower lows + FVG 50%)
def fvg_fakeout(B, k=2, kk=5, life=40):
    """Key level = swing high (kk=5 pivot). False breakout: the first bar after it that trades above it closes
    back below. Then two lower lows (k=2 pivot lows, each lower). A bearish FVG (high[j] < low[j-2]) formed in
    the leg into the second low; SELL LIMIT at the FVG middle (the highest FVG if several), stop at the fakeout
    high (the recent swing high), target = the low where the move into the level started. Mirror for longs."""
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    SH, SL = L.pivots(h, kk)[0], L.pivots(l, kk)[1]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    out = []
    for d in (-1, 1):
        lev_piv = SH if d < 0 else SL
        start_piv = SL if d < 0 else SH
        minor = sl if d < 0 else sh
        ex, opp = (h, l) if d < 0 else (l, h)
        for pk in lev_piv:
            lv = ex[pk]
            st0 = pk + kk + 1
            fb = -1
            for j in range(st0, min(st0 + 100, n - 1)):
                if (h[j] > lv) if d < 0 else (l[j] < lv):
                    if (c[j] - lv) * d > 0:
                        fb = j
                    break
            if fb < 0:
                continue
            js = minor[(minor > fb) & (minor < fb + 60)]
            lows = []
            for q in js:
                if not lows or (opp[q] - opp[lows[-1]]) * d > 0:
                    lows.append(q)
                if len(lows) == 2:
                    break
            if len(lows) < 2:
                continue
            q1, q2 = lows
            seg = ex[fb:q2 + 1]
            fk_ext = seg.max() if d < 0 else seg.min()            # recent swing high = the fakeout extreme
            gaps = []
            for j in range(q1 + 1, q2 + 1):
                if d < 0 and h[j] < l[j - 2]:
                    gaps.append((l[j - 2], h[j]))
                if d > 0 and l[j] > h[j - 2]:
                    gaps.append((h[j - 2], l[j]))
            if not gaps:
                continue
            g = max(gaps, key=lambda x: x[0]) if d < 0 else min(gaps, key=lambda x: x[0])
            mid = (g[0] + g[1]) / 2
            js2 = start_piv[start_piv < pk]
            if not len(js2):
                continue
            tgt = opp[js2[-1]]
            conf = q2 + k
            if (tgt - mid) * d <= 0 or (fk_ext - mid) * d >= 0:
                continue
            out.append((conf, conf + 1, conf + life, conf + life + 300, d, mid, fk_ext, tgt))
    return out


# ------------------------------------------------------------------ 15 "Hedge Funds Manipulate" volume heuristic
def manip(B, vm=2.0, rm=0.5):
    """Tick volume >= 2 x its 20-bar average on a small candle (range < 0.5 ATR) -> long (video: a pump often
    follows). The video gives no exits -> 1.5 ATR stop, 2R target."""
    h, l, a, v = B["h"], B["l"], B["atr"], B["v"]
    vavg = pd.Series(v).rolling(20).mean().shift(1).to_numpy()
    sig = []
    for i in range(60, B["n"] - 1):
        if np.isfinite(a[i]) and v[i] >= vm * vavg[i] and (h[i] - l[i]) < rm * a[i]:
            sig.append((i, 1, (lambda fp, a_=a[i]: fp - 1.5 * a_), [(2.0, 1.0)], {"in_R": True}))
    return sig, None


# ------------------------------------------------------------------ 16 Triangle breakout (measured move)
def triangle(B, k=3, max_len=120):
    """Last two pivot highs falling or flat and last two pivot lows rising or flat (converging lines). A close
    beyond a line before the apex -> trade the break at the next open. Target = pattern height (highest high -
    lowest low of the pattern) from the breakout close. Stop (not given) = the opposite line at the break bar."""
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig, last_used = [], -1
    for i in range(50, n - 1):
        j1 = np.searchsorted(sh, i - k, side="right")
        j2 = np.searchsorted(sl, i - k, side="right")
        if j1 < 2 or j2 < 2:
            continue
        h1, h2, l1, l2 = sh[j1 - 2], sh[j1 - 1], sl[j2 - 2], sl[j2 - 1]
        first = min(h1, l1)
        if first <= last_used or i - first > max_len:
            continue
        if not (h[h2] <= h[h1] and l[l2] >= l[l1]) or (h[h2] == h[h1] and l[l2] == l[l1]):
            continue
        su = (h[h2] - h[h1]) / (h2 - h1)
        sd = (l[l2] - l[l1]) / (l2 - l1)
        if su - sd >= 0:
            continue
        up_i, up_p = h[h1] + su * (i - h1), h[h1] + su * (i - 1 - h1)
        lo_i, lo_p = l[l1] + sd * (i - l1), l[l1] + sd * (i - 1 - l1)
        apex = h1 + (l[l1] + sd * (h1 - l1) - h[h1]) / (su - sd)
        if i >= apex or up_i <= lo_i:
            continue
        height = max(h[h1], h[h2]) - min(l[l1], l[l2])
        if c[i] > up_i and c[i - 1] <= up_p:
            sig.append((i, 1, lo_i, [(c[i] + height, 1.0)], {}))
            last_used = i
        elif c[i] < lo_i and c[i - 1] >= lo_p:
            sig.append((i, -1, up_i, [(c[i] - height, 1.0)], {}))
            last_used = i
    return sig, None


# ------------------------------------------------------------------ 17 "I Tested Divergences" (N-day low close, RSI not)
def div_nday(B, N=2, rlen=14):
    """Long: the close is the lowest close of the last N days but RSI is not at its lowest of those N days.
    Exit (video: 'sell at the close based on mean reversion', not defined) = close above the previous day's
    high, or 10 days. No stop in the video -> 3 ATR disaster stop only defines 1R."""
    c, h, a = B["c"], B["h"], B["atr"]
    r = R23.rsi(c, rlen)
    lowc = pd.Series(c).rolling(N + 1).min().to_numpy()
    lowr = pd.Series(r).rolling(N + 1).min().to_numpy()
    sig = []
    for i in range(30, B["n"] - 1):
        if np.isfinite(a[i]) and c[i] <= lowc[i] and r[i] > lowr[i]:
            sig.append((i, 1, (lambda fp, a_=a[i]: fp - 3 * a_), [], {}))
    ex = c > np.r_[np.inf, h[:-1]]
    return sig, (lambda d: ex)


EXTRA_TESTS += [
    ("12 S/R FORMULA (H1 zone tag + lower-chart swing/EMA20/pivot break, target next level)", ("m5", "m15"),
     lambda B: sr_formula(B)),
    ("15a MANIPULATION volume >= 2x avg + candle < 0.5 ATR -> long", ("m15", "h1", "h4", "d1"), lambda B: manip(B)),
    ("15b same, looser (volume >= 1.5x, candle < 0.8 ATR)", ("m15", "h1", "h4", "d1"), lambda B: manip(B, 1.5, 0.8)),
    ("16 TRIANGLE breakout, measured-move target", ("h1", "h4", "d1"), lambda B: triangle(B)),
]
for _N in (2, 5, 10):
    for _r in (2, 14):
        EXTRA_TESTS.append((f"17 DIVERGENCE N={_N} RSI({_r}), exit close > prior high / 10 days", ("d1",),
                            (lambda B, N=_N, r=_r: div_nday(B, N, r))))
LIMIT_TESTS = [
    ("13 SUPPLY/DEMAND risk entry (BOS + limit at zone middle, target leg low)", ("h1", "h4", "d1"), sd_risk_entry),
    ("14 FAKEOUT + 2 LOWER LOWS + FVG 50% limit", ("m15", "h1", "h4"), fvg_fakeout),
]


# ------------------------------------------------------------------ 18 "Profited 1040%" (0.5-0.618 box, retest, buy at 0.88)
def fib1040(B, lvl=0.88, k=5, min_leg=4.0, life=300):
    """Leg = pivot low -> pivot high, at least 4 ATR. Step B: the first pullback reaches the 0.5 level but never
    goes below 0.618. Step C: price comes back into 0.382-0 without making a new high. Step D: BUY LIMIT at the
    0.88 level (0.886 variant), stop just below the 1 level (the leg low), target the 0 level (the leg high).
    A new high (target reached first) cancels. Mirror for shorts."""
    h, l, a, n = B["h"], B["l"], B["atr"], B["n"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    out = []
    for d in (1, -1):
        tops, bots = (sh, sl) if d > 0 else (sl, sh)
        hi_a, lo_a = (h, l) if d > 0 else (l, h)
        for ph in tops:
            j = np.searchsorted(bots, ph, side="left") - 1
            if j < 0:
                continue
            pl = bots[j]
            top, bot = hi_a[ph], lo_a[pl]
            rng = (top - bot) * d
            ai = a[min(ph + k, n - 1)]
            if not (np.isfinite(ai) and rng >= min_leg * ai):
                continue
            lv = lambda x: top - d * x * rng
            stage, i = 0, ph + k + 1
            while i < min(ph + k + 1 + life, n - 1):
                hh, ll = (h[i], l[i]) if d > 0 else (-l[i], -h[i])
                T, x50, x618, x382 = top * d, lv(.5) * d, lv(.618) * d, lv(.382) * d
                if hh > T:                                         # new high -> setup void
                    break
                if stage == 0 and ll <= x50:
                    if ll < x618:
                        break                                      # went past the box
                    stage = 1
                elif stage == 1:
                    if ll < x618:
                        break
                    if hh >= x382:
                        stage = 2
                if stage == 2:
                    stop = bot - d * 0.1 * ai
                    out.append((i, i + 1, i + life, i + life + 300, d, lv(lvl), stop, top))
                    break
                i += 1
    return out


# ------------------------------------------------------------------ 19 Reversal / liquidity grab
def liq_grab(B, k=5):
    """Support = pivot low. Grab candle: trades below it and closes back above. Entry when a later close (within
    3 bars) is above the grab candle's high -> next open. Stop just below the grab low (-0.1 ATR), target the
    recent high (highest high between the support pivot and the grab). Mirror for shorts."""
    h, l, c, a, n = B["h"], B["l"], B["c"], B["atr"], B["n"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig = []
    for d in (1, -1):
        piv = sl if d > 0 else sh
        lo_a, hi_a = (l, h) if d > 0 else (h, l)
        for p in piv:
            lv = lo_a[p]
            for g in range(p + k + 1, min(p + k + 200, n - 4)):
                if (lo_a[g] - lv) * d < 0:                         # traded through the level
                    if (c[g] - lv) * d > 0:                        # closed back -> liquidity grab
                        for e in range(g + 1, g + 4):
                            if (c[e] - hi_a[g]) * d > 0:
                                tg = hi_a[p:g + 1].max() if d > 0 else hi_a[p:g + 1].min()
                                sig.append((e, d, lo_a[g] - d * 0.1 * a[g], [(tg, 1.0)], {}))
                                break
                    break
    return sig, None


# ------------------------------------------------------------------ 20 / 21 order blocks and supply-demand zones
def zones(B, k=3, impulse=2.0, look=5):
    """Zone candle = the last opposite-coloured candle before an aggressive move: from its close, price travels
    >= `impulse` ATR within `look` bars AND breaks structure (closes beyond the last pivot high/low)."""
    o, h, l, c, a, n = B["o"], B["h"], B["l"], B["c"], B["atr"], B["n"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    Z = []
    for z in range(210, n - look - 1):
        if not np.isfinite(a[z]):
            continue
        for d in (1, -1):
            if (c[z] - o[z]) * d >= 0 or (c[z + 1] - o[z + 1]) * d <= 0:
                continue
            seg = slice(z + 1, z + 1 + look)
            move = (h[seg].max() - c[z]) if d > 0 else (c[z] - l[seg].min())
            if move < impulse * a[z]:
                continue
            p = last_swing_low(sh, z, k, -h) if d > 0 else last_swing_low(sl, z, k, l)
            if p < 0:
                continue
            lvl = h[p] if d > 0 else l[p]
            if not ((c[seg] - lvl) * d > 0).any():
                continue
            fvg = (l[z + 2] > h[z]) if d > 0 else (h[z + 2] < l[z])
            Z.append((z, d, fvg))
    return Z


def ob_confirm(B, min_size=0.3, life=200):
    """'Copy Hedge Funds' order blocks (H1): first return to an untouched block; a candle that wicks into the
    block and closes back in the trade direction (green for longs) is the confirmation -> enter at its close
    (next open). Ignore small blocks (< 0.3 ATR) and blocks broken by a close beyond them. Stop just below the
    block (-0.1 ATR), target = the high of the move away from the block."""
    o, h, l, c, a, n = B["o"], B["h"], B["l"], B["c"], B["atr"], B["n"]
    sig = []
    for z, d, _ in zones(B):
        top, bot = h[z], l[z]
        if top - bot < min_size * a[z]:
            continue
        near, far = (top, bot) if d > 0 else (bot, top)
        for i in range(z + 6, min(z + life, n - 1)):              # the block is only known after bar z+5
            if (c[i] - far) * d < 0:
                break                                              # block broken
            touched = (l[i] <= near) if d > 0 else (h[i] >= near)
            if touched:
                if (c[i] - o[i]) * d > 0 and (c[i] - far) * d > 0:
                    tg = h[z:i].max() if d > 0 else l[z:i].min()
                    sig.append((i, d, far - d * 0.1 * a[i], [(tg, 1.0)], {}))
                break                                              # first touch only
    return sig, None


def sd_zone(B, need_fvg=False, life=200):
    """'Ultimate Supply Demand Guide': zone = whole zone candle (low-high). LIMIT at the zone's near edge on the
    first return, stop just beyond the zone (-0.1 ATR), target = the extreme of the move away. need_fvg = the
    video's trick (a fair value gap starting at the zone candle)."""
    h, l, a = B["h"], B["l"], B["atr"]
    orders = []
    for z, d, fvg in zones(B):
        if need_fvg and not fvg:
            continue
        top, bot = h[z], l[z]
        near, far = (top, bot) if d > 0 else (bot, top)
        st = z + 6
        if st >= B["n"]:
            continue
        tg = h[z:st].max() if d > 0 else l[z:st].min()
        orders.append((st - 1, st, st + life, st + life + 300, d, near, far - d * 0.1 * a[z], tg))
    return orders


# ------------------------------------------------------------------ 22 Ep.4 wick sentiment (no level)
def wick(B):
    """Long lower wick (>= 2 x body and >= 50% of the range) -> long; long upper wick -> short. 1.5 ATR stop,
    2R target (no exits in the video). Checks the claim that wicks predict direction, more so on higher charts."""
    o, h, l, c, a = B["o"], B["h"], B["l"], B["c"], B["atr"]
    body, rg = np.abs(c - o), h - l
    lw, uw = np.minimum(o, c) - l, h - np.maximum(o, c)
    sig = []
    for i in range(20, B["n"] - 1):
        if not (np.isfinite(a[i]) and rg[i] > 0.5 * a[i]):
            continue
        for d, w in ((1, lw[i]), (-1, uw[i])):
            if w >= 2 * body[i] and w >= 0.5 * rg[i]:
                sig.append((i, d, (lambda fp, a_=a[i], d=d: fp - d * 1.5 * a_), [(2.0, 1.0)], {"in_R": True}))
    return sig, None


# ------------------------------------------------------------------ 23 "PERFECT Entries" golden zone (Williams fractals 10)
def fib_golden(B, n_fr=10, min_leg=4.0, life=200, ema_filter=False):
    """Williams Fractals (period 10) low -> high, leg >= 4 ATR. BUY LIMIT at the top of the golden zone (0.382),
    stop just below the zone (0.618 - 0.1 ATR), target = the high of the move. A new high first cancels.
    ema_filter: only above the 200 EMA (the video's confluence). Mirror for shorts."""
    h, l, a, c, n = B["h"], B["l"], B["atr"], B["c"], B["n"]
    sh, sl = L.pivots(h, n_fr)[0], L.pivots(l, n_fr)[1]
    out = []
    for d in (1, -1):
        tops, bots = (sh, sl) if d > 0 else (sl, sh)
        hi_a, lo_a = (h, l) if d > 0 else (l, h)
        for ph in tops:
            j = np.searchsorted(bots, ph, side="left") - 1
            if j < 0:
                continue
            pl = bots[j]
            top, bot = hi_a[ph], lo_a[pl]
            rng = (top - bot) * d
            conf = ph + n_fr
            if conf >= n - 1 or not (np.isfinite(a[conf]) and rng >= min_leg * a[conf]):
                continue
            if ema_filter and (c[conf] - B["ema200"][conf]) * d <= 0:
                continue
            ent, stop = top - d * 0.382 * rng, top - d * 0.618 * rng - d * 0.1 * a[conf]
            out.append((conf, conf + 1, conf + life, conf + life + 300, d, ent, stop, top))
    return out


EXTRA_TESTS += [
    ("19 LIQUIDITY GRAB reversal (close back + break of grab candle, target recent high)", ("m15", "h1", "h4", "d1"),
     lambda B: liq_grab(B)),
    ("20 ORDER BLOCK + confirmation candle (first touch)", ("m15", "h1", "h4"), lambda B: ob_confirm(B)),
    ("22 WICK sentiment (long lower wick -> up)", ("m15", "h1", "h4", "d1"), lambda B: wick(B)),
]
LIMIT_TESTS += [
    ("18a FIB 1040% (0.5-0.618 box, retest, limit 0.88, target the high)", ("m30", "h1", "h4"), lambda B: fib1040(B, 0.88)),
    ("18b same with 0.886", ("m30", "h1", "h4"), lambda B: fib1040(B, 0.886)),
    ("21a SUPPLY/DEMAND zone first return (limit at zone edge)", ("m15", "h1", "h4", "d1"), lambda B: sd_zone(B)),
    ("21b same, only zones with a fair value gap (video trick)", ("m15", "h1", "h4", "d1"), lambda B: sd_zone(B, True)),
    ("23a FIB GOLDEN ZONE (fractals 10, limit 0.382, stop below 0.618)", ("h1", "h4"), lambda B: fib_golden(B)),
    ("23b same + 200 EMA confluence", ("h1", "h4"), lambda B: fib_golden(B, ema_filter=True)),
]


# ------------------------------------------------------------------ 24 "Made Him 1.1 Million" (Donchian 96 + LWTI + volume, M5)
def lw_donchian(B, k=3):
    """Donchian(96): the bar's high reaches the upper band (a new 96-bar high vs the previous 96 bars) AND the
    Large Trade Index(25, smoothing 20) is green (smoothed 25-bar momentum > 0) AND volume > its 30-bar average
    on a green bar -> long next open. Stop just below the middle line (-0.1 ATR); if that is more than 3 ATR
    away ('huge gap') the recent swing low. Target 2R. Mirror for shorts."""
    o, h, l, c, a, v = B["o"], B["h"], B["l"], B["c"], B["atr"], B["v"]
    up = pd.Series(h).rolling(96).max().shift(1).to_numpy()
    dn = pd.Series(l).rolling(96).min().shift(1).to_numpy()
    mid = (up + dn) / 2
    mom = L.sma(c - np.r_[np.full(25, np.nan), c[:-25]], 20)
    vma = L.sma(v, 30)
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig = []
    for i in range(130, B["n"] - 1):
        if not (np.isfinite(mid[i]) and np.isfinite(a[i]) and np.isfinite(mom[i])):
            continue
        for d in (1, -1):
            touch = (h[i] >= up[i]) if d > 0 else (l[i] <= dn[i])
            if not (touch and mom[i] * d > 0 and v[i] > vma[i] and (c[i] - o[i]) * d > 0):
                continue
            st = mid[i] - d * 0.1 * a[i]
            if abs(c[i] - st) > 3 * a[i]:
                p = last_swing_low(sl, i, k, l, below=c[i]) if d > 0 else last_swing_low(sh, i, k, -h, below=-c[i])
                if p < 0:
                    continue
                st = l[p] if d > 0 else h[p]
            sig.append((i, d, st, [(2.0, 1.0)], {"in_R": True}))
    return sig, None


# ------------------------------------------------------------------ 26 "$70,536 in 60 days" (09:30-11:00 sweep + MSS + FVG)
def ny_sweep_fvg(B, k=2):
    """M5 (the M1 step done on M5: no long M1 history). Levels = previous NY day's high/low. Between 09:30 and
    11:00 ET price sweeps one level; then a close beyond the last minor swing on the other side (market
    structure shift) with a fair value gap in that leg; LIMIT at the gap's centre, stop beyond the whole move
    (the sweep extreme), target = the opposite level. Orders/fills only until 11:00; flat at the day's end."""
    h, l, c, t, n = B["h"], B["l"], B["c"], B["t"], B["n"]
    tod = (pd.DatetimeIndex(t).hour * 60 + pd.DatetimeIndex(t).minute).to_numpy()
    di = B["dayi"]
    g = pd.DataFrame({"d": di, "h": h, "l": l}).groupby("d").agg(h=("h", "max"), l=("l", "min"))
    pdh = pd.Series(di).map(g.h.shift(1)).to_numpy(float)
    pdl = pd.Series(di).map(g.l.shift(1)).to_numpy(float)
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    out, done_day = [], set()
    for i in range(300, n - 2):
        if not (570 <= tod[i] < 660) or di[i] in done_day or not np.isfinite(pdh[i]):
            continue
        for d, swept in ((-1, h[i] > pdh[i]), (1, l[i] < pdl[i])):
            if not swept:
                continue
            ext_i = i
            for j in range(i + 1, n - 1):
                if di[j] != di[i] or tod[j] >= 660:
                    break
                if (h[j] > h[ext_i]) if d < 0 else (l[j] < l[ext_i]):
                    ext_i = j
                p = last_swing_low(sl, j, k, l) if d < 0 else last_swing_low(sh, j, k, -h)
                if p < 0 or p < i - 30:
                    continue
                mss = (c[j] < l[p]) if d < 0 else (c[j] > h[p])
                if not mss:
                    continue
                gaps = [(l[x - 2], h[x]) for x in range(ext_i + 2, j + 1) if h[x] < l[x - 2]] if d < 0 else \
                       [(h[x - 2], l[x]) for x in range(ext_i + 2, j + 1) if l[x] > h[x - 2]]
                if not gaps:
                    break
                mid = sum(gaps[-1]) / 2
                stop = h[ext_i] if d < 0 else l[ext_i]
                tgt = pdl[i] if d < 0 else pdh[i]
                end_fill = j
                while end_fill + 1 < n and di[end_fill + 1] == di[i] and tod[end_fill + 1] < 660:
                    end_fill += 1
                end_day = end_fill
                while end_day + 1 < n and di[end_day + 1] == di[i]:
                    end_day += 1
                if (tgt - mid) * d > 0 and (stop - mid) * d < 0:
                    out.append((j, j + 1, end_fill, end_day, d, mid, stop, tgt))
                    done_day.add(di[i])
                break
            if di[i] in done_day:
                break
    return out


# ------------------------------------------------------------------ 28 smoothed Heikin Ashi (Jackvmk 10/10)
def smooth_ha(B, n1=10, n2=10):
    o, h, l, c = (L.ema(B[x], n1) for x in ("o", "h", "l", "c"))
    hc = (o + h + l + c) / 4
    ho = np.empty_like(hc)
    ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(hc)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    hh = np.maximum(h, np.maximum(ho, hc))
    hl = np.minimum(l, np.minimum(ho, hc))
    return L.ema(ho, n2), L.ema(hc, n2), L.ema(hh, n2), L.ema(hl, n2)


def sha_strategy(B, run=5, wait=30):
    """Strong move = at least `run` smoothed-HA candles of one colour; the colour flips; price pulls back into
    the smoothed HA body; a regular candle closes in the new direction -> enter next open. Stop at the pullback
    low. Half off at 1.5R, stop to entry, rest out when the smoothed HA flips back. Mirror for shorts."""
    o, h, l, c = B["o"], B["h"], B["l"], B["c"]
    so, sc, _, _ = smooth_ha(B)
    col = np.sign(sc - so).astype(int)
    sig, i, n = [], 50, B["n"]
    while i < n - 1:
        d = col[i]
        if d != 0 and col[i - 1] == -d and (col[i - run:i] == -d).all():
            for j in range(i + 1, min(i + wait, n - 1)):
                if col[j] != d:
                    break
                top, bot = max(so[j], sc[j]), min(so[j], sc[j])
                into = (l[j] <= top) if d > 0 else (h[j] >= bot)
                if into:
                    for e in range(j, min(j + 10, n - 1)):
                        if col[e] != d:
                            break
                        if (c[e] - o[e]) * d > 0:
                            st = l[j:e + 1].min() if d > 0 else h[j:e + 1].max()
                            sig.append((e, d, st, [(1.5, 0.5)], {"in_R": True, "be": True}))
                            i = e
                            break
                    break
        i += 1
    ex = {1: col == -1, -1: col == 1}
    return sig, lambda d: ex[d]


# ------------------------------------------------------------------ 29 "This Indicator Predicts The Future"
def mcginley(c, n=200):
    md = np.empty_like(c)
    md[0] = c[0]
    for i in range(1, len(c)):
        md[i] = md[i - 1] + (c[i] - md[i - 1]) / (n * (c[i] / md[i - 1]) ** 4)
    return md


def next_pivot(B, k=3, L_=20, H_=20, search=5000):
    """SSL Hybrid McGinley(200) bar colour (close beyond baseline +- 0.2 x EMA(TR,200)) + Volume Oscillator
    (EMA5 - EMA10 of volume) > 0 + the 'Next Pivot' projection: the past 20-bar window (searched only in the
    previous 5,000 bars, no look-ahead) most correlated with the last 20 bars; its next 20 bars give the
    projected path. Long when the projection ends higher, bars blue, oscillator > 0. Stop = recent swing low,
    target = recent swing high above price; skip if the projected path hits the stop before the target."""
    h, l, c, v, n = B["h"], B["l"], B["c"], B["v"], B["n"]
    base = mcginley(c, 200)
    rng = L.ema(L.true_range(B), 200)
    col = np.where(c > base + 0.2 * rng, 1, np.where(c < base - 0.2 * rng, -1, 0))
    vo = L.ema(v, 5) - L.ema(v, 10)
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    W = np.lib.stride_tricks.sliding_window_view(c, L_)
    sig = []
    prev = 0
    for i in range(search + L_ + H_ + 210, n - 1):
        cur = col[i] if vo[i] > 0 else 0
        if cur == 0 or cur == prev:
            prev = cur
            continue
        prev = cur
        d = cur
        x = W[i - L_ + 1]
        x = (x - x.mean()) / (x.std() + 1e-12)
        lo_s = i - search
        cand = W[lo_s:i - L_ - H_ + 1]                             # windows whose next 20 bars are known by bar i
        z = (cand - cand.mean(1, keepdims=True)) / (cand.std(1, keepdims=True) + 1e-12)
        best = int(np.argmax(z @ x)) + lo_s
        fut = c[best + L_:best + L_ + H_] / c[best + L_ - 1] * c[i]
        if (fut[-1] - c[i]) * d <= 0:
            continue
        if d > 0:
            p, q = last_swing_low(sl, i, k, l, below=c[i]), last_swing_low(sh, i, k, -h, below=-c[i])
            if p < 0 or q < 0:
                continue
            st, tg = l[p], h[q]
            hit_s = np.flatnonzero(fut <= st)
            hit_t = np.flatnonzero(fut >= tg)
        else:
            p, q = last_swing_low(sh, i, k, -h, below=-c[i]), last_swing_low(sl, i, k, l, below=c[i])
            if p < 0 or q < 0:
                continue
            st, tg = h[p], l[q]
            hit_s = np.flatnonzero(fut >= st)
            hit_t = np.flatnonzero(fut <= tg)
        if len(hit_s) and (not len(hit_t) or hit_s[0] < hit_t[0]):
            continue
        sig.append((i, d, st, [(tg, 1.0)], {}))
    return sig, None


# ------------------------------------------------------------------ 25 BNF (25-day deviation) on the trading markets
def bnf(B, dev=0.20):
    """Close at least 20% below its 25-period average, RSI(14) < 30, then the MACD histogram turns positive
    -> long next open. Stop below the lowest low of the last 5 bars; target = the 25-period average (the
    video's 'next resistance'; mean-reversion level). Long only."""
    l, c = B["l"], B["c"]
    m25 = L.sma(c, 25)
    r = R23.rsi(c)
    mm, s = L.macd(c)
    hist = mm - s
    sig, armed = [], -10 ** 9
    for i in range(40, B["n"] - 1):
        if c[i] <= m25[i] * (1 - dev) and r[i] < 30:
            armed = i
        if i - armed <= 10 and hist[i] > 0 >= hist[i - 1] and c[i] < m25[i]:
            sig.append((i, 1, l[i - 4:i + 1].min() * 0.999, [(m25[i], 1.0)], {}))
            armed = -10 ** 9
    return sig, None


EXTRA_TESTS += [
    ("24 LW DONCHIAN 96 + LWTI + volume, 2R", ("m5", "m15"), lambda B: lw_donchian(B)),
    ("25 BNF 20% below the 25-bar average + RSI<30 + MACD turn", ("h4", "d1"), lambda B: bnf(B)),
    ("28 SMOOTHED HEIKIN ASHI flip + pullback + candle, half 1.5R, rest on flip", ("m15", "h1", "h4", "d1"),
     lambda B: sha_strategy(B)),
    ("29 NEXT PIVOT projection + SSL McGinley 200 + volume osc.", ("m15", "h1", "h4"), lambda B: next_pivot(B)),
]
LIMIT_TESTS += [
    ("26 NY 09:30-11:00 PDH/PDL sweep + MSS + FVG centre (M5)", ("m5",), lambda B: ny_sweep_fvg(B)),
]


if __name__ == "__main__":
    main()
