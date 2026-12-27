"""Leads, luck check, 20/50 inside or outside a zone, month tables. python results/round151/lead.py > lead.txt"""
import sys, json; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; S = sys.argv[1]; sys.path.insert(0, str(H)); import read as R
T, hr, rng = R.T, R.hr, np.random.default_rng(3)
def sel(v): return T[(T.tf == v.tf) & ((v.hours == "all") | ((hr >= 3) & (hr < 10))) & ((v.ema == 0) | T.ema)]
def luck(P, q, k, tot, per, N=400):
    c = (P.d * 10000 + P.y).to_numpy(); w = pd.Series((q.d * 10000 + q.y).to_numpy()).value_counts(); ix = {a: np.flatnonzero(c == a) for a in w.index}; j, x, u = (P[a].to_numpy() for a in ("j", f"x{k}", f"u{k}")); r = []
    for _ in range(N):
        s = np.sort(np.concatenate([rng.choice(ix[a], b, False) for a, b in w.items()])); s = s[R.book(j[s], x[s])]; r.append((u[s].sum(), 100 * u[s].sum() / R.months / R.dd(u[s])))
    r = np.array(r); return np.mean(tot > r[:, 0]), np.mean(per > r[:, 1])
O = pd.read_pickle(H / f"{S}_ver.pkl"); A = O[~O.zone.isin(["BASE", "NOZONE"])]
def row(v):
    P = sel(v); q = P[P[v.zone] > v["first"]]; g = q.iloc[R.book(q.j.to_numpy(), q[f"x{v.tp}"].to_numpy())]; a, b = luck(P, q, v.tp, v.total, v.per)
    print(f"{v.tf:3s} hours {v.hours:4s} ema {v.ema} {v.zone:8s} first {v['first']} {v.tp}R: {v.n:4d} trades {v.win:3.0f}% {v.total:9,.0f} drop {v['drop']:7,.0f} per {v.per:4.1f} | {v.p1:8,.0f} {v.p2:8,.0f} {v.p3:8,.0f} | beats random picks: total {a:.0%} per drop {b:.0%}" + (f" | part from 20/50 trades: {g.own.sum()} trades ${g[f'u{v.tp}'][g.own].sum():,.0f}" if S == "GOLD" else "")); return g
print(S, "== up in all three periods, 100+ trades, best per $100 of drop"); c = A[(A.n >= 100) & (A.p1 > 0) & (A.p2 > 0) & (A.p3 > 0)].sort_values("per", ascending=False).head(15 if S != "GOLD" else 10)
for _, v in c.iterrows(): row(v)
if S == "GOLD":
    print("== chosen on 2015-22 only (60+ trades), best money, one per kind")
    for _, v in A[(A.n >= 60)].sort_values("p1", ascending=False).drop_duplicates("zone").head(8).iterrows(): row(v)
    P = T[(T.tf == "15m") & (hr >= 3) & (hr < 10) & T.own]; P = P.iloc[R.book(P.j.to_numpy(), P.x5.to_numpy())]
    print("== the 20/50 trades themselves, inside a zone or not:", len(P), round(P.u5.sum()))
    f = lambda q: f"{len(q):3d} trades {100 * (q.u5 > 0).mean():3.0f}% ${q.u5.sum():8,.0f} ${q.u5.mean():6,.0f} each"
    for z in ("ANY", "TWO", "THREE", "all SR", "all SD", "all FIB", "FVG_any", "DAY", "WEEK", "ASIA", "ROUND", "F50_any", "F62_any"): print(f"{z:8s} in {f(P[P[z] > 0])} | out {f(P[P[z] == 0])}")
    print("== simplest form, exactly the 20/50 settings (15m, 3-10, 5R), zone in place of the 20/50 line")
    def pv(q, u):
        e = (q.t + pd.Timedelta(hours=7)).dt; h = pd.DataFrame(dict(y=e.year, m=e.month, u=u)); a, b = (h.pivot_table(index="y", columns="m", values="u", aggfunc=k).reindex(index=range(2015, 2027), columns=range(1, 13)).fillna(0).to_numpy() for k in ("sum", "count")); return [[int(round(x)) for x in r] + [int(round(r.sum()))] for r in a], [[int(x) for x in r] + [int(r.sum())] for r in b]
    J = []; X = lambda z, k, tf="15m", hs="3-10", em=0, fv=0: A[(A.zone == z) & (A.tp == k) & (A.tf == tf) & (A.hours == hs) & (A.ema == em) & (A["first"] == fv)].iloc[0]
    for z in ("all SR", "all SD", "all FIB", "FVG_any", "DAY", "ANY", "TWO"):
        g = row(X(z, 5)); J.append((z, *pv(g, g.u5)))
    v = c.iloc[0]; g = row(v); J.append(("best", *pv(g, g[f"u{v.tp}"])))
    for n, M, C in J:
        z = [(M[i][k], 2015 + i, k + 1) for i in range(12) for k in range(12) if C[i][k]]; Y = [(M[i][12], 2015 + i) for i in range(12) if C[i][12]]; print(n, "best", max(z), "worst", min(z), "best yr", max(Y), "worst yr", min(Y))
    (H / "months.json").write_text(json.dumps(J, separators=(",", ":")))
