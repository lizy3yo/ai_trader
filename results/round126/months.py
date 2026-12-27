"""Round 126: month by month in $ on $100K at the usable risk levels (account profit before the 80% split and 3% fee)."""
import json
from pathlib import Path
import numpy as np, pandas as pd
P = Path(__file__).parent; m = pd.read_csv(P / "months.csv"); L = []; J = {}
for key, g, c in (("n", 750, 200), ("c", 500, 200), ("h", 750, 300)):
    d = m.assign(usd=m["sum"] * np.where(m.sym == "GOLD", g, c)); J[key] = {}
    for k, q in (("G", d[d.sym == "GOLD"]), ("B", d[d.sym == "BTCUSD"]), ("E", d[d.sym == "ETHUSD"]), ("Y", d)):
        t = q.pivot_table(index="y", columns="m", values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13)); s = t.stack().dropna()
        J[key][k] = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in t.to_numpy()]
        z = t.fillna(0).to_numpy().ravel()[:119]
        L.append(f"gold ${g} crypto ${c} {k}: total ${s.sum():,.0f}, average ${s.sum() / 119:,.0f} a month, middle ${np.median(z):,.0f}, up {100 * (z > 0).mean():.0f}% down {100 * (z < 0).mean():.0f}%, best {s.idxmax()} ${s.max():,.0f}, worst {s.idxmin()} ${s.min():,.0f}, best 3 {100 * np.sort(z)[-3:].sum() / z.sum():.0f}% | years " + ", ".join(f"{y}: {v:,.0f}" for y, v in zip(t.index, np.nansum(t, 1))))
print("\n".join(L)); print(json.dumps(J, separators=(",", ":")).replace("null", "n")); (P / "months.txt").write_text("\n".join(L), encoding="utf-8")
