"""Skip rules on the user's 20/50 gold rule (182 trades). python results/round150/own.py"""
import json, pickle, sys; from pathlib import Path
sys.argv = ["x"]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import numpy as np, pandas as pd, round144 as V, round149 as Z, round150 as N
D = pickle.load(open(H.parents[0] / "round144/15m.pkl", "rb"))[0]; m = V.U.World("GOLD").m; z = D[str(("NONE", 0, 5))]
T = pd.DataFrame(dict(j=list(D.j), x=[a[1] for a in z], usd=[750 * (a[0] - .07 / b) for a, b in zip(z, D.dist)], d=list(D.d))); T["t"] = pd.DatetimeIndex(m.t[T.j]); W = Z.load("GOLD"); Q = N.daily(W); NEWS, FED = N.news()
r = Q.hi - Q.lo; Q["yq"] = (r < r.rolling(20).median()).shift(1, fill_value=False); k = T.t.to_numpy().astype("datetime64[D]").astype(int); q = Q.reindex(k); dow = (k + 3) % 7
for c in ("ma", "afterbig", "yq"): T[c] = q[c].to_numpy()
T["news"] = [a in NEWS for a in k]; T["eve"] = [(a + (3 if b == 4 else 1)) in NEWS for a, b in zip(k, dow)]; T["fed"] = [any(a - b + u in FED for u in range(5)) for a, b in zip(k, dow)]; T["ok"] = True; T["dow"] = dow; h = T.t.dt.hour
S = {"plain 20/50": T.ok, "skip news days": ~T.news, "only news days": T.news, "skip news days and the day before": ~(T.news | T.eve), "skip Fed weeks": ~T.fed, "with the 20-day average": T.ma == T.d, "not after a big day": T.afterbig != True, "after a quiet day": T.yq == True, "after a busy day": T.yq != True, "no Monday": dow != 0, "no Friday": dow != 4, "Tuesday to Thursday": (dow > 0) & (dow < 4), "entry before 8:00 New York": h < 8, "entry from 8:00 New York": h >= 8}
def take(q, rule=None):
    busy, keep, row, mo, ml, skip = -1, [], 0, None, 0, 0
    for a in q.itertuples():
        if a.j <= busy: continue
        if (a.t.year, a.t.month) != mo: mo, ml, mw = (a.t.year, a.t.month), 0, 0; row = 0 if rule == "3 losses in a row: wait for next month" else row
        if rule == "done for the month after 1 loss" and ml >= 1 or rule == "done for the month after 2 losses" and ml >= 2 or rule == "done for the month after a win" and mw or rule == "3 losses in a row: wait for next month" and row >= 3: continue
        if rule in ("after 2 losses skip the next one", "after 3 losses skip the next one") and row >= int(rule[6]): row = 0; continue
        keep.append(a.Index); busy = a.x; row = row + 1 if a.usd < 0 else 0; ml += a.usd < 0; mw += a.usd > 0
    return q.loc[keep]
R = ["done for the month after 1 loss", "done for the month after 2 losses", "done for the month after a win", "3 losses in a row: wait for next month", "after 2 losses skip the next one", "after 3 losses skip the next one"]
P = take(T); base = P.usd.to_numpy(); rng = np.random.default_rng(5); dd = lambda v: (lambda o: (np.maximum.accumulate(o) - o).max())(np.r_[0, np.cumsum(v)])
def show(n, g):
    u = g.usd.to_numpy(); p = np.bincount(np.searchsorted([2017, 2023, 2025], g.t.dt.year, "right"), u, 4); y = g.groupby(g.t.dt.year).usd.sum(); rd = [(lambda v: (v.sum(), v.sum() / dd(v)))(base[np.sort(rng.choice(len(base), min(len(u), len(base)), False))]) for _ in range(1000)]; a, b = u.sum(), u.sum() / dd(u)
    print(f"{n:42s} {len(u):3d} trades {100 * (u > 0).mean():3.0f}% {u.sum():9,.0f} avg {u.mean():5.0f} drop {dd(u):7,.0f} per $100 {100 * u.sum() / 141 / dd(u):5.1f} | {p.round().astype(int).tolist()} losing years {(y < 0).sum()} | beats random skipping: total {np.mean([a > c for c, _ in rd]):.0%}, per drop {np.mean([b > c for _, c in rd]):.0%}")
for n, v in S.items(): show(n, take(T[np.asarray(v, bool)]))
for n in R: show(n, take(T, n))
