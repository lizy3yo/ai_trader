"""Second look at 'after a quiet day': own daily candles from the broker file, by-hand versions, months. python results/round150/quiet2.py"""
import contextlib, io, json, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()): import own as O
import numpy as np, pandas as pd
c = pd.read_csv(O.H.parents[1] / "data/m1/gold_m1.csv", usecols=["time", "high", "low", "close"]); g = c.groupby(c.time.str[:10]); D = pd.DataFrame(dict(h=g.high.max(), l=g.low.min(), c=g.close.last(), n=g.size())); D = D[D.n > 600]; days = D.index.tolist(); rng = (D.h - D.l).tolist()
P = O.take(O.T); bd = (P.t + pd.Timedelta(hours=7)).dt.strftime("%Y-%m-%d"); import bisect
mine = [(lambda i: rng[i - 1] < float(np.median(rng[i - 20:i])))(bisect.bisect_left(days, d)) if bisect.bisect_left(days, d) >= 20 else False for d in bd]
print("quiet flag, second calculation from the broker's daily candles:", sum(a == b for a, b in zip(mine, P.yq)), "of", len(P), "the same")
tr = np.maximum(D.h, D.c.shift()) - np.minimum(D.l, D.c.shift()); X = dict(zip(days, range(len(days)))); at = lambda s: s.shift(1).reindex([days[bisect.bisect_left(days, d) - 1 + 1] if bisect.bisect_left(days, d) < len(days) else days[-1] for d in (O.T.t + pd.Timedelta(hours=7)).dt.strftime("%Y-%m-%d")]).to_numpy()
r = D.h - D.l; O.show("daily candle smaller than ATR(14)", O.take(O.T[at((r < tr.rolling(14).mean()).astype(float)) == 1])); O.show("... than the average of the last 20", O.take(O.T[at((r < r.rolling(20).mean()).astype(float)) == 1])); O.show("... than the day before it", O.take(O.T[at((r < r.shift()).astype(float)) == 1])); O.show("... than 75% of ATR(14)", O.take(O.T[at((r < .75 * tr.rolling(14).mean()).astype(float)) == 1]))
O.show("plain 20/50", P); O.show("after a quiet day", Q := O.take(O.T[O.T.yq == True]))
for n, q in (("quiet", Q), ("plain", P)):
    u = q.usd.to_numpy(); k = b = 0
    for v in u: k = k + 1 if v < 0 else 0; b = max(b, k)
    print(n, "longest losing run", b, "| best trade", round(u.max()), "| without its 3 best trades", round(np.sort(u)[:-3].sum()))
e = (Q.t + pd.Timedelta(hours=7)).dt; h = pd.DataFrame(dict(y=e.year, m=e.month, u=Q.usd)); pv = lambda f: h.pivot_table(index="y", columns="m", values="u", aggfunc=f).reindex(index=range(2015, 2027), columns=range(1, 13)).fillna(0).to_numpy()
M, C = pv("sum"), pv("count"); M = [[int(round(x)) for x in a] + [int(round(a.sum()))] for a in M]; C = [[int(x) for x in a] + [int(a.sum())] for a in C]; z = [(M[i][k], 2015 + i, k + 1) for i in range(12) for k in range(12) if C[i][k]]; Y = [(M[i][12], 2015 + i) for i in range(12) if C[i][12]]; print("best", max(z), "worst", min(z), "best yr", max(Y), "worst yr", min(Y)); print(json.dumps([M, C], separators=(",", ":")))
O_ = pd.concat([pd.read_pickle(O.H / f"mix_{s}.pkl") for s in ("US100Cash", "US500Cash", "GOLD")]); print("last quiet/busy day in the data:", days[-1], "range", round(rng[-1], 1), "middle of 20", round(float(np.median(rng[-20:])), 1))
