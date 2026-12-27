"""Round 143: the old rule's 182 trades sorted by where the pullback candle landed (they add up to the page's table). python results/round143/variants.py"""
import json, sys, pickle
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np, pandas as pd
W = R.U.World("GOLD"); m, b = W.m, W.low("15m"); O, E = m.o[b["cut"]], b["E"]; page = json.loads((H.parent / "round142/page.json").read_text())
q = R.book(pickle.load(open(H / "trades.pkl", "rb"))["15m"], "OLD").copy(); i, j, d = q.i.to_numpy(), q.j.to_numpy(), q.d.to_numpy(); g = i - 1
px, at = m.o[j] + np.where(d > 0, m.sp[j], 0), b["atr"][i]; dist = np.maximum(np.where(d > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at)
q["usd"] = 750 * (q.r / 33 - .07 / dist); q["tx"] = pd.DatetimeIndex(m.t[q.x]) + pd.Timedelta(hours=7)
f, w, o, c = d * E[20][g], d * E[50][g], d * O[g], d * b["C"][g]; lo = np.where(d > 0, b["L"][g], -b["H"][g]); top, bot = np.maximum(o, c), np.minimum(o, c)
deep = lo <= w; q["v"] = np.where(deep, "wick50", np.where(top >= f, "cross20", "between")); q["top"], q["bot"], q["f"], q["w"], q["lo"] = top, bot, f, w, lo
assert (bot >= w).all() and (bot <= f).all(); out = {}
for v in ("all", "cross20", "between", "wick50"):
    u = q if v == "all" else q[q.v == v]; pv = lambda h: u.pivot_table(index=u.tx.dt.year, columns=u.tx.dt.month, values="usd", aggfunc=h).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]
    if v == "all": assert [[x or 0 for x in r] for r in page["count"]] == C and [[x or 0 for x in r] for r in page["months"]] == M
    out[v] = [M, C]; p = np.searchsorted(np.array(R.PER[1:-1], "datetime64[ns]"), u.t.to_numpy(), "right"); cells = [(x, 2015 + a, k + 1) for a, r in enumerate(M) for k, x in enumerate(r[:12]) if C[a][k]]; Y = [(r[12], 2015 + a) for a, r in enumerate(M)]
    print(v, "n", len(u), "wins", int((u.usd > 0).sum()), "%.0f%%" % (100 * (u.usd > 0).mean()), "total", round(u.usd.sum()), "avg", round(u.usd.mean()), "periods", [round(u.usd[p == k].sum()) for k in range(4)], "buys", (u.d > 0).sum(), "best", max(cells), "worst", min(cells), "best yr", max(Y), "worst yr", min(Y))
none = lambda M, C: [[x if n else None for x, n in zip(a, k)] for a, k in zip(M, C)]  # noqa: E731
save = {v: dict(months=none(M, C), count=none(C, C), n=int(C and sum(r[12] for r in C)), wins=round(100 * float((q.usd[(q.v == v) | (v == "all")] > 0).mean())), total=sum(r[12] for r in M), avg=round(float(q.usd[(q.v == v) | (v == "all")].mean()))) for v, (M, C) in out.items()}
assert sum(save[v]["n"] for v in ("cross20", "between", "wick50")) == save["all"]["n"] == len(q)
q[["i", "d", "v", "usd"]].to_pickle(H / "variants.pkl"); (H / "variants.json").write_text(json.dumps(save), encoding="utf-8")
print(json.dumps(out, separators=(",", ":")))
for v in ("cross20", "between", "wick50"):
    for s in (1, -1):
        z = q[(q.v == v) & (q.d == s)]; a = np.abs(b["atr"][z.i.to_numpy()]); clear = {"cross20": np.minimum(z.top - z.f, z.f - z.bot), "between": np.minimum(z.f - z.top, z.bot - z.w), "wick50": np.minimum(z.w - z.lo, z.bot - z.w)}[v] / a
        z = z.assign(clear=clear, body=(z.top - z.bot) / a); z = z[z.body > .2].nlargest(3, "clear"); print("##", v, s)
        for _, t in z.iterrows():
            k = int(t.i); print(str(pd.Timestamp(t.t).tz_localize("America/New_York").tz_convert("Asia/Manila"))[:16], "usd", round(t.usd), "clear %.2f" % t.clear); print(json.dumps([[round(float(x[n]), 1) for x in (O, b["H"], b["L"], b["C"], E[20], E[50])] for n in range(k - 10, k + 1)], separators=(",", ":")))
