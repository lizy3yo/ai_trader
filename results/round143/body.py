"""Round 143: entry close past the pullback candle's WICK (old rule) against past its BODY only. python results/round143/body.py"""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np, pandas as pd
bk, last, Z = R.bk, R.last, R.Z
def signals(b, O, d, live):
    f, w, o, c, h = d * b["E"][20], d * b["E"][50], d * O, d * b["C"], (b["H"] if d > 0 else -b["L"])
    n, bot, up = np.arange(b["nb"]), np.minimum(o, c), f > w; x, off = last(Z.T.S.X.crosses(up) & b["ok"]), last(~up)
    away, part = last(up & (bot > f)), last(bot < w)
    base = live & (x >= 0) & (off <= x) & (n - 1 > x) & (bk(away, 2) >= x) & (part <= x) & bk(bot <= f) & bk(c < o) & (c > o)
    return {"OLD": base & (c > bk(h)), "BODY": base & (c > bk(o)), "ANYGREEN": base}
R.signals = signals; W = R.U.World("GOLD"); m, b = W.m, W.low("15m"); page = json.loads((H.parent / "round142/page.json").read_text()); out = {}
for tf in ("15m", "10m", "20m", "30m"):
    T = R.run(W, tf)
    for k in ("OLD", "BODY", "ANYGREEN"): print(tf, int(T[k].sum()), "signals", R.line(k, R.book(T, k)))
    if tf != "15m": continue
    e = T[T.BODY & ~T.OLD]; print("past the body but not the wick:", len(e), "signals, wins %.0f%%, $%.1f a trade at 33" % (100 * (e.r > 0).mean(), e.r.mean()))
    e = T[T.ANYGREEN & ~T.BODY]; print("not even past the body:", len(e), "signals, wins %.0f%%, $%.1f a trade at 33" % (100 * (e.r > 0).mean(), e.r.mean()))
    i, j, d = T.i.to_numpy(), T.j.to_numpy(), T.d.to_numpy(); px = m.o[j] + np.where(d > 0, m.sp[j], 0); at = b["atr"][i]
    T["usd"] = 750 * (T.r / 33 - .07 / np.maximum(np.where(d > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at)); T["tx"] = pd.DatetimeIndex(m.t[T.x]) + pd.Timedelta(hours=7)
    for k in ("OLD", "BODY"):
        u = R.book(T, k).sort_values("tx", kind="stable"); pv = lambda h: u.pivot_table(index=u.tx.dt.year, columns=u.tx.dt.month, values="usd", aggfunc=h).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
        M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]
        if k == "OLD": assert M == [[x or 0 for x in r] for r in page["months"]]
        o = np.r_[0, u.usd.cumsum()]; cells = [(x, 2015 + a, q + 1) for a, r in enumerate(M) for q, x in enumerate(r[:12]) if C[a][q]]; Y = [(r[12], 2015 + a) for a, r in enumerate(M)]
        print(k, "at 750: n", len(u), "wins %.0f%%" % (100 * (u.usd > 0).mean()), "total", round(u.usd.sum()), "month", round(u.usd.sum() / 141), "drop", round((np.maximum.accumulate(o) - o).max()), "best", max(cells), "worst", min(cells), "best yr", max(Y), "worst yr", min(Y), "losing years", sum(v[0] < 0 for v in Y)); out[k] = [M, C]
print(json.dumps(out["BODY"], separators=(",", ":")))
