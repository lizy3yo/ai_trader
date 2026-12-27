"""Round 136: which entry candle for the user's 20/50 pullback. Plan: results/ROUND136_PLAN.md"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round135 as E  # noqa: E402
S = E.T.S
KIND = ["GREEN", "LINE", "CLOSE", "ENG", "BOTH"]


def signals(b, O, on, d):
    f, w, o, c = d * b["E"][20], d * b["E"][50], d * O, d * b["C"]
    h, n = b["H"] if d > 0 else -b["L"], np.arange(b["nb"])
    p, last = lambda v: np.r_[v[0], v[:-1]], lambda v: np.maximum.accumulate(np.where(v, n, -1))
    bot, up = np.minimum(o, c), f > w
    x, dead, away = last(S.X.crosses(up) & b["ok"]), last(~up | (bot < w)), last(bot > f)
    base = (x >= 0) & (dead <= x) & (n - 1 > x) & (p(p(away)) >= x) & (p(bot) <= p(f)) & (p(c) < p(o)) & (c > o) & b["ok"] & (n < b["nb"] - 1) & on
    eng, cl = (c >= p(o)) & (o <= p(c) + S.GAP * b["atr"]), c > p(h)
    return {("Z", k): np.flatnonzero(base & v) for k, v in zip(KIND, (True, c > f, cl, eng, eng & cl))}


def job(a):
    E.signals = signals
    return E.sims(a)


if __name__ == "__main__":
    jobs = [("GOLD", "5m", k, 1) for k in range(6)] + [("GOLD", "15m", k, 1) for k in range(2)] + [("GOLD", "1h", 0, 1)] + [(s, "15m", k, 1) for s in ("BTCUSD", "ETHUSD") for k in range(2)]
    with Pool(5) as p:
        D = E.gather(p.map(job, jobs, chunksize=1))
    L = []
    for (sym, tf, _), (t, s) in sorted(D.items(), key=lambda q: (q[0][0] != "GOLD", q[0][1] != "15m", q[0])):
        for chk in (True, False):
            for g in (5, 3) if sym == "GOLD" else (5,):
                L.append(f"=== {sym} {tf} {'with the two checks' if chk else 'no checks'} {g}R")
                for k in KIND:
                    b = E.book(t, s["Z", k], g, chk)
                    y = (33 * b[f"r{g}"]).groupby(pd.DatetimeIndex(b.tin).year).sum()
                    L.append(f"  {k:5s} {E.show(t, s['Z', k], g, chk)} | years up {(y > 0).sum()}/10 | {' '.join(f'{v:.0f}' for v in y)}")
    # what the strict candle throws away on 15m
    t, s = D["GOLD", "15m", 1]
    for k in KIND[:4]:
        q = np.setdiff1d(s["Z", k], s["Z", "BOTH"])
        r = t.iloc[q][t.chk.to_numpy()[q]].r5
        L.append(f"15m signals with checks that are {k} but not BOTH: {len(r)}, wins {100 * (r > 0).mean():.0f}%, ${33 * r.mean():.1f} a trade")
    (Path(E.Q.B.ROOT) / "results/round136/results.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
