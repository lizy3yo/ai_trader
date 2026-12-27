"""Round 136: profit, wins and losses per month at $33 on 1m / 5m / 15m / 1h (CLOSE entry, both checks, 5R). python results/round136/table.py"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from one_minute import E, N, job, setup

if __name__ == "__main__":
    J = [("GOLD", tf, k, 1) for tf, n in (("1m", N), ("5m", 6), ("15m", 2), ("1h", 1)) for k in range(n)]
    setup()
    with Pool(5, setup) as p: D = E.gather(p.map(job, J, chunksize=1))
    m = E.U.World("GOLD").m; P = pd.period_range("2017-01", "2026-12", freq="M"); out = {}
    for tf in ("1m", "5m", "15m", "1h"):
        t, s = D["GOLD", tf, 1]; b = E.book(t, s["Z", "CLOSE"], 5, True); u = 33 * b.r5.to_numpy(); mon = (pd.DatetimeIndex(m.t[b.x5.to_numpy()]) + pd.Timedelta(hours=7)).to_period("M")
        g = pd.DataFrame(dict(u=u, w=u > 0, l=u <= 0)).groupby(mon).sum().reindex(P); y = g.groupby(P.year).sum(); f = g.dropna(); o = np.r_[0, np.cumsum(u[np.argsort(b.x5.to_numpy(), kind="stable")])]
        print(f"{tf}: {len(u)} trades, {(u > 0).sum()} won {(u <= 0).sum()} lost, total {u.sum():.0f}, avg {u.sum() / 119:.1f}, best {f.u.idxmax()} {f.u.max():.0f}, worst {f.u.idxmin()} {f.u.min():.0f}, up {(f.u > 0).sum()} down {(f.u <= 0).sum()} none {119 - len(f)}, drop {(np.maximum.accumulate(o) - o).max():.0f}, average win {u[u > 0].mean():.0f} loss {u[u <= 0].mean():.0f}")
        out[tf] = dict(m=[[None if np.isnan(a) else [round(a), int(w), int(l)] for a, w, l in g.iloc[k:k + 12].to_numpy(float)] for k in range(0, 120, 12)], y=[[round(a), int(w), int(l)] for a, w, l in y.to_numpy(float)])
    print(json.dumps(out, separators=(",", ":")))
