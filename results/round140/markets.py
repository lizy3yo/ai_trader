"""Round 140 A: the base rule on 17 markets. python results/round140/markets.py"""
import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round140 as Z
rng = np.random.default_rng(1); L = []
per = lambda b: np.searchsorted(Z.R.PD, b.tin.to_numpy(), "right") - 1
def fam(D, w, tfs, k=Z.BASE, e="5R"):
    bs = [Z.book(D[tf][0], D[tf][0][k] & Z.hours(D[tf][0], w), e) for tf in tfs]
    return bs, pd.concat(bs)
for w in ("3-12", "3-10"):
    L.append(f"=== base rule, closes {w} New York, 5R, $33. Per market: 15m | 10+15+20+30m added up (money / 4) | 1h | random entries as good, %")
    for s in Z.SYMS:
        D = pickle.load(open(H / f"{s}.pkl", "rb")); (q,), _ = fam(D, w, ["15m"]); bs, f = fam(D, w, ["10m", "15m", "20m", "30m"]); (h,), _ = fam(D, w, ["1h"])
        g = lambda b, z=1: [33 * b["r 5R"][per(b) == p].sum() / Z.R.MON[p] / z for p in range(3)]
        real = np.mean([b["r 5R"].mean() for b in bs]); sim = np.zeros(2000)
        for tf, b in zip(["10m", "15m", "20m", "30m"], bs):
            r = D[tf][1]; r = r[Z.hours(r, w)]["r 5R"].to_numpy(); sim += r[rng.integers(0, len(r), (2000, len(b)))].mean(1) / 4
        a, c = g(q), g(f, 4); ok = len(q) >= 40 and min(a) > 0 and min(c) > 0 and (sim >= real).mean() < .05
        L.append(f"{s:10s} {len(q):4d} trades {100 * (q['r 5R'] > 0).mean():3.0f}% {' / '.join(f'{v:5.0f}' for v in a)} (avg {33 * q['r 5R'].sum() / 119:5.1f}) | {len(f) // 4:4d} {' / '.join(f'{v:5.0f}' for v in c)} (avg {33 * f['r 5R'].sum() / 119 / 4:5.1f}) | {33 * h['r 5R'].sum() / 119:5.1f} | {100 * (sim >= real).mean():5.1f}%  {'PASS' if ok else ''}")
print("\n".join(L)); (H / "markets.txt").write_text("\n".join(L), encoding="utf-8")
