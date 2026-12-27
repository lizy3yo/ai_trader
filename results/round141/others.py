"""Round 141: which gold versions that make money in every period also make money on other markets (5m), and the 8/13 pullback with its neighbours. python results/round141/others.py"""
import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools")); import round141 as Z
R = {s: pickle.load(open(H / f"{s}_5m.pkl", "rb"))[0] for s in ("GOLD", "BTCUSD", "US100Cash", "EURUSD")}; L = []; av = lambda a: 33 * a[:, 1].sum() / max(a[:, 0].sum(), 1); good = lambda a: a[:, 0].min() >= 15 and a[:, 0].sum() >= 100 and a[:, 1].min() > 0
ok = [k for k, a in R["GOLD"].items() if k[3] == "FLIP" or not isinstance(k[3], str) if good(a)]; L.append(f"gold 5m: {len(ok)} versions make money in every period")
for s in ("BTCUSD", "US100Cash", "EURUSD"):
    a = [av(R[s][k]) > 0 for k in ok]; e = [good(R[s][k]) for k in ok]; L.append(f"  of those on {s}: {sum(a)} make money in total, {sum(e)} in every period"); L += ["     every period: " + ", ".join(f"{k[0]} {k[1][0]}/{k[1][1]} {Z.GRP[k[2]]} {k[3]}" for k, v in zip(ok, e) if v)[:400]]
for q in ((5, 13), (8, 10), (8, 13), (8, 15), (10, 13), (10, 15), (13, 15), (8, 20), (8, 21)): L.append(f"PULL {q[0]}/{q[1]} CHECKS 5m, $ a trade 3R | 5R: " + " ; ".join(f"{s} {int(R[s]['PULL', q, 2, 3][:, 0].sum())} {av(R[s]['PULL', q, 2, 3]):5.1f} | {av(R[s]['PULL', q, 2, 5]):5.1f}" for s in R))
m, b = Z.setup("GOLD", 5); r_ = []                                     # 8/13 with one trade at a time
for d in (1, -1):
    i = Z.pull(b, Z.ema(b["C"], 8), Z.ema(b["C"], 13), d); i = i[b["grp"][d][2][i]]; px, dist = b["side"][d]; r, x = Z.outcomes(m, b["j"][i], d, px[i], dist[i]); r_.append(pd.DataFrame(dict(j=b["j"][i], t=b["t"][i], r3=r[2], x3=x[2], r5=r[3], x5=x[3])))
t = pd.concat(r_).sort_values("j")
for g in (3, 5):
    busy, k = -1, []
    for n, (j, x) in enumerate(zip(t.j, t[f"x{g}"])):
        if j > busy: k.append(n); busy = x
    u = t.iloc[k]; r = 33 * u[f"r{g}"].to_numpy(); o = np.r_[0, np.cumsum(r)]; y = pd.Series(r).groupby(pd.DatetimeIndex(u.t).year).sum(); L.append(f"8/13 pullback gold 5m {g}R, one at a time: {len(r)} trades, wins {100 * (r > 0).mean():.0f}%, ${r.sum() / 119:.1f} a month, drop ${(np.maximum.accumulate(o) - o).max():.0f}, years up {(y > 0).sum()}/10 {y.round().astype(int).tolist()}")
print("\n".join(L)); (H / "others.txt").write_text("\n".join(L), encoding="utf-8")
