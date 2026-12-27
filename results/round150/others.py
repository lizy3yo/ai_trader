"""'After a quiet day' for the same 20/50 rule on markets it was not found on. python results/round150/others.py SYM"""
import sys; from pathlib import Path; H = Path(__file__).resolve().parent; s = sys.argv[1]; sys.path.insert(0, str(H.parents[1] / "tools"))
import json, types; import round143 as V, numpy as np, pandas as pd
V.V.FILE = f"data/m1/{s.lower()}_m1.csv"; pt = json.loads((V.V.ROOT / f"data/{s.lower()}_econ.json").read_text()); V.V.json = types.SimpleNamespace(loads=lambda _: pt)   # round 142's loader reads gold unless told otherwise
W = V.U.World(s); m = W.m; print(s, "last price", round(float(m.o[-1]), 5), "minutes", m.n)
ny = pd.DatetimeIndex(m.t) + pd.Timedelta(hours=7); g = pd.DataFrame(dict(d=ny.normalize(), h=m.h, l=m.l)).groupby("d").agg(h=("h", "max"), l=("l", "min"), n=("h", "size")); g = g[g.n > 600]; r = g.h - g.l; q = (r < r.rolling(20).median()).shift(1, fill_value=False)
for tf in ("15m", "30m", "1h"):
    try: T = V.run(W, tf)
    except Exception as e: print(s, tf, "no", repr(e)[:80]); continue
    T = V.book(T, "OLD"); f = q.reindex((pd.DatetimeIndex(T.t) + pd.Timedelta(hours=7)).normalize()).to_numpy() == True; e = lambda v: f"{len(v):4d} trades {100 * (v > 0).mean():3.0f}% ${v.mean() * 750 / 33:6.0f} a trade ${v.sum() * 750 / 33:9,.0f}" if len(v) else "-"; print(f"{s} {tf} {str(T.t.min())[:7]}..{str(T.t.max())[:7]} | after quiet {e(T.r[f])} | after busy {e(T.r[~f])}", flush=True)
