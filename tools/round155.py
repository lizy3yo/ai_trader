"""Round 155: 4h bias, 30m against it, supply / demand, 5m structure shift, tape, VWAP target. Plan: results/ROUND155_PLAN.md
    python tools/round155.py SYM  -> results/round155/SYM.pkl (every shift after a first touch, R for each stop and exit)"""
import pickle, sys
from pathlib import Path
SYM = sys.argv[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["x", SYM]
import numpy as np
import pandas as pd
import round151 as Z  # noqa: E402  (loader, zones)
U, Q = Z.U, Z.Q
OUT = Z.V.ROOT / "results/round155"
_v, _load = {}, Z.V.R6.load_min


def _keep(sym):
    z = _load(sym)
    _v["t"], _v["v"] = z["t"], z["v"]
    return z


Z.V.R6.load_min = _keep


def vwap(m, v, key):
    """VWAP known when each minute opens (minutes before it only); nan in the first minute."""
    tp = (m.h + m.l + m.c) / 3 * v
    s = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    g = np.repeat(np.arange(len(s)), np.diff(np.r_[s, len(key)]))
    a, b = np.cumsum(tp), np.cumsum(v)
    a0, b0 = (a[s] - tp[s])[g], (b[s] - v[s])[g]
    out = np.r_[np.nan, ((a - a0) / np.maximum(b - b0, 1e-9))[:-1]]
    out[s] = np.nan
    return out


def moving(m, j, px, d, stop, end, vw):
    """stop, or the moving VWAP, or the end -> (exit price, minute). Stop first when both are in one minute."""
    s = slice(j, end)
    sp = m.sp[s]
    hs = (m.l[s] <= stop) if d > 0 else (m.h[s] + sp >= stop)
    ht = (m.h[s] >= vw[s]) if d > 0 else (m.l[s] + sp <= vw[s])
    ht[0] = False
    i, k = (int(np.argmax(x)) if x.any() else 10 ** 9 for x in (hs, ht))
    if i == k == 10 ** 9:
        x = min(end, m.n - 1)
        return m.o[x] + (m.sp[x] if d < 0 else 0), x
    if k < i:
        x = j + k
        return (max(vw[x], m.o[x]) if d > 0 else min(vw[x], m.o[x] + m.sp[x])), x
    x = j + i
    return (stop if i == 0 else min(stop, m.o[x]) if d > 0 else max(stop, m.o[x] + m.sp[x])), x


def main():
    W = U.World(SYM)
    m, B4 = W.m, W.B4
    v = _v["v"][np.searchsorted(_v["t"], m.t)]
    b, b30 = U.bars(m, 5, 2), U.bars(m, 30, 10)
    S4, S30 = U.structure(B4["H"], B4["L"]), U.structure(b30["H"], b30["L"])
    E4 = np.where((B4["C"] > B4["E"][200]) & (B4["E"][20] > B4["E"][50]), 1, np.where((B4["C"] < B4["E"][200]) & (B4["E"][20] < B4["E"][50]), -1, 0))
    E30 = np.sign(b30["E"][20] - b30["E"][50])
    day = (m.t + np.timedelta64(7, "h")).astype("datetime64[D]")
    wk = (day.astype("int64") + 3) // 7
    vd, vw = vwap(m, v, day), vwap(m, v, wk)
    ny = pd.DatetimeIndex(m.t)
    V5 = np.add.reduceat(v, b["cut"])                                      # bars() can drop short bars; volume of a kept bar may include a dropped neighbour, tiny
    avg = pd.Series(V5).rolling(20).mean().shift(1).to_numpy()
    O, C, cut, end, at, nb = m.o[b["cut"]], b["C"], b["cut"], b["end"], b["atr"], b["nb"]
    rows, touches = [], 0
    for d in (1, -1):
        o, c = d * O, d * C
        h, l = (b["H"], b["L"]) if d > 0 else (-b["L"], -b["H"])
        sw = Z.swing(h, 2)
        q = np.searchsorted(sw + 2, np.arange(nb), "right") - 1            # last swing high confirmed at the close of bar i
        lev = np.where(q >= 0, h[sw[np.maximum(q, 0)]], np.nan)
        got = {}
        for tf, mn in (("30m", 30), ("1h", 60), ("4h", 240)):
            zz = Z.zones(m, d, tf, mn, W)
            brk = {(s, lo, hi) for s, e, lo, hi in zz["SDb" + tf]}
            for s, e, lo, hi in zz["SD" + tf]:
                x0, x1 = int(np.searchsorted(cut, s)), int(np.searchsorted(end, e, "right"))
                hit = l[x0:x1] <= hi
                if not hit.any():
                    continue
                k = x0 + int(np.argmax(hit))
                touches += 1
                z = min(k + 37, nb - 1)
                dead = np.flatnonzero(c[k:z] < lo)
                z = k + dead[0] if len(dead) else z
                up = np.flatnonzero((c[k + 1:z] > lev[k:z - 1]) & (c[k:z - 1] <= lev[k:z - 1])) if z > k + 1 else []   # it has to cross the level
                if not len(up):
                    continue
                i = k + 1 + int(up[0])
                g = got.setdefault((i, k), dict(lo=lo, zone=set()))        # the same touch can hit several zones
                g["lo"] = min(g["lo"], lo)
                g["zone"] |= {"SD" + tf} | ({"SDb" + tf} if (s, lo, hi) in brk else set())
        for (i, k), g in got.items():
            j = int(end[i])
            if j >= m.n - 2 or not at[i] > 0 or not avg[i] > 0:
                continue
            px = m.o[j] + (m.sp[j] if d > 0 else 0)
            w = np.arange(k, i + 1)
            low = l[w].min()
            rng = np.maximum(h[w] - l[w], 1e-12)
            A = ((V5[w] >= 1.5 * avg[w]) & (np.abs(c[w] - o[w]) <= .4 * rng) & (c[w] - l[w] >= .5 * rng)).any()
            x = w[np.argmin(l[w])]
            k4, k30 = np.searchsorted(B4["end"], j, "right") - 1, np.searchsorted(b30["end"], cut[k], "right") - 1
            if k4 < 200 or k30 < 60:
                continue
            t = ny[j]
            e = t.normalize() + pd.Timedelta(hours=16, minutes=55)
            e = e + pd.Timedelta(days=1) if t >= e - pd.Timedelta(minutes=55) else e
            eD, eW = max(int(np.searchsorted(m.t, np.datetime64(e))), j + 1), max(int(np.searchsorted(m.t, m.t[j] + np.timedelta64(5, "D"))), j + 1)
            r = dict(j=j, t=m.t[j], d=d, touch=int(cut[k]), px=px, S4=int(S4[k4]) * d, E4=int(E4[k4]) * d, S30=int(S30[k30]) * d, E30=int(E30[k30]) * d, A=bool(A), X=bool(V5[x] < .8 * avg[x]),
                     mins=t.hour * 60 + t.minute, vd=vd[j], **{f"{a}{f}": f"{a}{f}" in g["zone"] for a in ("SD", "SDb") for f in ("30m", "1h", "4h")})
            for n, base in (("a", low), ("b", min(low, g["lo"]))):
                dist = max(d * px - (base - .25 * at[i]), at[i])
                cost = .07 / dist if SYM == "GOLD" else 0
                stop = px - d * dist
                r["dist" + n] = dist
                for nm, tp, en in (("VF", d * (vd[j] - px) / dist, eD), ("WF", d * (vw[j] - px) / dist, eW), ("1.5", 1.5, eW), ("2", 2, eW), ("3", 3, eW)):
                    if nm in ("VF", "WF"):
                        r["rr" + nm + n] = tp
                    if tp > .05:
                        R_, x_ = Q.trade(m, j, px, d, dist, en, tp, ("", None, None))
                        r["r" + nm + n], r["x" + nm + n] = R_ - cost, x_
                if d * (vd[j] - px) / dist > .05:
                    p_, x_ = moving(m, j, px, d, stop, eD, vd)
                    r["rVM" + n], r["xVM" + n] = ((p_ - px) * d + m.swap(j, x_, d, px)) / dist - cost, x_
            rows.append(r)
    T = pd.DataFrame(rows).sort_values("j").reset_index(drop=True)
    pickle.dump(T, open(OUT / f"{SYM}.pkl", "wb"))
    print(SYM, "from", str(m.t[0])[:10], "touches", touches, "shifts", len(T), "VWAP ahead", int((T.rrVFa > .05).sum()))


main()
