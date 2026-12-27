"""Round 136: 0.01 lot months for the shorter window (closes 03:00 to before 10:00 New York = 4pm-10:45pm Manila). python results/round136/early.py"""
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
    t, S = D["GOLD", "15m", 1]; W = E.U.World("GOLD"); m, b = W.m, W.low("15m"); P = pd.period_range("2017-01", "2026-12", freq="M"); now = m.c[-1]; hr = pd.DatetimeIndex(t.tin).hour; full, out, scale = t.chk.copy(), {}, None
    for name, end in (("long", 12), ("short", 10)):
        t["chk"] = full & (hr < end); print(name, E.show(t, S["Z", "CLOSE"], 5, True)); d = E.book(t, S["Z", "CLOSE"], 5, True).sort_values("j")
        i, s, j, r = d.i.to_numpy(), d.d.to_numpy(), d.j.to_numpy(), d.r5.to_numpy(); px = m.o[j] + np.where(s > 0, m.sp[j], 0); at = b["atr"][i]; tin = pd.DatetimeIndex(d.tin); rec = tin >= "2025-11-01"
        dist = np.maximum(np.where(s > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at); q = dist / px
        scale = scale or np.median(q[rec]) / np.median(q); mon = (pd.DatetimeIndex(m.t[d.x5.to_numpy()]) + pd.Timedelta(hours=7)).to_period("M")      # same stop scaling for both windows
        for kind, w, price in (("today", q * now * scale, np.full(len(q), now)), ("real", dist, px)):
            u = pd.Series(r * w, index=mon); M = u.groupby(level=0).sum().reindex(P); y = u.groupby(u.index.year).sum(); o = np.r_[0, u.cumsum()]
            print(f"  {kind}: total {u.sum():.0f}, avg {u.sum() / 119:.1f}, best {M.idxmax()} {M.max():.0f}, worst {M.idxmin()} {M.min():.0f}, up {(M > 0).sum()} down {(M < 0).sum()} none {M.isna().sum() - 1}, drop {(np.maximum.accumulate(o) - o).max():.0f}, years {y.round().astype(int).to_dict()}")
            for a0 in (100, 300): v = {yy: run(a0, (r * w)[tin.year == yy], w[tin.year == yy], price[tin.year == yy]) for yy in range(2017, 2027)}; print(f"    ${a0} each January 1:100: stuck in {[k for k, z in v.items() if z[2]]}, lowest {min(z[1] for z in v.values()):.0f}")
            out[name + " " + kind] = dict(m=[[None if pd.isna(v) else round(v) for v in M.to_numpy()[k:k + 12]] for k in range(0, 120, 12)], y=[round(v) for v in y])
    print(json.dumps({k: v for k, v in out.items() if k.startswith("short")}, separators=(",", ":")))
