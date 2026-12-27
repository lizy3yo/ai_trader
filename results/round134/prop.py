"""Round 134: the gold 15m candidate on a GFT 2 Step $100K, and its months. python results/round134/prop.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round134 as R
X = R.T.X; Y = X.R; G0 = Y.G0


def rows():
    """The trades with their hourly open result, as in round 130."""
    R.EX = [("5R", 5, None)]; t, F = R.load(("GOLD", "15m", "A", 1)); d = R.book(t, "5R", (F["4h 20 over 50"] & F["London or NY"]).to_numpy())
    W = R.U.World("GOLD"); m = W.m; b = W.low("15m"); hour = (pd.DatetimeIndex(m.t) + pd.Timedelta(hours=7)).floor("h").to_numpy(); out = []
    for j, x, s, r in zip(d.j, d["x 5R"], d.d, d["5R"]):
        i = int(np.searchsorted(b["end"], j)); at = b["atr"][i]; px = m.o[j] + (m.sp[j] if s > 0 else 0); dist = max((px - (b["L"][i] - at)) if s > 0 else (b["H"][i] + at - px), .5 * at)
        h0, h1 = (int(np.clip(G0.searchsorted(pd.Timestamp(hour[k])), 0, len(G0) - 1)) for k in (j, x)); v = w = np.zeros(h1 - h0)
        if h1 > h0:
            q = np.clip(G0.searchsorted(pd.DatetimeIndex(hour[j:x])), h0, h1) - h0
            g = pd.DataFrame({"g": q, "c": (m.c[j:x] - px) * s / dist, "x": ((m.l[j:x] - px) if s > 0 else (px - m.h[j:x])) / dist}).groupby("g").agg(c=("c", "last"), x=("x", "min")).reindex(range(h1 - h0))
            v = g.c.ffill().fillna(0).to_numpy(); w = np.maximum(np.where(g.x.isna(), v, g.x), -1.2)
        out.append((0, h0, h1, v, w, float(r) - .07 / dist, "GOLD"))
    return sorted(out, key=lambda z: z[1])


if __name__ == "__main__":
    z = rows(); d = pd.DataFrame([(G0[q[2]], q[5]) for q in z], columns=["t", "R"]).sort_values("t"); L = []
    P = pd.period_range("2017-01", "2026-11", freq="M"); g = d.groupby(d.t.dt.to_period("M")).R; n = g.size().reindex(P, fill_value=0); w = g.apply(lambda v: (v > 0).sum()).reindex(P, fill_value=0); M = g.sum().reindex(P, fill_value=0)
    for usd in (500, 750, 900):
        m = usd * M; o = np.r_[0, usd * d.R.cumsum()]; y = m.groupby(m.index.year).sum(); f = lambda s: ", ".join(f"{p} {v:,.0f} ({n[p]} trades, {w[p]} won)" for p, v in s.items())
        L += [f"${usd} a trade: {len(d)} trades, total {m.sum():,.0f}, average month {m.mean():,.0f}, up {(m > 0).sum()} down {(m < 0).sum()} no trade {(n == 0).sum()}, worst drop {(np.maximum.accumulate(o) - o).max():,.0f}", f"   best {f(m.nlargest(3))} | worst {f(m.nsmallest(3))}", f"   years {', '.join(f'{a} {v:,.0f}' for a, v in y.items())}"]
    C = [(k, .0025) for k in (.005, .0075, .009)]; S = [s for s in Y.START if s + 730 <= Y.ND]
    with Pool(5, Y.init, (z,)) as p: r = pd.DataFrame(p.map(X.whole, [(s, c) for s in S for c in C], chunksize=30), columns="s c res mo paid how f fh".split())
    r["e"] = np.where(r.s >= 2191, "2023-24", "2017-22")
    for (c, e), v in r.groupby(["c", "e"]):
        L.append(f"$100K 2 Step, ${c[0] * 1e5:.0f} a trade, starts {e}: passed {100 * (v.res == 'pass').mean():.0f}%, failed {100 * v.res.str.startswith('fail').mean():.0f}%, {v.mo[v.res == 'pass'].median():.1f} months | funded ${v.f.mean():,.0f} a month to the trader, account lost {100 * (v.fh != 'alive').mean():.0f}% | paid in the first 24 months ${v.paid.mean():,.0f}")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
