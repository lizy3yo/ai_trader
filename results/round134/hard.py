"""Round 134: harder check of the three finalists. python results/round134/hard.py"""
import itertools, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round134 as R
LN = "London or NY"
FIN = {"F1": ("A", "5R", ["4h 20 over 50", LN]), "F2": ("C", "5R", ["first pullback", "strong candle"]), "F3": ("A", "3R", ["Fibonacci 38-62%", LN])}
BASE_EX = list(R.EX)


def family(a):
    sy, seed = a
    R.EX = BASE_EX; t, F = R.load(("GOLD", "15m", sy, 1)); X = F.to_numpy(); names = list(F)
    C = [(k,) for k in range(len(names))] + list(itertools.combinations(range(len(names)), 2)); M = np.stack([X[:, c].all(1) for c in C], 1).astype(np.float32)
    per = np.searchsorted(R.PD, t.tin.to_numpy(), "right") - 1; N = np.stack([M[per == p].sum(0) for p in range(3)]); ok = (N.sum(0) >= 60) & (N >= 15).all(0); n = np.maximum(N.sum(0), 1)
    Z = np.stack([33 * t[e[0]].to_numpy(np.float32) for e in R.EX], 1)
    def best(z):
        S = np.stack([z[per == p].T @ M[per == p] for p in range(3)]); m = S.sum(0) / n; tv = m / np.sqrt(np.maximum((z ** 2).T @ M / n - m ** 2, 1e-9) / n)
        return np.where(ok & (S > 0).all(0), tv, -9)
    real = best(Z); rng = np.random.default_rng(seed); mx = []
    for _ in range(500):
        q = Z.copy()
        for p in range(3): k = np.flatnonzero(per == p); q[k] = Z[rng.permutation(k)]
        mx.append(best(q).max())
    out = {}
    for f, (s, e, nm) in FIN.items():
        if s == sy: out[f] = float(real[[x[0] for x in R.EX].index(e), C.index(tuple(sorted(names.index(v) for v in nm)))])
    return sy, out, mx


def near(f):
    sy, e, nm = FIN[f]; L = []
    R.EX = [(f"{k}R", k, None) for k in (2, 3, 4, 5, 6, 8)] + [("no target", 999, None)]
    t, F = R.load(("GOLD", "15m", sy, 1)); K = F[nm].all(axis=1).to_numpy(); hr = pd.DatetimeIndex(t.tin).hour + pd.DatetimeIndex(t.tin).minute / 60
    for x in R.EX: L.append(f"  target {x[0]:9s} {R.line(R.book(t, x[0], K), x[0])}")
    if LN in nm:
        o = F[[v for v in nm if v != LN]].all(axis=1).to_numpy()
        for a, b in ((2, 11), (4, 13), (3, 10), (3, 8), (8, 12), (7, 12), (2, 14), (12, 24), (0, 3)): L.append(f"  hours {a:2d}-{b:2d} New York {R.line(R.book(t, e, o & (hr >= a) & (hr < b)), e)}")
    else:
        W = R.U.World("GOLD"); b = W.low("15m"); i = np.searchsorted(b["end"], t.j.to_numpy()); body = (np.abs(b["C"] - W.m.o[b["cut"]]) / np.maximum(b["H"] - b["L"], 1e-9))[i]
        for z in (0, .5, .55, .65, .7, .8): L.append(f"  candle body {z:.2f}+ {R.line(R.book(t, e, F['first pullback'].to_numpy() & (body >= z)), e)}")
    d = R.book(t, e, K); u = 33 * d[e]; y = u.groupby(pd.DatetimeIndex(d.tin).year).sum()
    L.append(f"  years: {', '.join(f'{a} {v:.0f}' for a, v in y.items())} | {(y > 0).sum()} of {len(y)} up | total ${u.sum():,.0f}, without the best 5 ${u.sum() - u.nlargest(5).sum():,.0f} | buys {33 * d[e][d.d > 0].mean():.1f} a trade (n {(d.d > 0).sum()}), sells {33 * d[e][d.d < 0].mean():.1f} (n {(d.d < 0).sum()})")
    m, _, pool, _ = R.Q.entries(("Y", "GOLD", "15m")); W = R.U.World("GOLD"); b = W.low("15m"); rng = np.random.default_rng(5)
    J = np.array([p[0] for p in pool]); D = np.array([p[2] for p in pool]); i = np.searchsorted(b["end"], J); h = pd.DatetimeIndex(m.t[J]).hour; k4 = b["k4"][i]; ok = (m.t[J] >= R.PD[0]) & (m.t[J] < R.PD[3])
    if LN in nm: ok &= (h >= 3) & (h < 12)
    if "4h 20 over 50" in nm: ok &= D * (W.B4["E"][20][k4] - W.B4["E"][50][k4]) > 0
    if sy == "C": E = b["E"]; body = (np.abs(b["C"] - m.o[b["cut"]]) / np.maximum(b["H"] - b["L"], 1e-9))[i]; ok &= (D * (E[8][i] - E[13][i]) > 0) & (D * (E[13][i] - E[21][i]) > 0) & (body >= .6)
    q = np.flatnonzero(ok); pick = rng.choice(q, min(4000, len(q)), False); it = np.searchsorted(b["end"], d.j.to_numpy()); px = m.o[d.j.to_numpy()]
    real = np.array([max((px[k] + m.sp[d.j.iat[k]] - (b["L"][it[k]] - b["atr"][it[k]])) if d.d.iat[k] > 0 else (b["H"][it[k]] + b["atr"][it[k]] - px[k]), .5 * b["atr"][it[k]]) / b["atr"][it[k]] for k in range(len(d))]); T = {"5R": 5, "3R": 3}[e]
    r = np.array([R.Q.trade(m, *pool[k][:3], z * pool[k][6], pool[k][4], T, (e, None, None))[0] for k, z in zip(pick, rng.choice(real, len(pick)))]); mean = rng.choice(r, (5000, len(d))).mean(1)
    L.append(f"  random entries with the same confluences: {33 * r.mean():.1f} a trade, wins {100 * (r > 0).mean():.0f}%, as good {100 * (mean >= d[e].mean()).mean():.1f}%")
    return [f"=== {f}: {R.NAME[sy]} gold 15m, {e}, {' + '.join(nm)}"] + L


if __name__ == "__main__":
    with Pool(5) as p:
        a = p.map_async(family, [("A", 1), ("A", 2), ("C", 3), ("C", 4)], chunksize=1); b = p.map_async(near, list(FIN), chunksize=1); fam, L = a.get(), sum(b.get(), [])
    for sy in "AC":
        mx = np.concatenate([np.array(g[2]) for g in fam if g[0] == sy])
        for f, v in next(g[1] for g in fam if g[0] == sy).items(): L.append(f"family luck {f}: t {v:.2f}, a shuffled family does as well {100 * (mx >= v).mean():.1f}% of the time")
    Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8"); print("\n".join(L))
