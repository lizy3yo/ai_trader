"""Which of the ten bots could a person trade by hand? From the as-built trades, $33 a trade, 2017 - Nov 2026."""
from pathlib import Path
import numpy as np, pandas as pd
d = pd.read_pickle(Path(__file__).with_name("trades.pkl")); d = d[d.tin >= "2017-01-01"]; L = []
for k, g in d.groupby("k"):
    g = g.sort_values("tout"); u = g.R * 33; c = u.cumsum().to_numpy(); l = (g.R <= 0).astype(int).reset_index(drop=True)
    m = u.groupby(g.tout.dt.to_period("M")).sum().reindex(pd.period_range("2017-01", "2026-10", freq="M"), fill_value=0)
    h = (g.tout - g.tin).dt.total_seconds() / 3600
    p = [u[(g.tin >= a) & (g.tin < b)].sum() / n for a, b, n in (("2017", "2023", 72), ("2023", "2025", 24), ("2025", "2027", 22))]
    man = (g.tin + pd.Timedelta(hours=6)).dt.hour
    L.append(f"{k:14} {len(g) / 118:5.1f} trades a month | win {100 * (g.R > 0).mean():3.0f}% | longest losing run {l.groupby((l == 0).cumsum()).sum().max():2d} | $ a month {p[0]:+.0f} / {p[1]:+.0f} / {p[2]:+.0f} | worst drop ${(c - np.maximum.accumulate(np.r_[0, c])[1:]).min():,.0f} | "
             f"worst month ${m.min():+,.0f} best ${m.max():+,.0f} | held {h.median():.0f}h (middle) | avg win ${u[u > 0].mean():.0f} loss ${u[u <= 0].mean():.0f} | entries 8am-midnight Manila {100 * ((man >= 8)).mean():.0f}%")
print("\n".join(L)); Path(__file__).with_name("byhand.txt").write_text("\n".join(L), encoding="utf-8")
