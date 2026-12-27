"""What the overnight fee and the spread took from the final gold 15m rule. python results/round144/swapcost.py"""
import pickle, sys
from pathlib import Path
sys.argv = ["x"]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round144 as V
import numpy as np, pandas as pd
D = pickle.load(open(H / "15m.pkl", "rb"))[0]; m = V.U.World("GOLD").m; z = D[str(("NONE", 0, 5))]; rows, busy = [], -1
for n, (j, (r, x)) in enumerate(zip(D.j, z)):
    if j <= busy: continue
    busy = x; d, dist = D.d[n], D.dist[n]; px = m.o[j] + (m.sp[j] if d > 0 else 0)
    rows.append(dict(a=m.t[j], b=m.t[x], d=d, px=px, dist=dist, oz=750 / dist, swap=750 * m.swap(j, x, d, px) / dist, spread=750 * (m.sp[j] if d > 0 else m.sp[x]) / dist, slip=750 * .07 / dist, usd=750 * (r - .07 / dist)))
T = pd.DataFrame(rows); T["days"] = (T.b - T.a).dt.total_seconds() / 86400
print(len(T), "total", round(T.usd.sum()), "swap", round(T.swap.sum()), "spread", round(T.spread.sum()), "other", round(-T.slip.sum()), "before costs", round(T.usd.sum() - T.swap.sum() + T.spread.sum() + T.slip.sum()))
for k, q in T.groupby("d"): print("buys" if k > 0 else "sells", len(q), "swap", round(q.swap.sum()), "total", round(q.usd.sum()))
for lo, hi in ((0, 1), (1, 3), (3, 7), (7, 99)):
    q = T[(T.days >= lo) & (T.days < hi)]; print(f"{lo}-{hi} days: {len(q)} trades, swap avg {q.swap.mean():.1f}, worst {q.swap.min():.0f}, profit avg {q.usd.mean():.0f}")
print(T.sort_values("days").tail(6).round(2).to_string()); print(T.sort_values("swap").head(4).round(2).to_string())
