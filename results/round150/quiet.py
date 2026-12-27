"""20/50: is 'after a quiet day' real? Other lengths and limits, sells and buys, other timeframes. python results/round150/quiet.py"""
import contextlib, io, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()): import own as O
import numpy as np, pandas as pd
r, k, T = O.r, O.k, O.T
def flag(n, q): return (r < r.rolling(n).quantile(q)).shift(1, fill_value=False).reindex(k).to_numpy() == True
for n in (5, 10, 20, 40, 60):
    for q in (.35, .5, .65): f = flag(n, q); O.show(f"quiet: {n} days, below {q:.0%}", O.take(T[f])); 
f = flag(20, .5)
for nm, z in (("buys", T.d == 1), ("sells", T.d == -1)): O.show(f"quiet, {nm}", O.take(T[f & z])); O.show(f"busy, {nm}", O.take(T[~f & z]))
P = O.take(T); p = P.assign(q=f[P.index]); print("of the 182 real trades: ", p.groupby("q").usd.agg(["size", "sum", "mean", lambda x: (x > 0).mean()]).round(2).to_dict("index")); g = p.assign(y=p.t.dt.year).groupby(["q", "y"]).usd.sum().unstack(0).round().fillna(0).astype(int); print(g.T.to_string())
d = p.usd[p.q].mean() - p.usd[~p.q].mean(); rng = np.random.default_rng(1); u = p.usd.to_numpy(); n = int(p.q.sum()); print("difference a trade", round(d), "by luck", np.mean([(lambda s: s[:n].mean() - s[n:].mean())(rng.permutation(u)) >= d for _ in range(20000)]))
import pickle; D = pickle.load(open(O.H.parents[0] / "round143/trades.pkl", "rb"))
for tf in ("10m", "20m", "30m"):
    q = D[tf]; q = q[q.OLD]; kk = pd.DatetimeIndex(q.t).to_numpy().astype("datetime64[D]").astype(int); y = O.Q.yq.reindex(kk).to_numpy() == True; e = lambda v: f"{len(v)} trades {100 * (v > 0).mean():.0f}% ${v.mean() * 750 / 33:.0f} a trade"; print(tf, "20/50 | after quiet", e(q.r[y]), "| after busy", e(q.r[~y]))
