"""Round 127: month by month on $100K with the three setups at $750 gold / $250 crypto (account profit before the split)."""
import json
from pathlib import Path
import numpy as np, pandas as pd
m = pd.read_csv(Path(__file__).parents[1] / "round126/months.csv"); m["usd"] = m["sum"] * np.where(m.sym == "GOLD", 750, 250); L, J = [], {}
for k, d in (("Y", m), ("G", m[m.sym == "GOLD"]), ("B", m[m.sym == "BTCUSD"]), ("E", m[m.sym == "ETHUSD"])):
    t = d.pivot_table(index="y", columns="m", values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13)); z = t.fillna(0).to_numpy().ravel()[:119]; q = t.stack().dropna().sort_values(); y = t.sum(axis=1)
    J[k] = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in t.to_numpy()]
    run = best = 0
    for v in z: run = run + 1 if v < 0 else 0; best = max(best, run)
    f = lambda s: ", ".join(f"{i[0]}-{i[1]:02d} {v:,.0f}" for i, v in s.items())
    L.append(f"{k}: total {z.sum():,.0f}, average {z.mean():,.0f}, middle {np.median(z):,.0f}, up {(z>0).sum()} down {(z<0).sum()} flat {(z==0).sum()} of 119, losing months in a row {best} | best {f(q[::-1][:5])} | worst {f(q[:5])} | years " + ", ".join(f"{a} {b:,.0f}" for a, b in y.items()) + f" | best 3 months {100*np.sort(z)[-3:].sum()/z.sum():.0f}%")
print("\n".join(L)); print(json.dumps(J, separators=(",", ":")).replace("null", "n")); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
