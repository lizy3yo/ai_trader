import json, pickle
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; RES = {}
for f in ("1080_180", "480_570", "0_-1"): r, D = pickle.load(open(H / f"{f}.pkl", "rb")); RES |= r
D = pd.DatetimeIndex(D)
for k, a in (((0, 240, "BREAK", "far", 1), 3), ((-1, 1440, "BREAK", "far", 1), 1), ((570, 15, "BREAK", "far", 1), 1), ((570, 15, "RETEST", "far", 1), 1)):
    v = RES[k]; u = 750 * v[:, 4 + 2 * a]; t = D[v[:, 0].astype(int)]; g = pd.DataFrame(dict(y=t.year, m=t.month, u=u)); pv = lambda f: g.pivot_table(index="y", columns="m", values="u", aggfunc=f).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]
    c = [(x, 2015 + i, j + 1) for i, r in enumerate(M) for j, x in enumerate(r[:12]) if C[i][j]]; Y = [(r[12], 2015 + i) for i, r in enumerate(M)]; o = np.r_[0, u.cumsum()]
    print(k, a, len(u), f"{100 * (u > 0).mean():.0f}% ${u.sum():,.0f} drop {(np.maximum.accumulate(o) - o).max():,.0f} median stop ${np.median(v[:, 3]):.1f}", "best", max(c), "worst", min(c), "best yr", max(Y), "worst yr", min(Y), "neg", sum(y[0] < 0 for y in Y)); print(json.dumps([M, C], separators=(",", ":")))
