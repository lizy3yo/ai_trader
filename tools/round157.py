"""Round 157: my own day trade. Plan: results/ROUND157_PLAN.md
    python tools/round157.py SYM [shift] [spread x]  -> results/round157/SYM[_sN][_xN].pkl (one row per signal)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/round157"
IDX = ("US100Cash", "US500Cash", "US30Cash")
TFS, PUSH, STOPS, TG, END, LAST = (2, 5, 15), (.25, .35, .5), ("S1", "S2", "S3"), (1, 2, 3, 5, 99), 955, 870


class M:
    def __init__(s, sym, mult=1.0):
        z = np.load(ROOT / f"data/backtests/r149/{sym}.npz")
        k = z["t"] >= 23667840 + 0                                                            # from 2015 on; days need 14 earlier sessions anyway
        s.t, s.o, s.h, s.l, s.c = (z[a][k] for a in "tohlc")
        s.sp = z["sp"][k] * mult + (.07 if sym == "GOLD" else 0)
        s.day, s.mi = s.t // 1440, s.t % 1440
        s.ht, s.tr, s.sym = z["ht"], z["tr"], sym

    def trend(s, t):
        return s.tr[np.searchsorted(s.ht, t, "right") - 1]


def ewm(x, a):
    return pd.Series(x).ewm(alpha=a, adjust=False).mean().to_numpy()


def candles(m, tf, shift):
    """clock candles, the first one starting `shift` minutes after the hour"""
    k = (m.t - shift) // tf
    cut = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    e = np.r_[cut[1:], len(k)] - 1
    H, L, C, O = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[e], m.o[cut]
    pc = np.r_[C[0], C[:-1]]
    return dict(end=(k[cut] + 1) * tf + shift, O=O, H=H, L=L, C=C, E=ewm(C, 2 / 21), A=ewm(np.fmax(H, pc) - np.fmin(L, pc), 1 / 14))


def walk(m, j, d, dists, e):
    """R for each stop distance and target, entry at the open of minute j, everything out at the open of minute e. Stop first inside one minute."""
    px = m.o[j] + (m.sp[j] if d > 0 else 0)
    if d > 0:
        bad, good = px - m.l[j:e], m.h[j:e] - px
        op, last = m.o[j:e] - px, m.o[e] - px
    else:
        bad, good = m.h[j:e] + m.sp[j:e] - px, px - m.l[j:e] - m.sp[j:e]
        op, last = px - m.o[j:e] - m.sp[j:e], px - m.o[e] - m.sp[e]
    cb, cg, n, out = np.maximum.accumulate(bad), np.maximum.accumulate(good), e - j, []
    for D in dists:
        a = int(np.searchsorted(cb, D))
        lose = min(-D, op[a]) if 0 < a < n else -D
        for T in TG:
            b = int(np.searchsorted(cg, T * D)) if T < 99 else n
            if b == 0:                                                                       # no target in the entry minute
                b = 1 if n > 1 else n
                while b < n and good[b] < T * D:
                    b += 1
            out.append((max(T * D, op[b]) if b < a and b < n else lose if a < n else last) / D)
    return out


def sessions(m, start):
    """[(day, first minute row, exit row, day open, ADR)]"""
    ins = np.flatnonzero((m.mi >= start) & (m.mi < END))
    dd = m.day[ins]
    cut = np.flatnonzero(np.r_[True, dd[1:] != dd[:-1]])
    e = ins[np.r_[cut[1:], len(ins)] - 1] + 1
    a = ins[cut]
    n = np.diff(np.r_[cut, len(ins)])
    ok = (n > .8 * (END - start)) & (m.mi[a] < start + 3)
    a, e = a[ok], e[ok]
    rg = np.array([m.h[x:y].max() - m.l[x:y].min() for x, y in zip(a, e)])
    adr = pd.Series(rg).rolling(14).mean().shift(1).to_numpy()
    return [(int(m.day[x]), int(x), int(min(y, len(m.t) - 1)), m.o[x], q) for x, y, q in zip(a, e, adr) if q > 0]


def signals(B, i, z, O, adr, last, p):
    """(entry kind, side, bar index, S1 reference low in side units) for one day; bars i..z"""
    d, got, low, trig, hi, res = 0, set(), None, None, None, []
    for k in range(i, z):
        c, o = B["C"][k], B["O"][k]
        if d == 0:
            if abs(c - O) >= p * adr:
                d = 1 if c > O else -1
                hi = max(d * B["H"][i:k + 1].max(), d * B["L"][i:k + 1].min())
                res.append(("E0", d, k, d * (B["L"][k] if d > 0 else B["H"][k])))
            if B["end"][k] % 1440 > last:
                break
            continue
        up, dn = (B["H"][k], B["L"][k]) if d > 0 else (-B["L"][k], -B["H"][k])
        if d * (c - O) < 0 or B["end"][k] % 1440 > last:
            break
        if low is not None:
            low = min(low, dn)
            if "E1" not in got and d * c > trig:
                got.add("E1"); res.append(("E1", d, k, low))
            if "E2" not in got and d * c > hi:
                got.add("E2"); res.append(("E2", d, k, low))
            if len(got) == 2:
                break
        if d * (c - o) < 0 and d * (c - B["E"][k]) <= 0:
            low, trig = (dn if low is None else low), up
        hi = max(hi, up)
    return res


def run(sym, shift=0, mult=1.0, tfs=TFS, push=PUSH, last=LAST, starts=None):
    m = M(sym, mult)
    rows = []
    for start in starts or ((570,) if sym in IDX else (180, 480, 570)):
        S = sessions(m, start)
        for tf in tfs:
            B = candles(m, tf, shift % tf)
            for day, a, e, O, adr in S:
                i, z = np.searchsorted(B["end"], m.t[a] + tf), np.searchsorted(B["end"], day * 1440 + END)
                for p in push:
                    for kind, d, k, ref in signals(B, i, z, O, adr, last, p):
                        j = int(np.searchsorted(m.t, B["end"][k]))
                        if j >= e - 1 or m.t[j] - B["end"][k] > 5:
                            continue
                        px, at = m.o[j] + (m.sp[j] if d > 0 else 0), B["A"][k]
                        D = [max(d * px - (ref - .5 * at), .5 * at), 2 * at, max(d * (px - O), .5 * at)]
                        rows.append((start, tf, p, kind, day, d, j, m.trend(B["end"][k]) == d, m.sp[j], *D, *walk(m, j, d, D, e)))
        if tfs == TFS:                                                                       # B: the late push
            for day, a, e, O, adr in S:
                for tm in (810, 840, 870, 900):
                    j = int(np.searchsorted(m.t, day * 1440 + tm))
                    mv = m.c[j - 1] - O
                    if j >= e - 1 or m.t[j] != day * 1440 + tm:
                        continue
                    for q in (.25, .5, .75):
                        if abs(mv) >= q * adr:
                            d, D = (1 if mv > 0 else -1), [.25 * adr, .5 * adr, .5 * adr]
                            rows.append((start, tm, q, "LATE", day, d, j, m.trend(m.t[j]) == d, m.sp[j], *D, *walk(m, j, d, D, e)))
    T = pd.DataFrame(rows, columns=["start", "tf", "p", "kind", "day", "d", "j", "with4h", "sp", *(f"D{s}" for s in STOPS), *(f"{s} {t}" for s in STOPS for t in TG)])
    T["y"] = pd.to_datetime(T.day, unit="D").dt.year
    return T


if __name__ == "__main__":
    sy, sh, mu = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0, float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    R = run(sy, sh, mu)
    R.to_pickle(OUT / f"{sy}{f'_s{sh}' if sh else ''}{f'_x{mu:g}' if mu != 1 else ''}.pkl")
    print(sy, len(R), R.day.nunique(), R.y.min(), R.y.max())
