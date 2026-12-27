"""Round 146: the 8/13/21 with exactly the 20/50 rule. Plan: results/ROUND146_PLAN.md
    python tools/round146.py 15m [30m ...]  -> results/round146/<tf>.pkl"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TFS = sys.argv[1:]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import round143 as R  # noqa: E402
U, Q, F, last, bk = R.U, R.Q, R.F, R.last, R.bk
OUT = Path(__file__).resolve().parents[1] / "results/round146"
SETS = {"20/50": (20, 50, (20, 50)), "13/21": (13, 21, (13, 21)), "8/13": (8, 13, (8, 13)), "8/21": (8, 21, (8, 21)), "8/13/21 door 8": (8, 21, (8, 13, 21)), "8/13/21 door 13": (13, 21, (8, 13, 21))}
TP = (5, 3, 2)


def order(E, ln, d):
    v = [d * E[k] for k in ln]
    return np.logical_and.reduce([a > b for a, b in zip(v, v[1:])])


def signals(b, O, d, live, door, wall, ln):
    f, w, o, c, h = d * b["E"][door], d * b["E"][wall], d * O, d * b["C"], (b["H"] if d > 0 else -b["L"])
    n, bot = np.arange(b["nb"]), np.minimum(o, c)
    up = order(b["E"], ln, d)
    x, off = last(R.Z.T.S.X.crosses(up) & b["ok"]), last(~up)
    away, part = last(up & (bot > f)), last(bot < w)
    return live & (x >= 0) & (off <= x) & (n - 1 > x) & (bk(away, 2) >= x) & bk(c < o) & (c > o) & (c > bk(h)) & (part <= x) & bk(bot <= f)


def trades(W, b, idx, d, nx, seed=False):
    m, B4, rows = W.m, W.B4, []
    for i in idx:
        j = int(b["end"][i])
        px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
        dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
        end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1, max(int(np.r_[B4["end"], m.n - 1][nx[min(b["k4"][i] + 1, B4["nb"])]]), j + 1))
        z = {}
        for tp in TP:
            r, x = Q.trade(m, j, px, d, dist, end, tp, ("", None, None))
            z[f"r{tp}"], z[f"x{tp}"] = 750 * (r - .07 / dist), int(x)
        rows.append(dict(i=int(i), d=d, j=j, t=m.t[j], dist=dist, **z))
    return rows


def run(W, tf):
    m, B4, b = W.m, W.B4, W.low(tf)
    O, k4 = m.o[b["cut"]], b["k4"]
    hr = pd.DatetimeIndex(m.t[np.minimum(b["end"], m.n - 1)]).hour.to_numpy()
    ok = b["ok"] & (np.arange(b["nb"]) < b["nb"] - 1) & (b["end"] < m.n - 1) & (hr >= 3) & (hr < 10)
    side = np.sign(B4["C"] - B4["E"][200])
    res = {}
    for name, (door, wall, ln) in SETS.items():
        rows = []
        for d in (1, -1):
            nx = np.r_[F.next_true(side != d), B4["nb"]]
            h2050, own = order(B4["E"], (20, 50), d)[k4], order(B4["E"], ln, d)[k4]
            S = signals(b, O, d, ok & (side == d)[k4] & (h2050 | own), door, wall, ln)
            z = trades(W, b, np.flatnonzero(S), d, nx)
            for q in z:
                q["4h 20/50"], q["4h own"] = bool(h2050[q["i"]]), bool(own[q["i"]])
            rows += z
        res[name] = pd.DataFrame(rows).sort_values("j").reset_index(drop=True)
    return res


def pick(T, h4, tp):
    q = T[T[h4]]
    return pd.DataFrame(dict(d=q.d, i=q.i, j=q.j, t=q.t, dist=q.dist, x=q[f"x{tp}"], usd=q[f"r{tp}"]))


def book(q):
    keep, busy = [], -1
    for n, (j, x) in enumerate(zip(q.j, q.x)):
        if j > busy:
            keep.append(n)
            busy = x
    return q.iloc[keep]


def stat(u):
    p = np.searchsorted(np.array(R.PER[1:-1], "datetime64[ns]"), u.t.to_numpy(), "right")
    o = np.r_[0, u.usd.cumsum()]
    dd = max((np.maximum.accumulate(o) - o).max(), 1)
    y = u.groupby(pd.DatetimeIndex(u.t).year).usd.sum().reindex(range(2015, 2027), fill_value=0)
    return dict(n=len(u), win=100 * (u.usd > 0).mean(), avg=u.usd.mean(), total=u.usd.sum(), drop=dd, per=100 * u.usd.sum() / 141 / dd, P=[u.usd[p == k].sum() / R.MON[k] for k in range(4)], up=int((y > 0).sum()))


if __name__ == "__main__":
    W = U.World("GOLD")
    for tf in TFS:
        T = run(W, tf)
        S = {(n, h, tp): stat(book(pick(T[n], h, tp))) for n in SETS for h in ("4h 20/50", "4h own") for tp in TP if not (n == "20/50" and h == "4h own")}
        if tf == "15m":
            s = S["20/50", "4h 20/50", 5]
            assert s["n"] == 182 and round(s["total"]) == 103537, s
        pickle.dump((T, S), open(OUT / f"{tf}.pkl", "wb"))
        L = [f"=== {tf}"] + [f"{n:16s} {h:9s} {tp}R {s['n']:5d} trades, wins {s['win']:3.0f}%, avg {s['avg']:5,.0f}, ${s['total']:9,.0f}, a month {s['total'] / 141:6,.0f} ({' / '.join(f'{x:6,.0f}' for x in s['P'])}), drop {s['drop']:7,.0f}, per $100 {s['per']:5.1f}, up {s['up']}{'  ALL FOUR' if min(s['P']) > 0 else ''}" for (n, h, tp), s in S.items()]
        (OUT / f"{tf}.txt").write_text("\n".join(L), encoding="utf-8")
        print("\n".join(L), flush=True)
