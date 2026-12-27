"""Round 135: fast 8-13 x slow 50-144 pullback on 1h, three markets. python results/round135/slow.py"""
import pickle, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round135 as E
SL = [(f, s) for f in (8, 9, 10, 13) for s in (50, 89, 100, 144)]


def one(sym):
    E.SETS = SL; E.PARTS = {"1h": 1}
    t, S = E.gather([E.sims((sym, "1h", 0, 1))])[sym, "1h", 1]; m = E.U.World(sym).m; out = {}
    for s in SL: d = E.book(t, S[s, "PULL"], 5, False); out[s] = d.assign(tout=m.t[d.x5.to_numpy()], sym=sym)
    m, _, pool, _ = E.Q.entries(("Y", sym, "1h")); pool = [p for p in pool if E.R.PD[0] <= m.t[p[0]] < E.R.PD[3]]; rng = np.random.default_rng(9)
    r = np.array([E.Q.trade(m, *pool[k][:5], 5, ("", 5, None))[0] for k in rng.choice(len(pool), min(6000, len(pool)), False)])
    return sym, out, r


def line(d): return E.R.line(d.rename(columns={"r5": "R"}).sort_values("tout"), "R")


if __name__ == "__main__":
    with Pool(3) as p: got = {s: (o, r) for s, o, r in p.map(one, ("GOLD", "BTCUSD", "ETHUSD"))}
    L, rng = [], np.random.default_rng(1)
    for sym, (o, r) in got.items():
        L.append(f"=== {sym}: random entries with the 4h trend, 5R: ${33 * r.mean():.1f} a trade, wins {100 * (r > 0).mean():.0f}%")
        for s in SL: d = o[s]; L.append(f"  {E.nm(s):7s} {line(d)} | random as good {100 * (rng.choice(r, (4000, len(d))).mean(1) >= d.r5.mean()).mean():.1f}%")
    brk = pickle.load(open(E.Q.OUT / "trades.pkl", "rb")); b = pd.concat([brk[k][0]["BASE"] for k in brk if k[0] == "B"]); P = pd.period_range("2017-01", "2026-11", freq="M")
    mon = lambda t, r: (33 * pd.Series(np.asarray(r), index=pd.DatetimeIndex(t).to_period("M"))).groupby(level=0).sum().reindex(P, fill_value=0); B = mon(b.tout, b.R)
    dd = lambda q: (lambda c: (np.maximum.accumulate(c) - c).max())(np.r_[0, 33 * q.sort_values("tout").R.cumsum()])
    L.append("=== the three markets together ($33 on each trade)")
    for s in SL:
        d = pd.concat([got[k][0][s] for k in got]); M = mon(d.tout, d.r5); a = pd.concat([d.rename(columns={"r5": "R"})[["tout", "R"]], b[["tout", "R"]]])
        L.append(f"  {E.nm(s):7s} {line(d)} | months like the breakout's {np.corrcoef(M, B)[0, 1]:.2f}, with the breakout ${(M + B).mean():.0f} a month, worst drop ${dd(a):,.0f} (breakout alone ${B.mean():.0f}, ${dd(b):,.0f})")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
