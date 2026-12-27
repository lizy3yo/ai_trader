"""Round 136: every month of the gold 15m 20/50 with a close beyond the last candle as entry. python results/round136/months.py"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round136 as Z
E = Z.E

if __name__ == "__main__":
    with Pool(2) as p: D = E.gather(p.map(Z.job, [("GOLD", "15m", k, 1) for k in range(2)]))
    t, S = D["GOLD", "15m", 1]; W = E.U.World("GOLD"); m, b = W.m, W.low("15m"); P = pd.period_range("2017-01", "2026-12", freq="M"); out = {}
    for kind in ("BOTH", "CLOSE"):
        d = E.book(t, S["Z", kind], 5, True); i, s, j = d.i.to_numpy(), d.d.to_numpy(), d.j.to_numpy()
        px, at = m.o[j] + np.where(s > 0, m.sp[j], 0), b["atr"][i]; dist = np.maximum(np.where(s > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at)
        mon = (pd.DatetimeIndex(m.t[d.x5.to_numpy()]) + pd.Timedelta(hours=7)).to_period("M")
        for usd, r in ((33, d.r5.to_numpy()), (750, d.r5.to_numpy() - .07 / dist)):
            u = pd.Series(usd * r, index=mon); g = u.groupby(level=0); M = g.sum().reindex(P); y = u.groupby(u.index.year).sum(); o = np.r_[0, u.cumsum()]; n = g.size()
            print(f"{kind} ${usd}: {len(d)} trades, total {u.sum():.0f}, avg {u.sum() / 119:.1f}, best {M.idxmax()} {M.max():.0f} ({n[M.idxmax()]} trades), worst {M.idxmin()} {M.min():.0f} ({n[M.idxmin()]} trades), up {(M > 0).sum()} down {(M < 0).sum()} none {M.isna().sum() - 1}, drop {(np.maximum.accumulate(o) - o).max():.0f}, avg up {M[M > 0].mean():.0f} avg down {M[M < 0].mean():.0f}, years {y.round().astype(int).to_dict()}, trades {u.groupby(u.index.year).size().to_dict()}")
            if kind == "CLOSE": out[str(usd)] = dict(m=[[None if pd.isna(v) else round(v) for v in M.to_numpy()[k:k + 12]] for k in range(0, 120, 12)], y=[round(v) for v in y])
    print(json.dumps(out, separators=(",", ":")))
