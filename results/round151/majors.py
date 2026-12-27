"""The user's exact 20/50 rule on the 7 majors (5R). python results/round151/majors.py"""
import json; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; dd = lambda u: (lambda o: (np.maximum.accumulate(o) - o).max())(np.r_[0, np.cumsum(u)]); J = []
for s in "GBPUSD USDJPY AUDUSD EURUSD USDCAD USDCHF NZDUSD GOLD".split():
    T = pd.read_pickle(H / f"{s}.pkl"); h = T.t.dt.hour
    for tf in ("15m", "30m", "1h"):
        for hs in ("3-10", "all"):
            q = T[(T.tf == tf) & T.own & ((hs == "all") | ((h >= 3) & (h < 10)))]; b, k = -1, []
            for a in q.itertuples():
                if a.j > b: k.append(a.Index); b = a.x5
            g = q.loc[k]; u = 750 * (g.r5 - (.07 / g.dist if s == "GOLD" else 0)); y = u.groupby(g.t.dt.year).sum(); p = [u[g.t.dt.year < 2023].sum(), u[(g.t.dt.year >= 2023) & (g.t.dt.year < 2025)].sum(), u[g.t.dt.year >= 2025].sum()]
            print(f"{s:7s} {tf:3s} {hs:4s} {len(g):4d} trades {100 * (u > 0).mean():3.0f}% {u.sum():9,.0f} drop {dd(u.to_numpy()):7,.0f} years up {(y > 0).sum()}/12 | {p[0]:8,.0f} {p[1]:8,.0f} {p[2]:8,.0f}")
            if tf == "15m" and hs == "3-10" and s != "GOLD":
                e = (g.t + pd.Timedelta(hours=7)).dt; w = pd.DataFrame(dict(y=e.year, m=e.month, u=u)); A, B = (w.pivot_table(index="y", columns="m", values="u", aggfunc=f).reindex(index=range(2015, 2027), columns=range(1, 13)).fillna(0).to_numpy() for f in ("sum", "count")); M = [[int(round(x)) for x in r] + [int(round(r.sum()))] for r in A]; C = [[int(x) for x in r] + [int(r.sum())] for r in B]; z = [(M[i][j], 2015 + i, j + 1) for i in range(12) for j in range(12) if C[i][j]]; Y = [(M[i][12], 2015 + i) for i in range(12) if C[i][12]]; J.append(f"{s} best {max(z)} worst {min(z)} yr {max(Y)} {min(Y)}\n" + json.dumps([M, C], separators=(",", ":")))
print("\n".join(J))
