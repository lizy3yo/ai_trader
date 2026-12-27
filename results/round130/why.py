"""Round 130: why small charts do worse: the same trades with and without the spread, and the spread as a share of the stop."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round130 as X
F, U, S = X.F, X.U, X.S
def job(sym):
    W = U.World(sym); m, B, out = W.m, W.B4, []; up = np.sign(B["C"] - B["E"][200])
    for tf in ("5m", "15m", "30m", "1h"):
        b = W.low(tf); O, k4, sig = m.o[b["cut"]], b["k4"], []
        for d in (1, -1):
            bad = up != d; nx = np.r_[F.next_true(bad), B["nb"]]; y = S.signals(b, O, (20, 50), d)[0]
            sig += [(int(i), d, int(np.r_[B["end"], m.n - 1][nx[min(k4[i] + 1, B["nb"])]])) for i in y[(b["ok"] & ~bad[k4])[y]]]
        r, free = [], -1
        for i, d, lim in sorted(sig):
            j = int(b["end"][i])
            if j <= free or j >= m.n - 1: continue
            at = b["atr"][i]; q = []
            for mult in (1.0, 0.0):
                px = m.o[j] + (m.sp[j] * mult if d > 0 else 0); dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
                e = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1, max(lim, j + 1)); v, x = F.sim(m, j, px, d, px - d * dist, e, 5 if sym == "GOLD" else None, mult, False); q.append(v)
                if mult: free, share = x, m.sp[j] / dist
            if m.t[j] >= np.datetime64("2017-01-01"): r.append((q[0], q[1], share, dist))
        a = np.array(r); out.append(f"{sym} {tf}: {len(a)} trades, average result per $750 risked: with spread ${750 * a[:, 0].mean():+.0f}, without ${750 * a[:, 1].mean():+.0f} | middle stop {np.median(a[:, 3]):.2f}, spread {100 * np.median(a[:, 2]):.1f}% of the stop")
    return out
if __name__ == "__main__":
    with Pool(3) as p: L = sum(p.map(job, ["GOLD", "BTCUSD", "ETHUSD"], chunksize=1), [])
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
