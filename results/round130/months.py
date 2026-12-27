"""Round 130: the 20/50 pullback month by month at the risk of the breakout table ($750 gold, $250 crypto), and the example trades."""
import json, pickle, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round130 as X
if __name__ == "__main__":
    with Pool(3) as p: got = p.map(X.job, ["GOLD", "BTCUSD", "ETHUSD"], chunksize=1)
    d = pd.DataFrame([(z["sym"], X.R.G0[z["z"][2]], z["z"][5] * (750 if z["sym"] == "GOLD" else 250)) for g in got for z in g[1]["P", False]], columns=["s", "t", "usd"]); J, L = {}, []
    for k, g in [("Y", d)] + [(s[0], g) for s, g in d.groupby("s")]:
        t = g.pivot_table(index=g.t.dt.year, columns=g.t.dt.month, values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13)); z = t.fillna(0).to_numpy().ravel()[:119]; u = t.stack().dropna().sort_values(); run = best = 0
        for v in z: run = run + 1 if v < 0 else 0; best = max(best, run)
        J[k] = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in t.to_numpy()]; f = lambda s: ", ".join(f"{i[0]}-{i[1]:02d} {v:,.0f}" for i, v in s.items())
        o = g.sort_values("t").usd.cumsum().to_numpy(); o = np.r_[0, o]
        L.append(f"{k}: {len(g)} trades, total {z.sum():,.0f}, average {z.mean():,.0f}, middle {np.median(z):,.0f}, up {(z>0).sum()} down {(z<0).sum()}, losing months in a row {best}, worst drop {(np.maximum.accumulate(o)-o).max():,.0f} | best {f(u[::-1][:5])} | worst {f(u[:5])} | years {', '.join(f'{a} {np.nansum(b):,.0f}' for a, b in zip(t.index, t.to_numpy()))} | best 3 months {100*np.sort(z)[-3:].sum()/z.sum():.0f}%")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8"); json.dump(J, open(Path(__file__).with_name("months750.json"), "w"))
    for i, e in enumerate(pickle.load(open(X.OUT / "examples.pkl", "rb"))): print(i, {k: v for k, v in e.items() if k != "c"}, len(e["c"]))
