"""Round 142: months of the gold 15m tab from March 2015, with trades a month, same costs as results/round134/prop.py ($750 a trade, $7 a lot, month of the Manila exit hour). python results/round142/page.py"""
import json, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools")); import round140 as Z
t = pickle.load(open(H / "m1.pkl", "rb"))["15m"][0]; d = Z.book(t, t[Z.BASE] & Z.hours(t, "3-10"), "5R")
u = pd.DataFrame({"t": (pd.DatetimeIndex(d["t 5R"]) + pd.Timedelta(hours=7)).floor("h"), "usd": 750 * (d["r 5R"].to_numpy() - .07 / d.dist.to_numpy()), "win": d["r 5R"].to_numpy() > 0}).sort_values("t", kind="stable")
piv = lambda how: u.pivot_table(index=u.t.dt.year, columns=u.t.dt.month, values="usd", aggfunc=how).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()  # noqa: E731
months = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in piv("sum")]
count = [[None if np.isnan(v) else int(v) for v in r] + [int(np.nansum(r))] for r in piv("count")]
old = json.loads((H.parents[1] / "results/round136/page.json").read_text(encoding="utf-8")); assert months[2:] == old["months"], "2017-26 must stay the same"
assert sum(r[12] for r in count) == len(d) and all((a is None) == (b is None) for x, y in zip(months, count) for a, b in zip(x, y))
run = best = 0
for w in d["r 5R"] > 0: run = 0 if w else run + 1; best = max(best, run)
o = np.r_[0, u.usd.cumsum()]
out = dict(first=2015, months=months, count=count, n=len(d), wins=round(100 * float(u.win.mean())), streak=best, drop=int(round((np.maximum.accumulate(o) - o).max())))
(H / "page.json").write_text(json.dumps(out), encoding="utf-8")
print({k: out[k] for k in ("n", "wins", "streak", "drop")}); [print(2015 + i, a[12], b) for i, (a, b) in enumerate(zip(months, count))]
