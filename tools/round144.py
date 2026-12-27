"""Round 144: trailing stops on the gold 20/50 rule. Plan: results/ROUND144_PLAN.md
    python tools/round144.py 15m   |   python tools/round144.py 10m 20m 30m   -> results/round144/<tf>.pkl, <tf>.txt"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TFS = sys.argv[1:]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import round143 as R  # noqa: E402
U, F = R.U, R.F
OUT = Path(__file__).resolve().parents[1] / "results/round144"
TRAILS = ("R1", "R2", "R3", "A3", "A5", "L1", "L3", "L10", "E20", "E50")
VER = [(k, 0, tp) for k in ("NONE",) for tp in (5, None)] + [("BE", a, tp) for a in (1, 2, 3) for tp in (5, None)] + [(k, a, tp) for k in TRAILS for a in (0, 1, 2) for tp in (5, None)]
name = lambda v: f"{v[0]}{f' from +{v[1]}R' if v[1] else ''}, {'5R target' if v[2] else 'no target'}"  # noqa: E731


def exits(m, b, lows, i, j, d, px, dist, at, end):
    """{version: (R, last minute)}. Prices are turned so that every trade is a buy: d x the price at which it can be closed (bid for buys, ask for sells)."""
    end = max(end, j + 1)
    s = slice(j, end)
    sp = 0.0 if d > 0 else m.sp[s]
    op = d * (m.o[s] + sp)
    hi, lo = (m.h[s], m.l[s]) if d > 0 else (-(m.l[s] + sp), -(m.h[s] + sp))
    e, n = d * px, end - j
    best = np.r_[e, np.maximum(np.maximum.accumulate(hi), e)[:-1]]                      # best price up to the minute before
    g = np.searchsorted(b["end"], np.arange(j, end), "right") - 1                       # last closed candle
    new = np.r_[False, np.diff(g) > 0]
    lv = {f"R{k}": best - k * dist for k in (1, 2, 3)}
    lv |= {f"A{k}": best - k * at for k in (3, 5)}
    for k in (1, 3, 10):
        q = lows[d, k][i:g[-1] + 1]
        lv[f"L{k}"] = np.maximum.accumulate(q)[g - i]
    out_ = {k: new & (d * b["C"][g] < d * b["E"][k][g]) for k in (20, 50)}
    first = {a: (int(np.argmax(best >= e + a * dist)) if best[-1] >= e + a * dist else n) for a in (1, 2, 3)} | {0: 0}
    stop0, last = e - dist, (m.o[end] + (m.sp[end] if d < 0 else 0.0))
    res = {}
    for v in VER:
        k, a, tp = v
        st = np.full(n, stop0)
        f = first[a]
        if k == "BE":
            st[f:] = e
        elif k != "NONE" and k[0] != "E":
            st[f:] = np.maximum(stop0, lv[k][f:])
        hit = lo <= st
        x = int(np.argmax(hit)) if hit.any() else n
        how, q = ("stop", st[x] if x == 0 else min(st[x], op[x])) if x < n else ("end", d * last)
        if k[0] == "E":
            z = np.flatnonzero(out_[int(k[1:])][f:])
            if len(z) and f + z[0] <= x and f + z[0] < n:
                x, how = f + int(z[0]), "line"
                q = op[x]
        if tp:
            t = e + tp * dist
            th = hi[:x + 1 if how in ("stop", "line") else n] >= t
            if len(th):
                th[0] = False
            if th.any() and int(np.argmax(th)) < x:
                x = int(np.argmax(th))
                q = max(t, op[x])
        x = j + x
        res[v] = (((q - e) + m.swap(j, x, d, px)) / dist, x)
    return res


def run(W, tf):
    m, B4, b = W.m, W.B4, W.low(tf)
    O, k4, T = m.o[b["cut"]], b["k4"], R.run(W, tf)
    T = T[T.OLD].reset_index(drop=True)
    side = np.sign(B4["C"] - B4["E"][200])
    nx = {d: np.r_[F.next_true(side != d), B4["nb"]] for d in (1, -1)}
    spb = m.sp[np.minimum(b["end"], m.n - 1)]
    lows = {(d, k): (pd.Series(b["L"]) if d > 0 else pd.Series(-(b["H"] + spb))).rolling(k).min().to_numpy() for d in (1, -1) for k in (1, 3, 10)}
    rows = []
    for t in T.itertuples():
        i, d, j = t.i, t.d, t.j
        px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
        dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
        end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1, max(int(np.r_[B4["end"], m.n - 1][nx[d][min(k4[i] + 1, B4["nb"])]]), j + 1))
        z = exits(m, b, lows, i, j, d, px, dist, at, end)
        assert abs(33 * z["NONE", 0, 5][0] - t.r) < 1e-6 and z["NONE", 0, 5][1] == t.x, (tf, t.t, z["NONE", 0, 5], t.r / 33, t.x)
        rows.append(dict(t=t.t, d=d, j=j, dist=dist, **{str(v): z[v] for v in VER}))
    return pd.DataFrame(rows), m.t


def book(D, v, mt):
    z = D[str(v)]
    r, x = np.array([a for a, _ in z]), np.array([c for _, c in z])
    keep, busy = [], -1
    for n, (j, e) in enumerate(zip(D.j, x)):
        if j > busy:
            keep.append(n)
            busy = e
    return pd.DataFrame(dict(t=D.t.to_numpy()[keep], tx=pd.DatetimeIndex(mt[x[keep]]) + pd.Timedelta(hours=7), r=r[keep], usd=750 * (r[keep] - .07 / D.dist.to_numpy()[keep])))


def stat(u):
    p = np.searchsorted(np.array(R.PER[1:-1], "datetime64[ns]"), u.t.to_numpy(), "right")
    o = np.r_[0, u.usd.cumsum()]
    dd = (np.maximum.accumulate(o) - o).max()
    y = u.groupby(pd.DatetimeIndex(u.t).year).usd.sum()
    return dict(n=len(u), win=100 * (u.usd > 0).mean(), total=u.usd.sum(), month=u.usd.sum() / 141, drop=dd, per=100 * u.usd.sum() / 141 / dd, P=[u.usd[p == k].sum() / R.MON[k] for k in range(4)], up=int((y > 0).sum()))


if __name__ == "__main__":
    W = U.World("GOLD")
    for tf in TFS:
        D, mt = run(W, tf)
        S = {v: stat(book(D, v, mt)) for v in VER}
        pickle.dump((D, {v: book(D, v, mt) for v in VER}, S), open(OUT / f"{tf}.pkl", "wb"))
        L = [f"=== {tf}, $750 a trade"] + [f"{name(v):28s} {s['n']:4d} trades, wins {s['win']:3.0f}%, ${s['total']:9,.0f}, a month {s['month']:6,.0f} ({' / '.join(f'{x:6,.0f}' for x in s['P'])}), drop {s['drop']:7,.0f}, per $100 of drop {s['per']:5.1f}, years up {s['up']}/12" for v, s in S.items()]
        (OUT / f"{tf}.txt").write_text("\n".join(L), encoding="utf-8")
        print("\n".join(L if tf == "15m" else L[:2] + [f"{tf} done"]), flush=True)
