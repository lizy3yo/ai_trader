"""Round 153 reading. python results/round153/read.py SYM"""
import sys, bisect; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; S = sys.argv[1]; T = pd.read_pickle(H / f"{S}.pkl"); G = S.startswith("GOLD"); months = (T.t.max() - T.t.min()).days / 30.44; J = T.j.to_numpy(); Y = T.y.to_numpy(); hr = T.hr.to_numpy()
Xx = {k: T[f"x{k}"].tolist() for k in (2, 3, 5)}; Uu = {k: 750 * (T[f"r{k}"].to_numpy() - (.07 / T.dist.to_numpy() if G else 0)) for k in (2, 3, 5)}; Jl = J.tolist()
LN, CN = [c for c in T.columns if c[:2] == "L:"], ["C:none"] + [c for c in T.columns if c[:2] == "C:"]; B = {c: T[c].to_numpy() for c in LN + CN[1:]}; B["C:none"] = np.ones(len(T), bool); tfa = T.tf.astype(str).to_numpy(); tra = T.tr.to_numpy()
def dd(u): o = np.cumsum(u); return (np.maximum.accumulate(np.maximum(o, 0)) - o).max()
def book(ix, k):
    x, b, out = Xx[k], -1, []
    for a in ix:
        if Jl[a] > b: out.append(a); b = x[a]
    return np.array(out, int)
def sel(tf, hs, tr, l, c): return np.flatnonzero((tfa == tf) & ((hs == "all") | ((hr >= 3) & (hr < 10))) & (tra | (tr == "any")) & B[l] & B[c])
def versions(minn=60):
    for tf in ("15m", "30m", "1h"):
        for hs in ("3-10", "all"):
            for tr in ("4h", "any"):
                base = np.flatnonzero((tfa == tf) & ((hs == "all") | ((hr >= 3) & (hr < 10))) & (tra | (tr == "any")))
                for l in LN:
                    q = base[B[l][base]]
                    if len(q) < minn: continue
                    for c in CN:
                        w = q[B[c][q]]
                        if len(w) < minn or (c != "C:none" and len(w) == len(q)): continue
                        wl = w.tolist()
                        for k in (2, 3, 5):
                            g = book(wl, k)
                            if len(g) >= minn: yield dict(tf=tf, hours=hs, trend=tr, line=l[2:], cond=c[2:], tp=k), g
if __name__ == "__main__":
    own = B["L:EMA 20/50"]; out = []
    for v, g in versions():
        u, y = Uu[v["tp"]][g], Y[g]; d = max(dd(u), 1); t = u.sum(); out.append((*v.values(), len(g), 100 * (u > 0).mean(), t, d, 100 * t / months / d, u[y < 2023].sum(), u[(y >= 2023) & (y < 2025)].sum(), u[y >= 2025].sum(), 100 * own[g].mean(), t / max(u.std() * len(g) ** .5, 1)))
    O = pd.DataFrame(out, columns="tf hours trend line cond tp n win total drop per p1 p2 p3 own t".split()); O.to_pickle(H / f"{S}_ver.pkl"); O["avg"] = O.total / O.n
    N = O[O.line == "NONE"]; A = O[O.line != "NONE"]; g = O[(O.n >= 100) & (O.p1 > 0) & (O.p2 > 0) & (O.p3 > 0) & (O.per >= 5)].sort_values("per", ascending=False)
    print(f"== {S}: {len(O)} versions, {100 * (O.total > 0).mean():.0f}% make money, average trade {O.avg.mean():.0f} (only the candles, any condition: {N.avg.mean():.0f}); through the money limits {len(g)}, of these not mostly 20/50 trades {(g.own < 50).sum()}")
    c = O[O.p1 > 0].sort_values("p1", ascending=False).head(50); print(f"   best 50 of 2015-22 made {c.p1.mean():,.0f}, then 2023-26 {(c.p2 + c.p3).mean():,.0f}, still up {100 * ((c.p2 + c.p3) > 0).mean():.0f}%")
    if len(g): print(g.head(45 if G else 8).round(1).to_string(index=False))
    if G:
        P = O[O.cond == "none"]; z = P[(P.tf == "15m") & (P.hours == "3-10") & (P.trend == "4h") & (P.tp == 5)].sort_values("total", ascending=False); print("== every line at exactly the 20/50 settings (15m, 3-10, 4h trend, 5R)"); print(z[["line", "n", "win", "total", "drop", "per", "p1", "p2", "p3", "own"]].round(0).to_string(index=False))
        print("== average over all settings, no condition"); print(P.groupby("line").agg(avg=("avg", "mean"), up=("total", lambda v: round(100 * (v > 0).mean())), best=("per", "max")).sort_values("avg", ascending=False).round(1).to_string())
        M = O.merge(P[["tf", "hours", "trend", "line", "tp", "avg"]], on=["tf", "hours", "trend", "line", "tp"], suffixes=("", "0")); M["ch"] = M.avg - M.avg0; print("== what each condition adds to a trade"); print(M[M.cond != "none"].groupby("cond").ch.agg(["mean", lambda v: round(100 * (v > 0).mean())]).sort_values("mean", ascending=False).round(0).to_string())
