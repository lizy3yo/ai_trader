"""Round 144: the user's step stops. python results/round144/ladder.py 15m | 10m 20m 30m"""
import json, pickle, sys
from pathlib import Path
TF = sys.argv[1:]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools")); sys.argv = ["x"]
import round144 as V
import numpy as np, pandas as pd
LAD = {"A 1>0 2>1": ((1, 0), (2, 1)), "B 1>0 3>1": ((1, 0), (3, 1)), "C 1>0 2>1 3>2 4>3": ((1, 0), (2, 1), (3, 2), (4, 3)), "D 2>1": ((2, 1),), "E 3>1": ((3, 1),), "F 2>0 3>1": ((2, 0), (3, 1)), "G 3>1 4>2": ((3, 1), (4, 2)), "NOW": ()}
VER = [(k, 5) for k in LAD] + [(k, None) for k in list(LAD)[:3]]
W = V.U.World("GOLD"); m = W.m; page = json.loads((H.parent / "round142/page.json").read_text())
def play(j, d, dist, end, steps, tp, check=False):
    px = m.o[j] + (m.sp[j] if d > 0 else 0); e = d * px; s = slice(j, end); sp = 0.0 if d > 0 else m.sp[s]
    op = d * (m.o[s] + sp); hi, lo = (m.h[s], m.l[s]) if d > 0 else (-(m.l[s] + sp), -(m.h[s] + sp)); best = np.r_[e, np.maximum(np.maximum.accumulate(hi), e)[:-1]]; st = np.full(end - j, e - dist)
    for a, l in steps: st = np.where(best >= e + a * dist, np.maximum(st, e + l * dist), st)
    n = end - j; h = lo <= st; x = int(np.argmax(h)) if h.any() else n; q = (st[x] if x == 0 else min(st[x], op[x])) if x < n else d * (m.o[end] + (m.sp[end] if d < 0 else 0))
    if tp:
        g = hi[:min(x + 1, n)] >= e + tp * dist; g[0] = False
        if g.any() and int(np.argmax(g)) < x: x = int(np.argmax(g)); q = max(e + tp * dist, op[x])
    if check:                                                                                       # the same, minute by minute
        b = e; lv = e - dist; y = n; z = d * (m.o[end] + (m.sp[end] if d < 0 else 0))
        for k in range(n):
            for a, l in steps:
                if b >= e + a * dist: lv = max(lv, e + l * dist)
            if lo[k] <= lv: y, z = k, lv if k == 0 else min(lv, op[k]); break
            if tp and k and hi[k] >= e + tp * dist: y, z = k, max(e + tp * dist, op[k]); break
            b = max(b, hi[k])
        assert (y, round(z, 6)) == (x, round(q, 6)), (j, steps)
    return ((q - e) + m.swap(j, j + x, d, px)) / dist, j + x
for tf in TF:
    D, B, S = pickle.load(open(H / f"{tf}.pkl", "rb")); b = W.low(tf); side = np.sign(W.B4["C"] - W.B4["E"][200]); nx = {d: np.r_[V.F.next_true(side != d), W.B4["nb"]] for d in (1, -1)}; res = {}
    for r, t in enumerate(D.itertuples()):
        i = int(np.searchsorted(b["end"], t.j)); k = b["k4"][i]; end = max(min(int(np.searchsorted(m.t, m.t[t.j] + V.U.CAP)), m.n - 1, max(int(np.r_[W.B4["end"], m.n - 1][nx[t.d][min(k + 1, W.B4["nb"])]]), t.j + 1)), t.j + 1)
        for v in VER: res.setdefault(v, []).append(play(t.j, t.d, t.dist, end, LAD[v[0]], v[1], check=r % 6 == 0))
    out = {}
    for v in VER: D[str(v)] = res[v]
    assert all(abs(a[0] - c[0]) < 1e-9 for a, c in zip(D[str(("NOW", 5))], D[str(("NONE", 0, 5))]))
    b0 = np.array([a for a, _ in D[str(("NOW", 5))]]); win = b0 > 4.5; print("===", tf)
    for v in VER:
        u = V.book(D, v, m.t); s = V.stat(u); q = np.array([a for a, _ in D[str(v)]]); flat = (np.abs(u.usd) < 60).sum()
        print(f"{v[0]:18s} {'5R' if v[1] else 'no target':9s} {s['n']:4d} trades, wins {s['win']:3.0f}%, about zero {100 * flat / len(u):3.0f}%, full loss {100 * (u.r < -.9).mean():3.0f}%, ${s['total']:9,.0f}, a month {s['month']:5,.0f} ({' / '.join(f'{x:6,.0f}' for x in s['P'])}), drop {s['drop']:7,.0f}, per $100 {s['per']:4.1f}, years up {s['up']} | full winners cut {(q[win] < 4.5).sum()} of {win.sum()}")
        if tf == "15m" and v in (("A 1>0 2>1", 5), ("B 1>0 3>1", 5), ("E 3>1", 5), ("G 3>1 4>2", 5)):
            pv = lambda h: u.pivot_table(index=u.tx.dt.year, columns=u.tx.dt.month, values="usd", aggfunc=h).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
            M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]
            c = [(x, 2015 + a, k + 1) for a, r in enumerate(M) for k, x in enumerate(r[:12]) if C[a][k]]; Y = [(r[12], 2015 + a) for a, r in enumerate(M)]; out[v[0]] = dict(M=M, C=C, best=[max(c), min(c), max(Y), min(Y)], neg=sum(y[0] < 0 for y in Y))
    for k, v in out.items(): print("MONTHS", k, v["best"], "losing years", v["neg"]); print(json.dumps([v["M"], v["C"]], separators=(",", ":")))
