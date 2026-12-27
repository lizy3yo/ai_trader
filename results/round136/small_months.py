"""Round 136: every month at a fixed 0.01 lot, at the real prices of the time and at today's stop sizes. python results/round136/small_months.py"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "tools"), str(Path(__file__).resolve().parent)]
import round136 as Z
from small import run
E = Z.E

if __name__ == "__main__":
    with Pool(2) as p: D = E.gather(p.map(Z.job, [("GOLD", "15m", k, 1) for k in range(2)]))
    t, S = D["GOLD", "15m", 1]; W = E.U.World("GOLD"); m, b = W.m, W.low("15m"); d = E.book(t, S["Z", "CLOSE"], 5, True).sort_values("j")
    i, s, j, r = d.i.to_numpy(), d.d.to_numpy(), d.j.to_numpy(), d.r5.to_numpy(); px = m.o[j] + np.where(s > 0, m.sp[j], 0); at = b["atr"][i]
    dist = np.maximum(np.where(s > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at); tin = pd.DatetimeIndex(d.tin); now = m.c[-1]; rec = tin >= "2025-11-01"
    f = dist / px * now * np.median(dist[rec] / px[rec]) / np.median(dist / px); P = pd.period_range("2017-01", "2026-12", freq="M"); mon = (pd.DatetimeIndex(m.t[d.x5.to_numpy()]) + pd.Timedelta(hours=7)).to_period("M"); out = {}
    for name, q, price in (("real", dist, px), ("today", f, np.full(len(f), now))):
        u = pd.Series(r * q, index=mon); M = u.groupby(level=0).sum().reindex(P); y = u.groupby(u.index.year).sum(); n = u.groupby(level=0).size(); o = np.r_[0, u.cumsum()]
        print(f"{name}: total {u.sum():.0f}, avg {u.sum() / 119:.1f}, best {M.idxmax()} {M.max():.0f} ({n[M.idxmax()]} trades), worst {M.idxmin()} {M.min():.0f} ({n[M.idxmin()]} trades), up {(M > 0).sum()} down {(M < 0).sum()} none {M.isna().sum() - 1}, drop {(np.maximum.accumulate(o) - o).max():.0f}, avg up {M[M > 0].mean():.1f} down {M[M < 0].mean():.1f}, years {y.round().astype(int).to_dict()}")
        for a0 in (100, 300): print(f"  ${a0} started each January, 1:100, one year:", {yy: (round(v[0]), round(v[1]), "OUT" if v[2] else "ok") for yy in range(2017, 2027) for v in [run(a0, (r * q)[tin.year == yy], q[tin.year == yy], price[tin.year == yy])]})
        out[name] = dict(m=[[None if pd.isna(v) else round(v) for v in M.to_numpy()[k:k + 12]] for k in range(0, 120, 12)], y=[round(v) for v in y])
    print(json.dumps(out, separators=(",", ":")))
