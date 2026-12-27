"""Round 143: the softer 50 rule (a body may cross the 50, only a WHOLE body past it ends the setup; N50) by month at $750, against the old rule. python results/round143/soft50.py"""
import json, sys, pickle
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np, pandas as pd
W = R.U.World("GOLD"); m, b = W.m, W.low("15m"); T = pickle.load(open(H / "trades.pkl", "rb"))["15m"]; page = json.loads((H.parent / "round142/page.json").read_text()); E, O = b["E"], m.o[b["cut"]]
i, j, d = T.i.to_numpy(), T.j.to_numpy(), T.d.to_numpy(); px = m.o[j] + np.where(d > 0, m.sp[j], 0); at = b["atr"][i]
T["usd"] = 750 * (T.r / 33 - .07 / np.maximum(np.where(d > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at)); T["tx"] = pd.DatetimeIndex(m.t[T.x]) + pd.Timedelta(hours=7)
T["pull"] = np.minimum(d * O[i - 1], d * b["C"][i - 1]) < d * E[50][i - 1]                       # the pullback candle itself crossed the 50
assert not (T.OLD & ~T.N50).any()
per = lambda u: [round(u.usd[np.searchsorted(np.array(R.PER[1:-1], "datetime64[ns]"), u.t.to_numpy(), "right") == k].sum() / R.MON[k]) for k in range(4)]
for k in ("OLD", "N50"):
    u = R.book(T, k).sort_values("tx", kind="stable"); pv = lambda h: u.pivot_table(index=u.tx.dt.year, columns=u.tx.dt.month, values="usd", aggfunc=h).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]
    if k == "OLD": assert M == [[x or 0 for x in r] for r in page["months"]]
    o = np.r_[0, u.usd.cumsum()]; dd = np.maximum.accumulate(o) - o; cells = [(x, 2015 + a, q + 1) for a, r in enumerate(M) for q, x in enumerate(r[:12]) if C[a][q]]; Y = [(r[12], 2015 + a) for a, r in enumerate(M)]
    print(k, "n", len(u), "wins %.0f%%" % (100 * (u.usd > 0).mean()), "total", round(u.usd.sum()), "month", round(u.usd.sum() / 141), "per period a month", per(u), "drop", round(dd.max()), "lowest at", u.tx.iloc[max(int(dd.argmax()) - 1, 0)], "best", max(cells), "worst", min(cells), "best yr", max(Y), "worst yr", min(Y), "losing years", sorted(v for v in Y if v[0] < 0), "up", sum(v[0] > 0 for v in cells), "down", sum(v[0] < 0 for v in cells), "none", 141 - len(cells))
x = T[T.N50 & ~T.OLD]
for n, u in (("extra signals", x), ("  pullback candle itself crossed the 50", x[x.pull]), ("  an earlier candle crossed the 50", x[~x.pull]), ("old signals", T[T.OLD])): print(n, len(u), "wins %.0f%%" % (100 * (u.usd > 0).mean()), "$%.0f a trade" % u.usd.mean(), "period averages", [round(u.usd[np.searchsorted(np.array(R.PER[1:-1], "datetime64[ns]"), u.t.to_numpy(), "right") == k].mean()) for k in range(4)])
print(json.dumps([M, C], separators=(",", ":")))
