"""Round 128: month by month on $100K: the ten bots at $200, the three setups at $600 / $150, and 7 bots + 3 setups (2 Step pick)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round128 as X
X.init(0.0); lv = 2 + X.LEV.index(.002); w = {0: 600, 1: 150, lv: 200}; L, J = [], {}
for k, s, cols in (("C", "S", (0, 1, lv)), ("T", "T", (lv,)), ("H", "S", (0, 1)), ("V", "S", (lv,))):
    d = pd.DataFrame([(X.R.G0[z[2]], z[5] * w[z[0]]) for z in X.W[s][0] if z[0] in cols], columns=["t", "usd"])
    t = d.pivot_table(index=d.t.dt.year, columns=d.t.dt.month, values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13)); z = t.fillna(0).to_numpy().ravel()[:119]; q = t.stack().dropna()
    J[k] = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in t.to_numpy()]
    L.append(f"{k}: {len(d)} trades ({len(d)/119:.0f} a month), total ${z.sum():,.0f}, average ${z.mean():,.0f}, middle ${np.median(z):,.0f}, up {100*(z>0).mean():.0f}%, best {tuple(map(int,q.idxmax()))} ${q.max():,.0f}, worst {tuple(map(int,q.idxmin()))} ${q.min():,.0f}, best 3 months {100*np.sort(z)[-3:].sum()/z.sum():.0f}% of it | years " + ", ".join(f"{y} {np.nansum(r):,.0f}" for y, r in zip(t.index, t.to_numpy())))
b = pd.DataFrame([(x[0], x[7]) for x in X.pickle.load(open(X.OUT / "paths.pkl", "rb"))[0]], columns=["bot", "R"]).groupby("bot").R.agg(["size", "sum", "mean"]).round(3); L.append(b.to_string())
print("\n".join(L)); print(json.dumps(J, separators=(",", ":")).replace("null", "n")); (Path(__file__).with_suffix(".txt")).write_text("\n".join(L), encoding="utf-8")
