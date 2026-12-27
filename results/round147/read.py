"""Round 147: all versions, luck of the best of 720, second calculation. python results/round147/read.py"""
import pickle, sys
from pathlib import Path
sys.argv = ["x"]; H = Path(__file__).resolve().parent
import numpy as np, pandas as pd
RES, TP, NAME = {}, (1, 2, 3, 5), {1080: "18:00", 180: "3:00", 480: "8:00", 570: "9:30", 0: "4h midnight", -1: "yesterday"}
for f in ("1080_180", "480_570", "0_-1"): r, D = pickle.load(open(H / f"{f}.pkl", "rb")); RES |= r
D = pd.DatetimeIndex(D); per = np.searchsorted(np.array(("2017-01-01", "2023-01-01", "2025-01-01"), "datetime64[D]").astype("datetime64[ns]"), D.to_numpy().astype("datetime64[ns]"), "right"); MON = np.array((22, 72, 24, 23))
rows, P = [], np.zeros((len(D), 720), np.float32)
for (op, size, how, st, f), v in RES.items():
    q = v[:, 0].astype(int)
    for a, tp in enumerate(TP):
        u = 750 * v[:, 4 + 2 * a]; n = len(rows); P[q, n] = u; o = np.r_[0, u.cumsum()]; dd = (np.maximum.accumulate(o) - o).max(); y = np.bincount(D.year.to_numpy()[q] - 2015, u, 12)
        rows.append(dict(op=op, size=size, how=how, st=st, trend=f, tp=tp, n=len(u), win=100 * (u > 0).mean(), avg=u.mean(), total=u.sum(), month=u.sum() / 141, drop=dd, per=100 * u.sum() / 141 / dd, p=np.bincount(per[q], u, 4) / MON, up=(y > 0).sum(), t=u.mean() / u.std() * len(u) ** .5))
T = pd.DataFrame(rows); T.to_pickle(H / "table.pkl"); print(len(T), "versions; make money:", (T.total > 0).sum(), "| in all four periods:", sum(min(p) > 0 for p in T.p), "| average version $", round(T.avg.mean(), 1), "a trade")
print(T.groupby("trend").agg(money=("total", lambda x: (x > 0).sum()), of=("total", "size"), avg=("avg", "mean")).round(1).to_string()); print(T.groupby("how").agg(money=("total", lambda x: (x > 0).sum()), of=("total", "size"), avg=("avg", "mean")).round(1).to_string()); print(T.groupby("op").agg(money=("total", lambda x: (x > 0).sum()), of=("total", "size"), avg=("avg", "mean")).round(1).to_string())
SZ = (5, 15, 30, 60)
def nb(r):
    k = (T.op == r.op) & (T.how == r.how) & (T.trend == r.trend); z = lambda **c: T[k & np.logical_and.reduce([T[a] == b for a, b in c.items()])].total.tolist(); out = []
    if r["size"] in SZ and r.op > 0: i = SZ.index(r["size"]); out += sum((z(size=SZ[j], tp=r.tp, st=r.st) for j in (i - 1, i + 1) if 0 <= j < 4), [])
    i = TP.index(r.tp); out += sum((z(size=r["size"], tp=TP[j], st=r.st) for j in (i - 1, i + 1) if 0 <= j < 4), []); return out + ([] if r.how == "FADE" else z(size=r["size"], tp=r.tp, st="mid" if r.st == "far" else "far"))
show = lambda r: f"{NAME[r.op]:11s} {r['size']:4d}m {r.how:6s} {r.st:3s} {'4h trend' if r.trend else 'no trend':8s} {r.tp}R {r.n:4d} trades, wins {r.win:3.0f}%, avg {r.avg:5.0f}, ${r.total:8,.0f}, a month {r.month:5,.0f} ({' / '.join(f'{x:5,.0f}' for x in r.p)}), drop {r['drop']:7,.0f}, per $100 {r.per:4.1f}, up {r.up}, t {r.t:4.1f}, neighbours up {sum(x > 0 for x in nb(r))}/{len(nb(r))}"
print("-- highest t"); [print(show(r)) for _, r in T.sort_values("t", ascending=False).head(12).iterrows()]
print("-- best per $ of drop, all four periods up"); G = T[[min(p) > 0 for p in T.p]]; [print(show(r)) for _, r in G.sort_values("per", ascending=False).head(12).iterrows()]
print("-- the plain ones: 15m candle, break, other side, 2R"); [print(show(r)) for _, r in T[(T["size"].isin((15, 240, 1440))) & (T.how == "BREAK") & (T.st == "far") & (T.tp == 2)].iterrows()]
used = P != 0; mu = T.avg.to_numpy(np.float32); C = np.where(used, P - mu, 0); C2 = C ** 2; rng = np.random.default_rng(147); best = []; days = np.arange(len(D))
for _ in range(40):                                                       # 25 x 40 = 1,000 resamples of whole days
    w = np.stack([np.bincount(rng.integers(0, len(D), len(D)), minlength=len(D)) for _ in range(25)]).astype(np.float32); s, s2 = w @ C, w @ C2; best += (s / np.sqrt(s2)).max(1).tolist()
top = T.t.max(); print(f"highest t {top:.2f}; the best of 720 no-edge versions reaches it in {100 * np.mean(np.array(best) >= top):.0f}% (middle best {np.median(best):.2f}, 95% limit {np.quantile(best, .95):.2f})")
