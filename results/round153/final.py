"""Bitcoin 1h SMA 50: random picks, 1.5x spread, months, together with the gold 20/50. python results/round153/final.py"""
import json, sys; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import numpy as np, pandas as pd, btc as X
B, Gd = pd.read_pickle(H / "BTCUSD.pkl"), pd.read_pickle(H / "GOLD.pkl"); g = X.run(B, "SMA 50"); u = 750 * g.r5.to_numpy(); rng = np.random.default_rng(2)
P = B[(B.tf == "1h") & B.tr].reset_index(drop=True); sig = B[(B.tf == "1h") & B.tr & B["L:SMA 50"]]; w = (sig.d * 10000 + sig.y).value_counts(); ix = {a: np.flatnonzero((P.d * 10000 + P.y) == a) for a in w.index}; J, E, V = P.j.to_numpy(), P.x5.to_numpy(), 750 * P.r5.to_numpy(); r = []
for _ in range(2000):
    s = np.sort(np.concatenate([rng.choice(ix[a], n, False) for a, n in w.items()])); b, k = -1, []
    for a in s:
        if J[a] > b: k.append(a); b = E[a]
    v = V[k]; r.append((v.sum(), v.mean(), v.sum() / X.dd(v)))
r = np.array(r); print(f"SMA 50: {len(g)} trades ${u.sum():,.0f}, drop {X.dd(u):,.0f}; random candles with the trend, same years and sides: ${r[:, 0].mean():,.0f}; beaten: total {np.mean(u.sum() > r[:, 0]):.1%}, average {np.mean(u.mean() > r[:, 1]):.1%}, per drop {np.mean(u.sum() / X.dd(u) > r[:, 2]):.1%}")
k = m = 0
for v in u: k = k + 1 if v < 0 else 0; m = max(m, k)
print("longest losing run", m, "| best trade", round(u.max()), "| worst", round(u.min()), "| hours held, middle", round(float(np.median((g.x5 - g.j) / 60)), 1), "| stop, middle % of price n/a")
o = Gd[(Gd.tf == "15m") & Gd["L:EMA 20/50"] & Gd.tr & (Gd.hr >= 3) & (Gd.hr < 10)]; b, q = -1, []
for i, j, x in zip(o.index, o.j, o.x5):
    if j > b: q.append(i); b = x
o = o.loc[q]; go = pd.DataFrame(dict(t=o.t, u=750 * (o.r5 - .07 / o.dist))); bt = pd.DataFrame(dict(t=g.t, u=u)); mo = lambda z: z.groupby(z.t.dt.to_period("M")).u.sum().reindex(pd.period_range("2017-08", "2026-11", freq="M"), fill_value=0); a, b = mo(go), mo(bt); c = pd.concat([go[go.t >= "2017-08"], bt]).sort_values("t"); print(f"months together 2017-08..2026-11: correlation {a.corr(b):+.2f}; gold ${a.sum():,.0f} drop {X.dd(go[go.t >= '2017-08'].u.to_numpy()):,.0f}; bitcoin ${b.sum():,.0f} drop {X.dd(u):,.0f}; both ${c.u.sum():,.0f} drop {X.dd(c.u.to_numpy()):,.0f}, {len(c)} trades")
e = (g.t + pd.Timedelta(hours=7)).dt; h = pd.DataFrame(dict(y=e.year, m=e.month, u=u)); M, C = (h.pivot_table(index="y", columns="m", values="u", aggfunc=f).reindex(index=range(2015, 2027), columns=range(1, 13)).fillna(0).to_numpy() for f in ("sum", "count")); M = [[int(round(x)) for x in r_] + [int(round(r_.sum()))] for r_ in M]; C = [[int(x) for x in r_] + [int(r_.sum())] for r_ in C]
z = [(M[i][j], 2015 + i, j + 1) for i in range(12) for j in range(12) if C[i][j]]; Y = [(M[i][12], 2015 + i) for i in range(12) if C[i][12]]; print("best", max(z), "worst", min(z), "best yr", max(Y), "worst yr", min(Y)); print(json.dumps([M, C], separators=(",", ":")))
O = pd.read_pickle(H / "GOLD_ver.pkl"); print("gold 30m EMA 12/26 neighbours"); print(O[(O.tf == "30m") & (O.hours == "all") & (O.trend == "4h") & (O.tp == 5) & O.line.isin(["EMA 12/26", "EMA 10/20", "EMA 13/21", "EMA 13/34", "EMA 9/21"]) & O.cond.isin(["none", "12-month momentum", "20-day momentum", "Above daily 200 EMA"])][["line", "cond", "n", "win", "total", "drop", "per", "p1", "p2", "p3"]].round(0).to_string(index=False))
