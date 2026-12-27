"""Round 151 reading. python results/round151/read.py SYM [width]  -> SYM[_width]_ver.pkl and a text block"""
import sys; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; S = sys.argv[1]; w = f"_{sys.argv[2]}" if len(sys.argv) > 2 else ""
T = pd.read_pickle(H / f"{S}{w}.pkl"); G = S == "GOLD"; NOT = set("tf i d j t px dist own ema r2 x2 r3 x3 r5 x5".split()); Z = [c for c in T.columns if c not in NOT]
fam = lambda c: c.split("_")[0]
KIND = {"SRs": "SR", "SRf": "SR", "SR3": "SR", "SD": "SD", "SDb": "SD", "F38": "FIB", "F50": "FIB", "F62": "FIB"}
for k in ("SRs", "SRf", "SR3", "SD", "SDb", "FVG", "F38", "F50", "F62"): T[k + "_any"] = T[[c for c in Z if fam(c) == k]].max(axis=1)
for k in ("SR", "SD", "FIB"): T["all " + k] = T[[c for c in Z if KIND.get(fam(c)) == k]].max(axis=1)
T["ANY"] = T[Z].max(axis=1); kinds = {}; [kinds.setdefault(KIND.get(fam(c), fam(c)), []).append(c) for c in Z]
n = sum((T[v].max(axis=1) > 0).astype(int) for v in kinds.values()); T["TWO"] = np.where(n >= 2, 2, 0); T["THREE"] = np.where(n >= 3, 2, 0); T["NOZONE"] = np.where(n == 0, 2, 0); T["BASE"] = 2
NAMES = [c for c in T.columns if c not in NOT]; hr = T.t.dt.hour.to_numpy(); T["y"] = T.t.dt.year; months = (T.t.max() - T.t.min()).days / 30.44
for k in (2, 3, 5): T[f"u{k}"] = 750 * (T[f"r{k}"] - (.07 / T.dist if G else 0))
dd = lambda u: (lambda o: (np.maximum.accumulate(o) - o).max())(np.r_[0, np.cumsum(u)])
def book(j, x):
    b, k = -1, []
    for a, (p, q) in enumerate(zip(j, x)):
        if p > b: k.append(a); b = q
    return np.array(k, int)
if __name__ == "__main__":
    out = []
    for tf in ("15m", "30m", "1h"):
        for hs in ("3-10", "all"):
            for em in (0, 1):
                P = T[(T.tf == tf) & ((hs == "all") | ((hr >= 3) & (hr < 10))) & ((em == 0) | T.ema)]; cell = P.d * 10000 + P.y
                base = {k: P.groupby(cell)[f"u{k}"].mean() for k in (2, 3, 5)}
                for z in NAMES:
                    for vis in (0, 1):
                        if vis and z in ("TWO", "THREE", "NOZONE", "BASE"): continue
                        q = P[P[z] > vis]
                        if len(q) < 30: continue
                        for k in (2, 3, 5):
                            g = q.iloc[book(q.j.to_numpy(), q[f"x{k}"].to_numpy())]; u = g[f"u{k}"].to_numpy(); y = g.y.to_numpy()
                            p = [u[y < 2023].sum(), u[(y >= 2023) & (y < 2025)].sum(), u[y >= 2025].sum()]; d = dd(u)
                            out.append(dict(tf=tf, hours=hs, ema=em, zone=z, first=vis, tp=k, n=len(u), win=100 * (u > 0).mean(), total=u.sum(), avg=u.mean(), drop=d, per=100 * u.sum() / months / max(d, 1), p1=p[0], p2=p[1], p3=p[2], sig=len(q), diff=(q[f"u{k}"] - base[k].reindex(q.d * 10000 + q.y).to_numpy()).mean()))
    O = pd.DataFrame(out); O.to_pickle(H / f"{S}{w}_ver.pkl"); A = O[~O.zone.isin(["BASE", "NOZONE"])]; B = O[O.zone == "BASE"]
    print(f"== {S}{w}: {len(A)} versions, {100 * (A.total > 0).mean():.0f}% make money, average trade {A.avg.mean():.0f} | same entry with no zone asked: {len(B)} versions, {100 * (B.total > 0).mean():.0f}% make money, average trade {B.avg.mean():.0f} | zone better than the same entry without it (same year and side) in {100 * (A['diff'] > 0).mean():.0f}%, by {A['diff'].mean():+.0f} a trade")
    g = A[(A.n >= 100) & (A.p1 > 0) & (A.p2 > 0) & (A.p3 > 0) & (A.per >= 5)]; print("pass before the luck check:", len(g))
    if len(g): print(g.sort_values("per", ascending=False).head(14).round(1).to_string(index=False))
    c = A[(A.n >= 60) & (A.p1 > 0)].sort_values("p1", ascending=False).head(50); print(f"best 50 of 2015-22: made {c.p1.mean():,.0f}, then 2023-26 {(c.p2 + c.p3).mean():,.0f}, still up {100 * ((c.p2 + c.p3) > 0).mean():.0f}%")
    if G and not w:
        s = A.assign(kind=A.zone.str.replace(r"_(15m|1h|4h)$", "", regex=True)); print(s.groupby("kind").agg(versions=("avg", "size"), up=("total", lambda v: 100 * (v > 0).mean()), avg=("avg", "mean"), diff=("diff", "mean")).round(0).sort_values("avg").to_string()); print(s.groupby(["tf", "hours", "ema", "tp"]).avg.mean().unstack().round(0).to_string()); print(B[["tf", "hours", "ema", "tp", "n", "win", "total", "drop", "p1", "p2", "p3"]].round(0).to_string(index=False))
