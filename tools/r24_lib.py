"""ROUND 24 shared helpers (2026-11-22): indicators coded to the TradingView formulas the videos use,
and a trade walker for rules that exit on a signal or scale out at several targets.

Costs and fills are the same as rounds 21-23 (tools/video_r21_test.py): bid bars, ask = bid + max(recorded
spread, today's XM spread scaled to price), swap per night, stop checked first inside a bar, targets not
counted on the fill bar, exit signals act on the bar CLOSE and fill at the NEXT bar's open.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402

MARKETS = E.MARKETS


# ------------------------------------------------------------------ indicators
def rma(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def sma(x, n):
    return pd.Series(x).rolling(n).mean().to_numpy()


def true_range(B):
    h, l, c = B["h"], B["l"], B["c"]
    pc = np.r_[c[0], c[:-1]]
    return np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))


def tv_atr(B, n):
    return rma(true_range(B), n)


def dema(c, n):
    e1 = ema(c, n)
    return 2 * e1 - ema(e1, n)


def supertrend(B, p=10, m=3.0):
    """TradingView 'Supertrend' (KivancOzbilgic): hl2 source, ATR = RMA(TR, p).
    Returns (trend +1/-1, up line, down line)."""
    h, l, c = B["h"], B["l"], B["c"]
    a = tv_atr(B, p)
    src = (h + l) / 2
    n = len(c)
    up, dn, tr = np.full(n, np.nan), np.full(n, np.nan), np.ones(n, int)
    for i in range(n):
        u, d = src[i] - m * a[i], src[i] + m * a[i]
        if i > 0:
            u1 = up[i - 1] if np.isfinite(up[i - 1]) else u
            d1 = dn[i - 1] if np.isfinite(dn[i - 1]) else d
            u = max(u, u1) if c[i - 1] > u1 else u
            d = min(d, d1) if c[i - 1] < d1 else d
            t = tr[i - 1]
            if t == -1 and c[i] > d1:
                t = 1
            elif t == 1 and c[i] < u1:
                t = -1
            tr[i] = t
        up[i], dn[i] = u, d
    tr[:p] = 0
    return tr, up, dn


def chandelier(B, length=22, mult=3.0, use_close=True):
    """TradingView 'Chandelier Exit' (everget). Returns dir (+1/-1) per bar."""
    c = B["c"]
    a = mult * tv_atr(B, length)
    hi = pd.Series(c if use_close else B["h"]).rolling(length).max().to_numpy()
    lo = pd.Series(c if use_close else B["l"]).rolling(length).min().to_numpy()
    n = len(c)
    ls, ss, dr = np.full(n, np.nan), np.full(n, np.nan), np.ones(n, int)
    for i in range(n):
        L, S = hi[i] - a[i], lo[i] + a[i]
        if i > 0 and np.isfinite(ls[i - 1]):
            Lp, Sp = ls[i - 1], ss[i - 1]
            L = max(L, Lp) if c[i - 1] > Lp else L
            S = min(S, Sp) if c[i - 1] < Sp else S
            dr[i] = 1 if c[i] > Sp else (-1 if c[i] < Lp else dr[i - 1])
        ls[i], ss[i] = L, S
    return dr


def donchian_ribbon(B, dlen=20):
    """'Donchian Trend Ribbon' (LonesomeTheBlue): trend for lengths dlen..dlen-9; +1 only when all 10 up,
    -1 only when all 10 down, else 0."""
    h, l, c = B["h"], B["l"], B["c"]
    n = len(c)
    allt = []
    for L in range(dlen, dlen - 10, -1):
        hh = pd.Series(h).rolling(L).max().shift(1).to_numpy()
        ll = pd.Series(l).rolling(L).min().shift(1).to_numpy()
        t = np.zeros(n, int)
        for i in range(1, n):
            t[i] = 1 if c[i] > hh[i] else (-1 if c[i] < ll[i] else t[i - 1])
        allt.append(t)
    A = np.vstack(allt)
    return np.where((A == 1).all(0), 1, np.where((A == -1).all(0), -1, 0))


def macd(c, f=12, s=26, sig=9):
    m = ema(c, f) - ema(c, s)
    return m, ema(m, sig)


def daily_pivot(B):
    """Classic floor pivot P = (H + L + C) / 3 of the PREVIOUS NY day, per bar."""
    g = pd.DataFrame({"d": B["dayi"], "h": B["h"], "l": B["l"], "c": B["c"]}).groupby("d").agg(
        h=("h", "max"), l=("l", "min"), c=("c", "last"))
    p = ((g.h + g.l + g.c) / 3).shift(1)
    return pd.Series(B["dayi"]).map(p).to_numpy(float)


def pivots(x, k):
    """Swing points of series x confirmed k bars later: lists of (index, value) for highs and lows."""
    n = len(x)
    hs, ls = [], []
    for p in range(k, n - k):
        w = x[p - k:p + k + 1]
        if x[p] == w.max() and (w[:k] < x[p]).all():
            hs.append(p)
        if x[p] == w.min() and (w[:k] > x[p]).all():
            ls.append(p)
    return np.array(hs, int), np.array(ls, int)


# ------------------------------------------------------------------ trade walker
def walk_custom(B, fi, d, fp, stop, exit_sig=None, targets=(), be_after_first=False, end=None,
                trail_line=None, dyn_target=None):
    """One trade filled at bar fi (price fp, direction d). Returns (R, exit_index).
    stop: initial stop price. targets: [(price, fraction)], scaled out in order (not on the fill bar).
    exit_sig: bool array, True on bar k's close -> exit the rest at bar k+1's open.
    trail_line: optional array; the stop ratchets to it (in the trade's favour only).
    be_after_first: move the stop to the entry once the first target fills ("tp1": to that target).
    dyn_target: optional array; the rest exits at dyn_target[k] when bar k reaches it (not on the fill bar).
    Shorts pay the spread on exit (ask = bid + spread). Swap per night held, weighted by size."""
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    end = n - 1 if end is None else min(end, n - 1)
    risk = abs(fp - stop)
    if risk <= 0:
        return np.nan, fi
    C = B["C"]
    swn = (C["swl"] if d > 0 else C["sws"]) * (fp / C["swref"] if C["swref"] > 0 else 1.0)
    left, R, st, ti, k = 1.0, 0.0, stop, 0, fi
    pend_exit = False
    nights = 0.0
    for k in range(fi, end + 1):
        if k > fi:
            nights += left * (B["dayi"][k] - B["dayi"][k - 1])
        adj = 0.0 if d > 0 else sp[k]
        if pend_exit:
            px = o[k] + adj
            R += left * (px - fp) * d / risk
            left = 0.0
            break
        if trail_line is not None and k > fi and np.isfinite(trail_line[k - 1]):
            st = max(st, trail_line[k - 1]) if d > 0 else min(st, trail_line[k - 1])
        lo, hi = l[k] + adj, h[k] + adj
        if (d > 0 and lo <= st) or (d < 0 and hi >= st):
            op = o[k] + adj
            px = st if k == fi else (min(st, op) if d > 0 else max(st, op))
            R += left * (px - fp) * d / risk
            left = 0.0
            break
        if k > fi:
            while ti < len(targets) and left > 1e-9:
                tp, fr = targets[ti]
                if (d > 0 and hi >= tp) or (d < 0 and lo <= tp):
                    q = min(fr, left)
                    R += q * (tp - fp) * d / risk
                    left -= q
                    ti += 1
                    if ti == 1 and be_after_first:
                        lock = tp if be_after_first == "tp1" else fp      # "tp1": stop to the first target (r25)
                        st = max(st, lock) if d > 0 else min(st, lock)
                else:
                    break
            if left <= 1e-9:
                break
            if dyn_target is not None and np.isfinite(dyn_target[k]):
                tp = dyn_target[k]
                if (d > 0 and hi >= tp and tp > fp) or (d < 0 and lo <= tp and tp < fp):
                    R += left * (tp - fp) * d / risk
                    left = 0.0
                    break
        if exit_sig is not None and exit_sig[k] and k < end:
            pend_exit = True
    if left > 1e-9:
        px = c[k] + (0.0 if d > 0 else sp[k])
        R += left * (px - fp) * d / risk
    R += swn * nights / risk
    return R, k


def coin_matched(B, fi, ex, risk):
    """Random side, same entry bar, same stop distance, closed at the same exit bar (or stopped)."""
    o, sp = B["o"], B["sp"]
    rl, _ = walk_custom(B, fi, 1, o[fi] + sp[fi], o[fi] + sp[fi] - risk, end=ex)
    rs, _ = walk_custom(B, fi, -1, o[fi], o[fi] + risk, end=ex)
    return 0.5 * (rl + rs)


def usual_R(B, fi, sig_i, d, fp):
    """Version B: stop 1.5 ATR, target 3 ATR (2R), only with the EMA200 on the signal bar."""
    a = B["atr"][max(fi - 1, 0)]
    if not (np.isfinite(a) and a > 0 and (B["c"][sig_i] - B["ema200"][sig_i]) * d > 0):
        return np.nan, fi
    return E.trade_R(B, fi, B["n"] - 1, d, fp, fp - d * 1.5 * a, fp + d * 3.0 * a)


def run_market(B, signals, exit_fn, max_hold=None):
    """Market-order rules. signals: list of (sig_i, d, stop, targets, opts) decided on bar sig_i's close,
    filled at bar sig_i+1's open; one position at a time (signals already in time order).
    exit_fn(d) -> bool exit array or None. Returns rows with R (video exits), R_usual, coin."""
    rows, busy = [], -1
    o, sp, n = B["o"], B["sp"], B["n"]
    for sig_i, d, stop, targets, opts in sorted(signals, key=lambda x: x[0]):
        fi = sig_i + 1
        if fi >= n or fi <= busy:
            continue
        fp = o[fi] + (sp[fi] if d > 0 else 0.0)
        if callable(stop):
            stop = stop(fp)
        if (fp - stop) * d <= 0:
            continue
        risk = abs(fp - stop)
        tg = [(fp + d * x * risk, fr) if isinstance(x, (int, float)) and opts.get("in_R") else (x, fr)
              for x, fr in targets]
        if any((t - fp) * d <= 0 for t, _ in tg):
            continue
        end = n - 1 if max_hold is None else fi + max_hold
        R, ex = walk_custom(B, fi, d, fp, stop, exit_fn(d) if exit_fn else None, tg,
                            opts.get("be", False), end, opts.get("trail"),
                            opts.get("dyn_up") if d > 0 else opts.get("dyn_dn"))
        if not np.isfinite(R):
            continue
        rB, _ = usual_R(B, fi, sig_i, d, fp)
        rows.append({"ny": pd.Timestamp(B["t"][fi]), "dir": d, "R": R, "R_usual": rB,
                     "coin": coin_matched(B, fi, ex, risk), "rr": np.nan, "cost": sp[fi] / risk,
                     "bars": ex - fi})
        busy = ex
    return rows
