"""Round 154: own-code second calculation of the 1h cross from the raw file, and entering late by hand. python results/round154/check.py"""
from pathlib import Path; import sys, json; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import cross as X
r = pd.read_csv(H.parents[1] / "data/m1/gold_m1.csv", parse_dates=["time"]).drop_duplicates("time"); r["ny"] = r.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None); r = r.dropna(subset=["ny"]).sort_values("ny").drop_duplicates("ny"); r["b"] = r.ny + pd.Timedelta(hours=7); r = r.set_index("b")
def bars(f, need): g = r.resample(f); b = g.agg(dict(open="first", high="max", low="min", close="last")); b["n"] = g.open.count(); b = b[b.n >= need].copy(); b["end"] = b.index + pd.Timedelta(f); return b
A, F = bars("1h", 20), bars("4h", 120); p = A.close.shift(); atr = (np.fmax(A.high, p) - np.fmin(A.low, p)).rolling(14).mean().to_numpy(); e = {n: A.close.ewm(span=n, adjust=False).mean().to_numpy() for n in (20, 50)}; f = {n: F.close.ewm(span=n, adjust=False).mean().to_numpy() for n in (20, 50, 200)}; FC = F.close.to_numpy(); q = np.searchsorted(F.end.to_numpy(), A.end.to_numpy(), "right") - 1
ny, hi, lo, op, sp = r.ny.to_numpy(), r.high.to_numpy(), r.low.to_numpy(), r.open.to_numpy(), r.spread.to_numpy() * .01; sig = []
for i in range(401, len(A)):
    u0, u1, k = e[20][i - 1] > e[50][i - 1], e[20][i] > e[50][i], q[i]
    if u0 == u1 or k <= 260: continue
    d = 1 if u1 else -1; end = A.end.iloc[i] - pd.Timedelta(hours=7); j = int(np.searchsorted(ny, np.datetime64(end)))
    if j >= len(ny) - 1: continue
    h = pd.Timestamp(ny[j]).hour
    if 11 <= h < 17 or not (d * FC[k] > d * f[200][k] and d * f[20][k] > d * f[50][k]): continue
    sig.append((j, d, atr[i]))
T = pd.read_pickle(H / "x_GOLD.pkl"); T = T[(T.tf == 60) & (T.pair == "20/50") & T.t200 & T.t2050]; me = {(pd.Timestamp(ny[j]), d): (j, a) for j, d, a in sig}; th = {(a, b): x for a, b, x in zip(T.t, T.d, T.itertuples())}; both = set(me) & set(th); print("entries: engine", len(th), "own", len(me), "same", len(both), "| only engine", sorted(set(th) - set(me))[:4], "| only own", sorted(set(me) - set(th))[:4])
def play(j, d, a, g, late=0):
    """stop and target from the raw minutes: buys fill at ask, sells close at ask (today's $0.55 scaled to the price); no swap"""
    j2 = min(j + late, len(ny) - 2); s = .55 * op[j2] / 4070; px = op[j2] + (s if d > 0 else 0); D = 3 * a; z = min(len(ny), j2 + 43000); up, dn = hi[j2:z] + (0 if d > 0 else s), lo[j2:z] + (0 if d > 0 else s)
    S = np.flatnonzero(dn <= px - D if d > 0 else up >= px + D); G = np.flatnonzero(up >= px + g * D if d > 0 else dn <= px - g * D); S, G = (v[0] if len(v) else 10**9 for v in (S, G))
    if min(S, G) == 10**9: return d * (op[z - 1] - px) / D, z - 1
    return (g if G < S else -1), j2 + min(S, G)
for g in (1.5, 2):
    same = sum((play(*[me[k][0], k[1], me[k][1]], g)[0] > 0) == (getattr(th[k], "_fields") and T.loc[th[k].Index, f"r3 {g}"] > 0) for k in both); print(f"{g}R: same winner or loser {same} of {len(both)}")
    for late in (0, 5, 15, 30, 60, 120, 240):
        b, R, Y = -1, [], []
        for j, d, a in sig:
            if j + late <= b: continue
            v, x = play(j, d, a, g, late); b = x; R.append(750 * (v - .07 / (3 * a))); Y.append(pd.Timestamp(ny[j]).year)
        R, Y = np.array(R), np.array(Y); print(f"   {late:3d} minutes late: {len(R)} trades {100 * (R > 0).mean():.0f}% ${R.sum():,.0f} drop {X.dd(R):,.0f} [{R[Y < 2023].sum():,.0f} {R[(Y >= 2023) & (Y < 2025)].sum():,.0f} {R[Y >= 2025].sum():,.0f}] (no overnight fee)")
