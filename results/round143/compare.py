"""Round 143: old rule against the user's rule, per year and month, $33 a trade. python results/round143/compare.py"""
import sys, pickle
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np, pandas as pd
T = pickle.load(open(H / "trades.pkl", "rb"))["15m"]; mi = pd.period_range("2015-03", "2026-11", freq="M"); Y = {}
for k in ("OLD", "A20", "A"):
    q = R.book(T, k); p = pd.DatetimeIndex(q.t).to_period("M"); g = q.r.groupby(p).sum().reindex(mi, fill_value=0.0); cnt = q.r.groupby(p).size().reindex(mi, fill_value=0)
    assert abs(g.sum() - q.r.sum()) < 1e-6
    r = q.r.to_numpy(); o = np.r_[0, r.cumsum()]; dd = (np.maximum.accumulate(o) - o).max(); run = best = 0
    for v in r:
        run = run + 1 if v < 0 else 0; best = max(best, run)
    print(f"{k}: trades {len(q)} wins {(r>0).sum()} ({100*(r>0).mean():.1f}%) avg {r.mean():.1f} avg win {r[r>0].mean():.0f} avg loss {r[r<0].mean():.0f} total {r.sum():.0f} month {r.sum()/141:.1f} drop {dd:.0f} losses in a row {best} | best month {g.idxmax()} {g.max():.0f} worst {g.idxmin()} {g.min():.0f} | months up {(g>0).sum()} down {(g<0).sum()} none {(cnt==0).sum()} of {len(mi)}")
    yr = pd.DatetimeIndex(q.t).year; Y[k] = q.r.groupby(yr).agg(["size", "sum", lambda v: 100 * (v > 0).mean()]).reindex(range(2015, 2027), fill_value=0)
D = pd.concat(Y, axis=1).round(0).astype(int); print(D.to_string(header=False))
