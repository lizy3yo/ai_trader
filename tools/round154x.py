"""Round 154: the 20/50 cross candidate, all neighbours. python tools/round154x.py SYM -> results/round154/x_<SYM>.pkl"""
import pickle
import sys
from pathlib import Path

SYM = sys.argv[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["x", SYM]
import numpy as np
import pandas as pd
import round153 as Z  # noqa: E402

U, Q = Z.U, Z.Q
W = U.World(SYM)
m, B4 = W.m, W.B4
ny = pd.DatetimeIndex(m.t)
PAIRS = ((8, 21), (9, 21), (10, 30), (12, 26), (13, 34), (15, 40), (15, 50), (18, 45), (20, 40), (20, 45), (20, 50), (20, 55), (20, 60), (21, 55), (25, 50), (25, 60), (30, 60), (34, 89), (50, 100), (50, 200)) if SYM == "GOLD" else ((20, 50),)
rows = []
for mins in ((30, 45, 60, 90, 120) if SYM == "GOLD" else (30, 60, 120)):
    b = U.bars(m, mins, mins // 3)
    C, end = b["C"], b["end"]
    n, pc = len(C), np.r_[np.nan, C[:-1]]
    at = Z.S(np.fmax(b["H"], pc) - np.fmin(b["L"], pc)).rolling(14).mean().to_numpy()
    k4 = np.searchsorted(B4["end"], end, "right") - 1
    ok = (np.arange(n) > 400) & (end < m.n - 1) & (k4 > 260)
    e = {q: Z.ema(C, q) for q in {x for p in PAIRS for x in p}}
    t200, t2050 = np.sign(B4["C"] - B4["E"][200])[k4], np.sign(B4["E"][20] - B4["E"][50])[k4]
    pool = mins == 60                                                                    # every 1h candle of gold: random entries
    for p in PAIRS + (((0, 0),) if pool else ()):
        up = np.ones(n, bool) if p == (0, 0) else e[p[0]] > e[p[1]]
        for d in (1, -1):
            sig = ok & (t200 == d) & (t2050 == d) if p == (0, 0) else ok & ((up & ~Z.R.bk(up)) if d > 0 else (~up & Z.R.bk(up)))
            for i in np.flatnonzero(sig):
                j = int(end[i])
                hr = int(ny[j].hour)
                if 11 <= hr < 17:
                    continue
                px = m.o[j] + (m.sp[j] if d > 0 else 0)
                cap = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1)
                r = dict(tf=mins, pair=f"{p[0]}/{p[1]}", d=d, j=j, hr=hr, y=int(ny[j].year), t=m.t[j], at=at[i], sp=m.sp[j], px=px, t200=t200[i] == d, t2050=t2050[i] == d)
                for s in ((3,) if p == (0, 0) else (2, 2.5, 3, 3.5, 4)):
                    for g in ((1.5, 2) if p == (0, 0) else (1, 1.25, 1.5, 1.75, 2, 2.5, 3)):
                        r[f"r{s} {g}"], r[f"x{s} {g}"] = Q.trade(m, j, px, d, s * at[i], cap, g, ("", None, None))
                rows.append(r)
pickle.dump(pd.DataFrame(rows).sort_values("j", kind="stable").reset_index(drop=True), open(Z.V.ROOT / f"results/round154/x_{SYM}.pkl", "wb"))
print(SYM, len(rows))
