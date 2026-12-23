"""Round 118 sanity checks on one market / bar size: no future data used, trades re-priced by a plain minute loop, and the random baseline."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round118 as Q
sym, tf = sys.argv[1], sys.argv[2]
m = Q.R.R28.Mkt(sym); B = Q.F.bars(m, tf); O = m.o[B["cut"]]
out = [f"## {sym} {tf}"]
# 1 future data: signals from the first part of the bars must equal the full run's signals up to there
nb = B["nb"]; bad = 0; tot = 0
for c in (nb // 3, nb // 2, nb - 500):
    P = {x: B[x][:c] for x in ("H", "L", "C", "atr")} | {"nb": c}
    for d in (1, -1):
        a, b = Q.Side(B, O, d), Q.Side(P, O[:c], d)
        for N in (2, 5):
            for fn in ("zones", "sweeps"):
                u = [z for z in getattr(a, fn)(N) if z[0] < c - 1]; v = getattr(b, fn)(N)
                tot += len(u); bad += sum(p != q for p, q in zip(u, v)) + abs(len(u) - len(v))
out.append(f"signals that change when later bars are removed: {bad} of {tot:,}")
# 2 plain loop re-pricing of 150 block trades (without swap) and by-entry averages
S = {d: Q.Side(B, O, d) for d in (1, -1)}
T = {d: Q.ob_trades(m, B, S[d], S[d].zones(2)) for d in S}
rng = np.random.default_rng(1); al = [(d, e, x) for d in T for e, l in T[d].items() for x in l]
diff = 0; n = 0
for i in rng.choice(len(al), 150, replace=False):
    d, e, (k, ind, r, off) = al[i]
    R0, _, j, x, _, _, px, st, tp = r
    res = None
    for t in range(j, min(j + 60000, m.n)):
        sp = m.sp[t] if d < 0 else 0
        if (m.l[t] <= st) if d > 0 else (m.h[t] + sp >= st): res = (t, st, "stop"); break
        if t > j and ((m.h[t] >= tp) if d > 0 else (m.l[t] + sp <= tp)): res = (t, tp, "tp"); break
    if res is None: continue
    n += 1
    gross = (R0 * abs(px - st) - m.swap(j, x, d, px))
    exp = (res[1] - px) * d
    if res[0] != x or (abs(gross - exp) > 0.15 * abs(px - st)): diff += 1
out.append(f"plain-loop check: {diff} of {n} trades differ")
for e in sorted({e for d in T for e in T[d]}):
    l = [x[2] for d in T for x in T[d].get(e, [])]
    v = np.array([z[0] for z in l]); tg = np.array([z[5] for z in l]); ra = np.array([z[4] for z in l])
    out.append(f"  block {e[0]:4} {e[1]:3}: n {len(v)} avg {v.mean():+.2f}R win {100*(v>0).mean():.0f}% (break-even needs {100/(1+np.median(tg)):.0f}%), stop {np.median(ra):.2f} ATR, 1.5x cost {np.mean([z[1] for z in l]):+.2f}R")
print("\n".join(out))
