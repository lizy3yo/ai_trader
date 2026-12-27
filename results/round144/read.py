"""Round 144: second, slow calculation of some trades; what the trails did to the winners; month tables. python results/round144/read.py"""
import json, pickle, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools")); sys.argv = ["x"]
import round144 as V
import numpy as np, pandas as pd
D, B, S = pickle.load(open(H / "15m.pkl", "rb")); page = json.loads((H.parent / "round142/page.json").read_text())
R3, R1, NOW = ("R3", 0, 5), ("R1", 1, None), ("NONE", 0, 5)
W = V.U.World("GOLD"); m = W.m; rng = np.random.default_rng(1); bad = 0
def slow(t, k, a, tp):
    """minute by minute, for the trails k x R behind the best price that start after +aR"""
    j, d, dist = int(t.j), int(t.d), t.dist; px = m.o[j] + (m.sp[j] if d > 0 else 0); best = px; last = max(z[1] for z in (t[str(("NONE", 0, None))],)); end = last
    for x in range(j, end + 1):
        s = m.sp[x] if d < 0 else 0; stop = px - d * dist
        if d * (best - px) >= a * dist: stop = d * max(d * stop, d * best - k * dist)
        worst, good, op = (m.l[x], m.h[x], m.o[x]) if d > 0 else (m.h[x] + s, m.l[x] + s, m.o[x] + s)
        if d * worst <= d * stop: q = stop if x == j else (min(stop, op) if d > 0 else max(stop, op)); break
        if tp and x > j and d * good >= d * (px + d * tp * dist): q = d * max(d * (px + d * tp * dist), d * op); break
        best = d * max(d * best, d * good)
    else: return None
    return ((q - px) * d + m.swap(j, x, d, px)) / dist, x
n = 0
for r in rng.choice(len(D), 60, replace=False):
    t = D.iloc[r]
    for v in (R3, R1, ("R2", 2, 5)):
        z = slow(t, int(v[0][1]), v[1], v[2])
        if z is None: continue
        n += 1; bad += abs(z[0] - t[str(v)][0]) > 1e-6 or z[1] != t[str(v)][1]
print("checked by hand:", n, "different:", bad)
g = lambda v: np.array([a for a, _ in D[str(v)]])
b0 = g(NOW); win = b0 > 4.5
for v in V.VER[2:]:
    if v in (R3, R1, ("BE", 1, 5), ("BE", 3, 5), ("E50", 2, None), ("L3", 1, 5), ("E20", 1, 5)):
        q = g(v); print(f"{V.name(v):28s} of {win.sum()} full winners {(q[win] < 4.5).sum()} cut short, they made ${750 * q[win].mean():,.0f} instead of ${750 * b0[win].mean():,.0f}; the {(~win).sum()} others lost ${-750 * q[~win].mean():,.0f} instead of ${-750 * b0[~win].mean():,.0f}")
for tf in ("10m", "20m", "30m"):
    s = pickle.load(open(H / f"{tf}.pkl", "rb"))[2]; print(tf, {V.name(v): round(s[v]["total"]) for v in (NOW, R3, R1, ("BE", 3, 5), ("E50", 2, None))}, "versions above now:", sum(s[v]["total"] > s[NOW]["total"] for v in V.VER))
O = {tf: pickle.load(open(H / f"{tf}.pkl", "rb"))[2] for tf in ("10m", "20m", "30m")}
print("15m versions with more money:", sum(S[v]["total"] > S[NOW]["total"] for v in V.VER), "more per $ of drop:", sum(S[v]["per"] > S[NOW]["per"] for v in V.VER), "| smallest drop", min(S[v]["drop"] for v in V.VER))
out = {}
for v in (NOW, R3, R1):
    u = B[v].sort_values("tx", kind="stable"); pv = lambda h: u.pivot_table(index=u.tx.dt.year, columns=u.tx.dt.month, values="usd", aggfunc=h).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]
    if v == NOW: assert M == [[x or 0 for x in r] for r in page["months"]]
    cells = [(x, 2015 + a, q + 1) for a, r in enumerate(M) for q, x in enumerate(r[:12]) if C[a][q]]; Y = [(r[12], 2015 + a) for a, r in enumerate(M)]
    print(V.name(v), {k: round(S[v][k]) for k in ("n", "win", "total", "month", "drop")}, "best", max(cells), "worst", min(cells), "best yr", max(Y), "worst yr", min(Y), "losing years", sum(y[0] < 0 for y in Y))
    if v != NOW: print(json.dumps([M, C], separators=(",", ":")))
