"""How long the trades of the final gold 15m rule last. python results/round144/howlong.py"""
import pickle, sys
from pathlib import Path
sys.argv = ["x"]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round144 as V
import numpy as np, pandas as pd
D = pickle.load(open(H / "15m.pkl", "rb"))[0]; m = V.U.World("GOLD").m; z = D[str(("NONE", 0, 5))]; keep, busy = [], -1
for n, (j, (r, x)) in enumerate(zip(D.j, z)):
    if j > busy: keep.append(n); busy = x
T = pd.DataFrame([dict(a=m.t[D.j[n]], b=m.t[z[n][1]], r=z[n][0], usd=750 * (z[n][0] - .07 / D.dist[n])) for n in keep]); T["h"] = (T.b - T.a).dt.total_seconds() / 3600
T["how"] = np.where(T.r > 4.5, "target", np.where(T.r < -.9, "stop", "4h exit")); print(len(T), round(T.usd.sum()))
T["nights"] = (((T.b + pd.Timedelta(hours=7)).dt.normalize() - (T.a + pd.Timedelta(hours=7)).dt.normalize()).dt.days)
f = lambda q: f"{len(q):3d} trades, median {q.h.median():6.1f} h, average {q.h.mean():6.1f} h, middle half {q.h.quantile(.25):.1f}-{q.h.quantile(.75):.1f} h, longest {q.h.max() / 24:.1f} days, shortest {q.h.min() * 60:.0f} min"
print("all    ", f(T)); print("winners", f(T[T.usd > 0])); print("losers ", f(T[T.usd <= 0]))
for k, q in T.groupby("how"): print(f"{k:8s}", f(q), f"${q.usd.sum():,.0f}")
for n, q in (("all", T), ("winners", T[T.usd > 0]), ("losers", T[T.usd <= 0])): print(n, {k: f"{int(c)} ({100 * c / len(q):.0f}%)" for k, c in zip(("<1h", "1-4h", "4-24h", "1-3d", "3-7d", ">7d"), np.histogram(q.h, [0, 1, 4, 24, 72, 168, 1e9])[0])}, "same broker day", (q.nights == 0).sum(), "over a weekend", int(sum(((b + pd.Timedelta(hours=7)).normalize() - (a + pd.Timedelta(hours=7)).normalize()).days + (a + pd.Timedelta(hours=7)).weekday() >= 5 for a, b in zip(q.a, q.b))))
print(T.sort_values("h").tail(4)[["a", "b", "h", "how", "usd"]])
