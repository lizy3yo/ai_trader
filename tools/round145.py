"""Round 145: a 4h 20/50 crossover with the 15m entry. Plan: results/ROUND145_PLAN.md
    python tools/round145.py 15m | 10m 20m 30m  -> results/round145/<tf>.pkl"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TFS = sys.argv[1:]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import round143 as R  # noqa: E402
U, Q, F, last, bk = R.U, R.Q, R.F, R.last, R.bk
OUT = Path(__file__).resolve().parents[1] / "results/round145"
AGE, AGE2, FIRST = (5, 10, 20, 30, 60), (10, 20, 30, 60), (1, 2, 3)
VER = ["BASE"] + [f"age<={a}" for a in AGE] + [f"first {k}" for k in FIRST] + ["WALL4", "PULL4 3", "PULL4 6", "STACK", "ORDER"]
VER2 = ["no200"] + [f"no200 age<={a}" for a in AGE2] + [f"no200 first {k}" for k in FIRST] + ["no200 WALL4"]
SHOW = ["age>30", "age>60"]


def run(W, tf):
    m, B4, b = W.m, W.B4, W.low(tf)
    O, k4 = m.o[b["cut"]], b["k4"]
    t = m.t[np.minimum(b["end"], m.n - 1)]
    hr = pd.DatetimeIndex(t).hour.to_numpy()
    ok = b["ok"] & (np.arange(b["nb"]) < b["nb"] - 1) & (b["end"] < m.n - 1) & (hr >= 3) & (hr < 10)
    C4, E4, n4 = B4["C"], B4["E"], np.arange(B4["nb"])
    O4 = m.o[B4["cut"]]
    rows = []
    for d in (1, -1):
        s200, s2050 = d * (C4 - E4[200]) > 0, d * (E4[20] - E4[50]) > 0
        cross = last(s2050 & ~bk(s2050))
        bot, f4, w4 = np.minimum(d * O4, d * C4), d * E4[20], d * E4[50]
        away, past = last(s2050 & (bot > f4)), last(bot < w4)
        age = n4 - cross
        wall = past < cross                                               # the crossover candle itself is not counted, as on the 15m
        wall |= past == cross
        at20 = bot <= f4
        pull = {k: np.zeros(len(n4), bool) for k in (3, 6)}
        for k in pull:
            for q in range(k):
                pull[k] |= bk(at20, q) & (bk(away, q + 1) >= cross) if q else at20 & (bk(away) >= cross)
        stack = d * (E4[50] - E4[200]) > 0
        x15 = last(R.Z.T.S.X.crosses(d * (b["E"][20] - b["E"][50]) > 0) & b["ok"])
        S = R.signals(b, O, d, ok & s2050[k4] & (cross[k4] >= 0))["OLD"]
        end4 = {k: np.r_[F.next_true(~v), B4["nb"]] for k, v in (("200", s200), ("2050", s2050))}
        for i in np.flatnonzero(S):
            j, k = int(b["end"][i]), int(k4[i])
            px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
            dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
            z = {}
            for e, nx in end4.items():
                if e == "200" and not s200[k]:
                    continue
                end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1, max(int(np.r_[B4["end"], m.n - 1][nx[min(k + 1, B4["nb"])]]), j + 1))
                r, x = Q.trade(m, j, px, d, dist, end, 5, ("", None, None))
                z[f"r{e}"], z[f"x{e}"] = 750 * (r - .07 / dist), int(x)
            rows.append(dict(i=int(i), d=d, j=j, t=t[i], base=bool(s200[k]), cross=int(cross[k]), age=int(age[k]), wall=bool(wall[k]), p3=bool(pull[3][k]), p6=bool(pull[6][k]), stack=bool(stack[k]),
                             order=bool(b["cut"][x15[i]] >= B4["end"][cross[k]] - 1), dist=dist, **z))
    T = pd.DataFrame(rows).sort_values("j").reset_index(drop=True)
    for side, col in ((T.base, "nb"), (T.base | True, "na")):                # number of the setup after its 4h crossover
        g = T[side]
        T[col] = g.groupby(["d", "cross"]).cumcount() + 1
    return T, m.t


def pick(T, v):
    w = v.replace("no200", "").strip()
    q, c, e = (T, "na", "2050") if v.startswith("no200") else (T[T.base], "nb", "200")
    k = (np.ones(len(q), bool) if w in ("", "BASE") else q.age <= int(w[5:]) if w.startswith("age<=") else q.age > int(w[4:]) if w.startswith("age>") else q[c] <= int(w[6:]) if w.startswith("first")
         else q[{"WALL4": "wall", "PULL4 3": "p3", "PULL4 6": "p6", "STACK": "stack", "ORDER": "order"}[w]])
    q = q[np.asarray(k)]
    return pd.DataFrame(dict(d=q.d, j=q.j, t=q.t, x=q[f"x{e}"].astype(int), usd=q[f"r{e}"], age=q.age))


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
    dd = (np.maximum.accumulate(o) - o).max() if len(u) else 1
    y = u.groupby(pd.DatetimeIndex(u.t).year).usd.sum().reindex(range(2015, 2027), fill_value=0)
    return dict(n=len(u), win=100 * (u.usd > 0).mean(), total=u.usd.sum(), drop=dd, per=100 * u.usd.sum() / 141 / dd, P=[u.usd[p == k].sum() / R.MON[k] for k in range(4)], up=int((y > 0).sum()), avg=u.usd.mean())


if __name__ == "__main__":
    W = U.World("GOLD")
    for tf in TFS:
        T, mt = run(W, tf)
        S = {v: stat(book(pick(T, v))) for v in VER + VER2 + SHOW}
        if tf == "15m":
            assert round(S["BASE"]["total"]) == 103537 and S["BASE"]["n"] == 182, S["BASE"]
        pickle.dump((T, S, mt[T.xpick] if "xpick" in T else None), open(OUT / f"{tf}.pkl", "wb"))
        L = [f"=== {tf}"] + [f"{v:16s} {s['n']:4d} trades, wins {s['win']:3.0f}%, avg {s['avg']:6,.0f}, ${s['total']:9,.0f}, a month {s['total'] / 141:5,.0f} ({' / '.join(f'{x:6,.0f}' for x in s['P'])}), drop {s['drop']:7,.0f}, per $100 {s['per']:5.1f}, years up {s['up']}" for v, s in S.items()]
        (OUT / f"{tf}.txt").write_text("\n".join(L), encoding="utf-8")
        print("\n".join(L), flush=True)
        if tf == "15m":
            g = T[T.base]
            print("age of the 4h crossover at BASE signals: quartiles", g.age.quantile([0, .25, .5, .75, 1]).tolist())
            for lo, hi in ((0, 5), (6, 10), (11, 20), (21, 30), (31, 60), (61, 999)):
                h = g[(g.age >= lo) & (g.age <= hi)]
                print(f"  {lo}-{hi}: {len(h)} signals, wins {100 * (h.r200 > 0).mean():.0f}%, avg ${h.r200.mean():,.0f}")
