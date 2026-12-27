"""Round 136: the 20/50 pullback on the 1m gold chart, and what the spread costs per chart. python results/round136/one_minute.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round136 as Z
E = Z.E
N = 5


def setup():
    E.U.TFS["1m"] = 1; E.PARTS["1m"] = N; full = Z.signals
    E.signals = lambda *a: {k: v for k, v in full(*a).items() if k[1] in ("CLOSE", "GREEN")}


def job(a):
    return E.sims(a)


if __name__ == "__main__":
    J = [("GOLD", "1m", k, sx) for sx in (1, 0) for k in range(N)] + [("GOLD", tf, 0, 1) for tf in ("5m", "15m", "1h")]
    setup()
    with Pool(4, setup) as p: got = p.map(job, J, chunksize=1)
    D = E.gather([g for g in got if g[0][1] == "1m"]); L = []
    for sx in (1, 0):
        t, s = D["GOLD", "1m", sx]
        for chk in (True, False):
            for g in (5, 3):
                for k in ("CLOSE", "GREEN"):
                    b = E.book(t, s["Z", k], g, chk); y = (33 * b[f"r{g}"]).groupby(pd.DatetimeIndex(b.tin).year).sum()
                    L.append(f"1m{'' if sx else ' NO SPREAD'} {'with checks' if chk else 'no checks'} {g}R {k}: {E.show(t, s['Z', k], g, chk)} | {len(b) / 119:.1f} a month, years up {(y > 0).sum()}/10")
    W = E.U.World("GOLD"); m = W.m
    for tf in ("1m", "5m", "15m", "1h"):
        d = pd.concat([g[1] for g in got if g[0][1] == tf and g[0][3] == 1]); d = d[d.chk]; b = W.low(tf); i, j = d.i.to_numpy(), d.j.to_numpy(); at = b["atr"][i]
        dist = np.where(d.d > 0, m.o[j] + m.sp[j] - b["L"][i] + at, b["H"][i] + at - m.o[j]); L.append(f"{tf}: stop middle ${np.median(dist):.2f}, spread {100 * np.median(m.sp[j] / dist):.0f}% of the stop; 2025-26 stop ${np.median(dist[d.tin >= '2025']):.2f}")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
