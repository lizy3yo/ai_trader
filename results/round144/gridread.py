"""Round 144: is the late step real? python results/round144/gridread.py"""
import json, pickle, sys
from pathlib import Path
sys.argv = ["x"]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ladder as L
import numpy as np, pandas as pd
V, m = L.V, L.m; G = {t: pickle.load(open(H / f"grid_{t}.pkl", "rb")) for t in ("15m", "10m", "20m", "30m")}
nice = lambda v: (tuple((int(a) if a == int(a) else float(a), int(l) if l == int(l) else float(l)) for a, l in v[0]), v[1])
for t, (d, st) in G.items(): d.columns = list(d.columns[:4]) + [str(nice(v)) for v in st]; G[t] = (d, {nice(v): x for v, x in st.items()})
D, S = G["15m"]; NOW = ((), 5); s0 = S[NOW]; r = lambda v: np.array([a for a, _ in D[str(v)]]); b0 = r(NOW); page = json.loads((H.parent / "round142/page.json").read_text())
oth = lambda v: sum(G[t][1][v]["total"] for t in ("10m", "20m", "30m")); print("versions", len(S), "| other charts together, now:", round(oth(NOW)))
print("signals that reach the target with the first stop:", {k: int((r(((), k)) > k - .5).sum()) for k in (1, 2, 3, 4, 5)}, "of", len(D))
rng = np.random.default_rng(3)
for v in sorted(S, key=lambda v: -S[v]["total"])[:12]:
    if v == NOW: continue
    s, q = S[v], r(v); ch = np.abs(q - b0) > 1e-9; x = 750 * (q - b0); bs = [x[rng.integers(0, len(x), len(x))].sum() for _ in range(4000)]
    print(v, f"${s['total'] - s0['total']:+,.0f} | drop {s['drop']:,.0f} per$ {s['per']:.2f} vs {s0['per']:.2f} | periods>0 {all(p > 0 for p in s['P'])} | others {oth(v):,.0f} | {[round(G[t][1][v]['total'] - G[t][1][NOW]['total']) for t in ('10m', '20m', '30m')]} | signals changed {ch.sum()}: better {(x > 1).sum()} worse {(x < -1).sum()} ({x[x > 0].sum():+,.0f} / {x[x < 0].sum():+,.0f}) | all signals {x.sum():+,.0f}, by luck <=0 in {100 * np.mean(np.array(bs) <= 0):.0f}%")
for v in (NOW, (((4.5, 1.5),), 5), (((4, 1),), 5), (((2, 1),), 5), ((), 1), ((), 3)):
    u = V.book(D, v, m.t); pv = lambda h: u.pivot_table(index=u.tx.dt.year, columns=u.tx.dt.month, values="usd", aggfunc=h).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in z] + [int(round(np.nansum(z)))] for z in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in z] + [int(np.nansum(z))] for z in pv("count")]
    if v == NOW: assert M == [[x or 0 for x in z] for z in page["months"]]
    c = [(x, 2015 + a, k + 1) for a, z in enumerate(M) for k, x in enumerate(z[:12]) if C[a][k]]; Y = [(z[12], 2015 + a) for a, z in enumerate(M)]
    print("MONTHS", v, round(S[v]["total"]), "best", max(c), "worst", min(c), "best yr", max(Y), "worst yr", min(Y), "neg", sum(y[0] < 0 for y in Y))
    if v != NOW: print(json.dumps([M, C], separators=(",", ":")))
