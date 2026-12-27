"""Round 134: which of the 8 / 13 / 21 lines held? python results/round134/lines.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round134 as R


def job(a):
    sym, tf = a
    t, F = R.load((sym, tf, "C", 1)); W = R.U.World(sym); b = W.low(tf); O = W.m.o[b["cut"]]; i = np.searchsorted(b["end"], t.j.to_numpy()); w = np.zeros(len(t), int)
    for d in (1, -1):
        f, e13, e21, c, o = (d * v for v in (b["E"][8], b["E"][13], b["E"][21], b["C"], O)); dn = b["L"] if d > 0 else -b["H"]
        away = np.maximum.accumulate(np.where(np.minimum(o, c) > f, np.arange(b["nb"]), 0))
        for q in np.flatnonzero(t.d.to_numpy() == d):
            s = slice(away[i[q] - 1] + 1, i[q]); w[q] = 21 if (dn[s] <= e21[s]).any() else 13 if (np.minimum(o, c)[s] <= e13[s]).any() else 8
    L = [f"=== {sym} {tf}, 8/13/21 zone, 4h 200 trend"]
    for e in ("5R", "3R", "2R", "HALF 1R"):
        L.append(f"  {e:8s} any line    {R.line(R.book(t, e, np.ones(len(t), bool)), e)}")
        for k in (8, 13, 21): L.append(f"  {e:8s} held at {k:2d}  {R.line(R.book(t, e, w == k), e)}")
    return L


if __name__ == "__main__":
    with Pool(2) as p: L = sum(p.map(job, [("GOLD", "5m"), ("GOLD", "15m"), ("GOLD", "1h"), ("BTCUSD", "15m"), ("ETHUSD", "15m")], chunksize=1), [])
    Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8"); print("\n".join(L))
