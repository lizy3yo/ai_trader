"""Round 152 reading. python results/round152/read.py SYM[_k]"""
import sys; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; S = sys.argv[1]; T = pd.read_pickle(H / f"{S}.pkl"); G = S.startswith("GOLD"); T["y"] = T.t.dt.year.astype(int); months = (T.t.max() - T.t.min()).days / 30.44; hr = T.hr.to_numpy(); TG = ("SWING", "BIG", "2R", "5R")
for g in TG: T["u" + g] = 750 * (T["r" + g] - (.07 / T.dist if G else 0))
dd = lambda u: (lambda o: (np.maximum.accumulate(o) - o).max())(np.r_[0, np.cumsum(u)])
def book(j, x):
    b, k = -1, []
    for a, (p, q) in enumerate(zip(j.tolist(), x.tolist())):
        if p > b: k.append(a); b = q
    return np.array(k, int)
KIND = ("OWN", "H1", "H4", "DAY", "ASIA", "ANY", "NONE"); C = {k: T[k].astype(str).to_numpy() for k in ("tf", "kind", "ent", "stp")}
CELL = {(a, b, c, e): np.flatnonzero((C["tf"] == a) & (C["kind"] == b) & (C["ent"] == c) & (C["stp"] == e)) for a in ("5m", "15m", "1h") for b in KIND if b != "ANY" for c in ("NOW", "RETEST") for e in ("SWEEP", "ATR")}
for a in ("5m", "15m", "1h"):
    for c in ("NOW", "RETEST"):
        for e in ("SWEEP", "ATR"):
            v = np.sort(np.concatenate([CELL[a, b, c, e] for b in KIND if b not in ("ANY", "NONE")])); CELL[a, "ANY", c, e] = v[~T.iloc[v].duplicated(["i", "d"]).to_numpy()]
tr, J = T.tr.to_numpy(), T.j.to_numpy(); Y = T.y.to_numpy()
def pick(v): ix = CELL[v["tf"], v["kind"], v["ent"], v["stp"]]; q = T["q" + v["tg"]].to_numpy()[ix]; ok = (q >= max(v["rr"], .1)) & ((v["trend"] == "any") | (tr[ix] == (1 if v["trend"] == "with" else -1))) & ((v["hours"] == "all") | ((hr[ix] >= 3) & (hr[ix] < 10))); ix = ix[ok]; return ix, ix[book(J[ix], T["x" + v["tg"]].to_numpy()[ix])]
if __name__ == "__main__":
    U = {g: T["u" + g].to_numpy() for g in TG}; out = []
    for a in ("5m", "15m", "1h"):
        for b in KIND:
            for c in ("NOW", "RETEST"):
                for e in ("SWEEP", "ATR"):
                    if not len(CELL[a, b, c, e]): continue
                    for t in ("any", "with", "against"):
                        for h in ("all", "3-10"):
                            for g in TG:
                                for r in ((0, 1, 2) if g in ("SWING", "BIG") else (0,)):
                                    v = dict(tf=a, kind=b, ent=c, stp=e, trend=t, hours=h, tg=g, rr=r); s, k = pick(v)
                                    if len(k) < 30: continue
                                    u, y = U[g][k], Y[k]; d = dd(u); out.append(dict(**v, n=len(k), win=100 * (u > 0).mean(), avg=u.mean(), sigavg=U[g][s].mean(), total=u.sum(), drop=d, per=100 * u.sum() / months / max(d, 1), p1=u[y < 2023].sum(), p2=u[(y >= 2023) & (y < 2025)].sum(), p3=u[y >= 2025].sum()))
    O = pd.DataFrame(out); O.to_pickle(H / f"{S}_ver.pkl"); A, N = O[O.kind != "NONE"], O[O.kind == "NONE"]
    ky = ["tf", "ent", "stp", "trend", "hours", "tg", "rr"]; mm = A[A.ent == "NOW"].merge(N[ky + ["sigavg"]], on=ky, suffixes=("", "0")); gate = A[(A.n >= 100) & (A.p1 > 0) & (A.p2 > 0) & (A.p3 > 0)]
    print(f"== {S}: {len(A)} versions, {100 * (A.total > 0).mean():.0f}% make money, average trade {A.avg.mean():.0f} | sweep better than the same inverse gap with no sweep in {100 * (mm.sigavg > mm.sigavg0).mean():.0f}%, by {(mm.sigavg - mm.sigavg0).mean():+.0f} a trade | up in all 3 periods {len(gate)}, of these 5+ per $100: {(gate.per >= 5).sum()}")
    c = A[(A.n >= 60) & (A.p1 > 0)].sort_values("p1", ascending=False).head(50)
    if len(c): print(f"   best 50 of 2015-22 made {c.p1.mean():,.0f}, then 2023-26 {(c.p2 + c.p3).mean():,.0f}, still up {100 * ((c.p2 + c.p3) > 0).mean():.0f}%")
    if len(gate): print(gate.sort_values("per", ascending=False).head(6).round(1).to_string(index=False, header=S == "GOLD"))
    if S == "GOLD":
        for k in ("tf", "kind", "ent", "stp", "trend", "hours", "tg", "rr"): print(k, A.groupby(k).avg.mean().round(0).to_dict(), "| % up", A.groupby(k).total.apply(lambda v: round(100 * (v > 0).mean())).to_dict())
        print(A[(A.kind == "ANY") & (A.ent == "NOW") & (A.stp == "SWEEP") & (A.trend == "any") & (A.hours == "all") & (A.rr <= 1)].round(0).to_string(index=False))
