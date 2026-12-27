"""Round 147: one candle a day on gold. Plan: results/ROUND147_PLAN.md
    python tools/round147.py 1080 | 180 | 480 570 | 0 -1   (opening minute; 0 = the 4h candle from midnight, -1 = yesterday)  -> results/round147/<open>.pkl"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OPENS = [int(a) for a in sys.argv[1:]]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import round143 as R  # noqa: E402
U = R.U
OUT = Path(__file__).resolve().parents[1] / "results/round147"
TP = (1, 2, 3, 5)
HOW = (("BREAK", "far"), ("BREAK", "mid"), ("RETEST", "far"), ("RETEST", "mid"), ("FADE", "far"))
SIZES = {0: (240,), -1: (1440,)}


def first(v):
    return int(np.argmax(v)) if v.any() else -1


def exits(m, j, end, d, px, stop):
    """R and exit minute for every target, one position from the open of minute j, out at the open of minute end"""
    s = slice(j, end)
    sp = m.sp[s]
    adv = m.l[s] <= stop if d > 0 else m.h[s] + sp >= stop
    k, dist, out = first(adv), abs(px - stop), []
    fav = (m.h[s] - px) if d > 0 else (px - m.l[s] - sp)
    fav[0] = -np.inf
    if k > 0:
        fav[k:] = -np.inf                                                 # the stop wins ties
    for tp in TP:
        q = first(fav >= tp * dist) if k != 0 else -1
        if q >= 0:
            p = px + d * tp * dist
            x, p = q, (max(p, m.o[j + q]) if d > 0 else min(p, m.o[j + q] + sp[q]))
        elif k >= 0:
            x, p = k, (stop if k == 0 else min(stop, m.o[j + k]) if d > 0 else max(stop, m.o[j + k] + sp[k]))
        else:
            x, p = end - j, m.o[end] + (m.sp[end] if d < 0 else 0)
        out.append((((p - px) * d - .07) / dist, j + x))
    return out


def signal(how, d0, O, H, L, C, hi, lo):
    """(candle number, side, furthest price since the break) of the first signal of the day. d0 = 0: both sides, else only that side"""
    up, dn, mid = C > hi, C < lo, (hi + lo) / 2
    want = {0: up | dn, 1: up if how != "FADE" else dn, -1: dn if how != "FADE" else up}[d0]
    k = first(want)
    if k < 0:
        return None
    side = 1 if C[k] > hi else -1
    if how == "BREAK":
        return k, side, None
    lev = hi if side > 0 else lo
    if how == "FADE":
        q = first((C[k + 1:] < hi) & (C[k + 1:] > lo))
        if q < 0:
            return None
        e = k + 1 + q
        return e, -side, (H[k:e + 1].max() if side > 0 else L[k:e + 1].min())
    a = slice(k + 1, None)
    good = ((L[a] <= lev) & (C[a] > lev) & (C[a] > O[a])) if side > 0 else ((H[a] >= lev) & (C[a] < lev) & (C[a] < O[a]))
    dead = C[a] < mid if side > 0 else C[a] > mid
    g, x = first(good), first(dead)
    return None if g < 0 or (0 <= x < g) else (k + 1 + g, side, None)


if __name__ == "__main__":
    W = U.World("GOLD")
    m, B4, b = W.m, W.B4, W.low("5m")
    O5, bend, k4 = m.o[b["cut"]], b["end"], b["k4"]
    tr = np.where((B4["C"] > B4["E"][200]) & (B4["E"][20] > B4["E"][50]), 1, np.where((B4["C"] < B4["E"][200]) & (B4["E"][20] < B4["E"][50]), -1, 0))
    clock = ((m.mins + 7 * 60) % 1440).astype(int)                        # minutes since 17:00 New York
    days = [(int(a), int(z)) for a, z in zip(m.cut, m.ends)]
    res = {}
    for op in OPENS:
        for size in SIZES.get(op, (5, 15, 30, 60)):
            rows = {(h, s, f): [] for h, s in HOW for f in (0, 1)}
            a0 = 0 if op < 0 else (op + 420) % 1440
            for q, (a, z) in enumerate(days):
                if q < 60 or z - a < 600:
                    continue
                c = clock[a:z]
                if op < 0:
                    hi, lo, beg = m.DH[q - 1], m.DL[q - 1], a
                else:
                    i0, i1 = a + np.searchsorted(c, a0), a + np.searchsorted(c, a0 + size)
                    if i1 - i0 < size * .6:
                        continue
                    hi, lo, beg = m.h[i0:i1].max(), m.l[i0:i1].min(), i1
                last5, out = a + int(np.searchsorted(c, 22 * 60 + 55)), min(a + int(np.searchsorted(c, 23 * 60 + 55)), z - 1)
                k0, k1 = np.searchsorted(b["cut"], beg), np.searchsorted(bend, last5, "right")
                if k1 - k0 < 3:
                    continue
                v = slice(k0, k1)
                day = O5[v], b["H"][v], b["L"][v], b["C"][v]
                t0 = tr[k4[v]] if k4[k0] >= 260 else np.zeros(k1 - k0, int)
                for how in ("BREAK", "RETEST", "FADE"):
                    for f in (0, 1):
                        if f == 0:
                            s = signal(how, 0, *day, hi, lo)
                        else:                                             # the trend when the signal candle closes decides
                            d0 = t0[0]
                            s = signal(how, d0, *day, hi, lo) if d0 else None
                            if s and t0[s[0]] != s[1]:
                                s = None
                        if s is None:
                            continue
                        e, d, far = s
                        j = int(bend[k0 + e])
                        if j >= out - 5:
                            continue
                        px = m.o[j] + (m.sp[j] if d > 0 else 0)
                        for h, st in HOW:
                            if h != how:
                                continue
                            stop = far if how == "FADE" else (hi + lo) / 2 if st == "mid" else (lo if d > 0 else hi)
                            if d < 0:
                                stop = stop + m.sp[j]
                            if (px - stop) * d < 5 * m.sp[j]:
                                continue
                            rows[h, st, f].append((q, j, d, abs(px - stop), *[y for p in exits(m, j, out, d, px, stop) for y in p]))
            for k, v in rows.items():
                res[(op, size, *k)] = np.array(v, float)
            print(op, size, {k: len(v) for k, v in rows.items()}, flush=True)
    pickle.dump((res, m.D), open(OUT / f"{'_'.join(map(str, OPENS))}.pkl", "wb"))
