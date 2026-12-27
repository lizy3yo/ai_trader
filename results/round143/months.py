"""Round 143: month tables like the page's (exit month on the broker's clock, $750 a trade, $7 a lot) for the old and the new rule. python results/round143/months.py"""
import json, sys, pickle
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np, pandas as pd
W = R.U.World("GOLD"); m, b = W.m, W.low("15m"); T = pickle.load(open(H / "trades.pkl", "rb"))["15m"]; page = json.loads((H.parent / "round142/page.json").read_text()); out = {}
i, j, d = T.i.to_numpy(), T.j.to_numpy(), T.d.to_numpy(); px = m.o[j] + np.where(d > 0, m.sp[j], 0); at = b["atr"][i]
T["dist"] = np.maximum(np.where(d > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at)
for k, name in (("OLD", "old"), ("A20", "new")):
    q = R.book(T, k); best = None
    for sh in (0,):
        t = pd.DatetimeIndex(m.t[np.minimum(q.x.to_numpy() + sh, m.n - 1)]) + pd.Timedelta(hours=7)
        u = pd.DataFrame({"t": t, "usd": 750 * (q.r.to_numpy() / 33 - .07 / q.dist.to_numpy())}); pv = lambda h: u.pivot_table(index=u.t.dt.year, columns=u.t.dt.month, values="usd", aggfunc=h).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
        M = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[None if np.isnan(v) else int(v) for v in r] + [int(np.nansum(r))] for r in pv("count")]
        if name == "old":
            print("shift", sh, "cells that differ from the page:", sum(a != c for x, y in zip(M, page["months"]) for a, c in zip(x, y)), "counts:", sum(a != c for x, y in zip(C, page["count"]) for a, c in zip(x, y)))
        if sh == 0: best = (M, C, u)
    M, C, u = best; assert name == "new" or (M == page["months"] and C == page["count"])
    o = np.r_[0, u.usd.cumsum()]; cells = [(v, 2015 + a, c + 1) for a, r in enumerate(M) for c, v in enumerate(r[:12]) if v is not None]; yrs = [(r[12], 2015 + a) for a, r in enumerate(M)]
    out[name] = dict(months=M, count=C); print(name, "n", len(q), "wins %.0f%%" % (100 * (u.usd > 0).mean()), "total", round(u.usd.sum()), "month", round(u.usd.sum() / 141), "drop", round((np.maximum.accumulate(o) - o).max()), "best", max(cells), "worst", min(cells), "best yr", max(yrs), "worst yr", min(yrs), "up", sum(v[0] > 0 for v in cells), "down", sum(v[0] < 0 for v in cells), "none", 141 - len(cells))
(H / "months.json").write_text(json.dumps(out), encoding="utf-8"); print(json.dumps(out, separators=(",", ":")).replace("null", "0"))
