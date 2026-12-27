"""Round 132 follow-up: are gold 1h ONE and 15m ZERO real or a few big trades? python results/round132/look.py"""
import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round132 as T
g = pickle.load(open(T.OUT / "trades.pkl", "rb")); rng = np.random.default_rng(1)
f = lambda s, tf, v, k="P": pd.concat([pd.DataFrame(g[x, tf][v][0][k]).drop(columns="z") for x in s])
L = []
for n, s, tf, v in (("gold", ["GOLD"], "1h", "NOW"), ("gold", ["GOLD"], "1h", "ONE"), ("gold", ["GOLD"], "1h", "SKIPPED"), ("all", list(T.SYM), "15m", "NOW"), ("all", list(T.SYM), "15m", "ZERO"), ("gold", ["GOLD"], "15m", "ZERO")):
    d, b = f(s, tf, v), f(s, tf, "NOW"); u = 33 * d.R; top = np.sort(u)[::-1]
    L += [f"{n} {tf} {v}: {T.line(d)}", f"    total ${u.sum():,.0f}, without the best 5 trades ${u.sum() - top[:5].sum():,.0f}, best 3 {[int(x) for x in top[:3]]} | random pick of NOW as good {100 * np.mean([rng.choice(b.R.to_numpy(), min(len(d), len(b)), False).mean() >= d.R.mean() for _ in range(4000)]):.0f}%"
          + " | years " + ", ".join(f"{y} {33 * q.R.sum():.0f}" for y, q in d.groupby(d.tin.dt.year))]
for tf in T.TF: L.append(f"gold {tf}, $ a trade NOW / ONE / ZERO / SKIPPED: " + " / ".join(f"{33 * f(['GOLD'], tf, v).R.mean():.2f}" for v in ("NOW", "ONE", "ZERO", "SKIPPED")) + "   2R: " + " / ".join(f"{33 * f(['GOLD'], tf, v, 'P2').R.mean():.2f}" for v in ("NOW", "ONE", "ZERO", "SKIPPED")))
print("\n".join(L)); (T.OUT / "look.txt").write_text("\n".join(L), encoding="utf-8")
