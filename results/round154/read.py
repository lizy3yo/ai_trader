"""Round 154 reading: all versions, honest choice, luck, link with the 20/50. python results/round154/read.py [spread factor]"""
import sys, itertools; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; TFS = ("30m", "1h", "4h"); ST = ("candle", "2ATR", "3ATR"); TG = (1, 1.5, 2, 2.5, 3, 5); T = {k: pd.read_pickle(H / f"{k}.pkl") for k in TFS}; MON = 141; X = 1.0
def dd(u): o = np.cumsum(u); return max((np.maximum.accumulate(np.maximum(o, 0)) - o).max(), 1)
def usd(t, s, g, f=1.0): D = t[f"D {s}"].to_numpy(); return 750 * (t[f"r {s} {g}"].to_numpy() - .07 / D - (f - 1) * t.sp.to_numpy() / D)
def pick(t, sg, hs, tr, sd): return t[f"S:{sg}"].to_numpy() & ((hs == "awake") | ((t.hr >= 3) & (t.hr < 10)).to_numpy()) & (True if tr == "none" else t[f"T:{tr}"].to_numpy()) & ((sd == "both") | (t.d > 0).to_numpy())
def book(ix, J, E):
    b, k = -1, []
    for a in ix:
        if J[a] > b: k.append(a); b = E[a]
    return np.array(k, int)
def per(u, y): return u[y < 2023].sum(), u[(y >= 2023) & (y < 2025)].sum(), u[y >= 2025].sum()
def versions(minn=60):
    for tf in TFS:
        t = T[tf]; J = t.j.tolist(); E = {(s, g): t[f"x {s} {g}"].tolist() for s in ST for g in TG}; U = {(s, g): usd(t, s, g) for s in ST for g in TG}; y = t.y.to_numpy()
        for sg, hs, tr, sd in itertools.product([c[2:] for c in t if c[:2] == "S:"], ("3-10", "awake"), ("none", "4h", "D50", "1h 400"), ("both", "buys")):
            ix = np.flatnonzero(pick(t, sg, hs, tr, sd)).tolist()
            if len(ix) < minn: continue
            for s in ST:
                for g in TG:
                    k = book(ix, J, E[s, g])
                    if len(k) >= minn: yield dict(tf=tf, sig=sg, hours=hs, trend=tr, side=sd, stop=s, tp=g), k, U[s, g][k], y[k]
def own():
    G = pd.read_pickle(H.parent / "round153/GOLD.pkl"); o = G[(G.tf == "15m") & G["L:EMA 20/50"] & G.tr & (G.hr >= 3) & (G.hr < 10)]; b, q = -1, []
    for i, j, x in zip(o.index, o.j, o.x5):
        if j > b: q.append(i); b = x
    o = o.loc[q]; return pd.DataFrame(dict(t=o.t, u=750 * (o.r5 - .07 / o.dist)))
if __name__ == "__main__":
    pd.set_option("display.width", 250); O = own(); assert len(O) == 182; row, M, dif = [], [], []; w0 = pd.Timestamp("2015-01-05"); nw = 640; wk = {k: ((T[k].t - w0).dt.days // 7).to_numpy() for k in TFS}
    for v, k, u, y in versions():
        a = per(u, y); d = dd(u); row.append((*v.values(), len(u), 100 * (u > 0).mean(), u.sum(), d, 100 * u.sum() / MON / d, *a, u.sum() / u.std() / len(u) ** .5, a[0] / dd(u[y < 2023])))
        if len(u) >= 100: M.append(np.bincount(wk[v["tf"]][k], u - u.mean(), nw).astype(np.float32))
    V = pd.DataFrame(row, columns="tf sig hours trend side stop tp n win total drop per p1 p2 p3 t q1".split()); V["avg"] = V.total / V.n; V.to_pickle(H / "ver.pkl"); ok = (V.n >= 100) & (V.p1 > 0) & (V.p2 > 0) & (V.p3 > 0) & (V.per >= 5); P = V[ok]
    print(f"{len(V)} versions, {100 * (V.total > 0).mean():.0f}% make money, average trade ${V.avg.mean():.0f}; pass the money limits {len(P)}, of these 40%+ wins {(P.win >= 40).sum()}, 50%+ wins {(P.win >= 50).sum()}")
    c = V[V.n >= 100].sort_values("q1", ascending=False).head(20); print(f"honest choice: 20 best of 2015-22 made ${c.p1.mean():,.0f} each, then 2023-26 ${(c.p2 + c.p3).mean():,.0f}, up {100 * ((c.p2 + c.p3) > 0).mean():.0f}%")
    M = np.array(M); yr = (w0 + pd.to_timedelta(np.arange(nw) * 7, unit="D")).year.to_numpy(); q = [yr < 2023, (yr == 2023) | (yr == 2024), yr >= 2025]; rng = np.random.default_rng(3); out = []
    for _ in range(120):
        Z = M * rng.choice(np.array([-1, 1], np.float32), nw); s = np.cumsum(Z, 1); d = np.maximum((np.maximum.accumulate(np.maximum(s, 0), 1) - s).max(1), 1); p = np.where(np.all([Z[:, z].sum(1) > 0 for z in q], 0), 100 * s[:, -1] / MON / d, 0); out.append(((p >= 5).sum(), p.max()))
    out = np.array(out); print(f"luck: {out[:, 0].mean():.0f} on average (middle {np.median(out[:, 0]):.0f}), as many in {np.mean(out[:, 0] >= len(P)):.0%}; best per $100 {P.per.max():.1f}, as good by luck {np.mean(out[:, 1] >= P.per.max()):.0%}")
    f = "tf sig hours trend side stop tp n win total drop per p1 p2 p3 t".split()
    print("== best per $ of drop"); print(P.sort_values("per", ascending=False)[f].head(25).round(1).to_string(index=False)); print("== 50%+ wins"); print(P[P.win >= 50].sort_values("per", ascending=False)[f].head(12).round(1).to_string(index=False))
    print("== signals: how many versions pass, average trade"); print(V.groupby("sig").agg(n=("avg", "size"), avg=("avg", "mean"), up=("total", lambda x: round(100 * (x > 0).mean()))).join(P.groupby("sig").size().rename("passed")).fillna(0).sort_values("avg", ascending=False).round(0).to_string())
    x = V[(V.tf == "1h") & (V.sig == "High of 360 candles") & (V.trend == "1h 400") & (V.side == "buys") & (V.stop.isin(["2ATR", "3ATR"]))]; print("== the breakout of the Trade by hand page"); print(x[f].round(1).to_string(index=False))
