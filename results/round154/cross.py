"""Round 154: try to break the 1h 20/50 cross on gold. python results/round154/cross.py"""
from pathlib import Path; import sys; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); dd = lambda u: max((lambda o: (np.maximum.accumulate(np.maximum(o, 0)) - o).max())(np.cumsum(u)), 1)  # noqa: E731
def run(T, pair="20/50", tf=60, s=3, g=2, tr=("t200", "t2050"), hs="awake"):
    q = T[(T.tf == tf) & (T.pair == pair)];
    for k in tr: q = q[q[k]]
    if hs == "3-10": q = q[(q.hr >= 3) & (q.hr < 10)]
    b, k = -1, []
    for i, j, x in zip(q.index, q.j, q[f"x{s} {g}"]):
        if j > b: k.append(i); b = x
    return q.loc[k]
def usd(q, s=3, g=2, f=1.0, com=.07): D = s * q["at"].to_numpy(); return 750 * (q[f"r{s} {g}"].to_numpy() - com / D - (f - 1) * q.sp.to_numpy() / D)
def show(q, s=3, g=2, f=1.0, com=.07):
    u, y = usd(q, s, g, f, com), q.y.to_numpy(); mo = 141 if q.t.min().year < 2016 else 112; P = [u[y < 2023].sum(), u[(y >= 2023) & (y < 2025)].sum(), u[y >= 2025].sum()]; Y = pd.Series(u).groupby(y).sum()
    return min(P) > 0, f"{len(q):4d} trades {100 * (u > 0).mean():3.0f}% ${u.sum():8,.0f} drop {dd(u):7,.0f} per {100 * u.sum() / mo / dd(u):5.1f} [{P[0]:8,.0f} {P[1]:8,.0f} {P[2]:8,.0f}] years up {(Y > 0).sum()}/{len(Y)}"
if __name__ == "__main__":
    G = pd.read_pickle(H / "x_GOLD.pkl"); N = []
    def p(name, *a, **k): z = show(run(G, **k), k.get("s", 3), k.get("g", 2)); N.append(z[0]); print(f"  {name:22s}", z[1])
    for g in (1.5, 2):
        print(f"=== target {g}R"); q = run(G, g=g); print("  THE RULE              ", show(q, g=g)[1]); u = usd(q, g=g); print("   by year", pd.Series(u).groupby(q.y.to_numpy()).sum().round().astype(int).to_dict()); 
        for f in (1.5, 2): print(f"   spread x{f}", show(q, g=g, f=f)[1])
        print("   without the 5 best", round(np.sort(u)[:-5].sum())); [print("  ", n, show(q[q.d == d], g=g)[1]) for n, d in (("buys ", 1), ("sells", -1))]; k = m = 0
        for v in u: k = k + 1 if v < 0 else 0; m = max(m, k)
        print("   losses in a row", m)
        R = G[(G.pair == "0/0") & G.t200 & G.t2050].reset_index(drop=True); s = G[(G.tf == 60) & (G.pair == "20/50") & G.t200 & G.t2050]; w = (s.d * 10000 + s.y).value_counts(); ix = {a: np.flatnonzero((R.d * 10000 + R.y) == a) for a in w.index}; J, E, V = R.j.to_numpy(), R[f"x3 {g}"].to_numpy(), usd(R, g=g); rng = np.random.default_rng(4); o = []
        for _ in range(2000):
            a = np.sort(np.concatenate([rng.choice(ix[c], n, False) for c, n in w.items()])); b, z = -1, []
            for c in a:
                if J[c] > b: z.append(c); b = E[c]
            v = V[z]; o.append((v.sum(), v.mean(), v.sum() / dd(v)))
        o = np.array(o); print(f"   random 1h candles with the trend make ${o[:, 0].mean():,.0f}; beaten: total {np.mean(u.sum() > o[:, 0]):.1%}, average {np.mean(u.mean() > o[:, 1]):.1%}, per drop {np.mean(u.sum() / dd(u) > o[:, 2]):.1%}")
        print("  -- pairs"); [p(a, pair=a, g=g) for a in G.pair.unique() if a not in ("0/0", "20/50")]
        print("  -- charts"); [p(f"{a} minutes", tf=a, g=g) for a in (30, 45, 90, 120)]; print("  -- stops"); [p(f"{a} ATR", s=a, g=g) for a in (2, 2.5, 3.5, 4)]
        print("  -- trend"); [p(n, tr=a, g=g) for n, a in (("no trend", ()), ("only 4h 200", ("t200",)), ("only 4h 20/50", ("t2050",)))]; p("only 3-10 New York", hs="3-10", g=g)
    print("=== targets, 3 ATR"); [p(f"{a}R", g=a) for a in (1, 1.25, 1.75, 2.5, 3)]; print(f"neighbours up in all three periods: {sum(N)} of {len(N)}")
    print("=== other markets, 1h, 2R and 1.5R")
    for f in sorted(H.glob("x_*.pkl")):
        if f.stem != "x_GOLD": T = pd.read_pickle(f); [print(f"  {f.stem[2:]:10s} {g}R", show(run(T, g=g), g=g, com=0)[1]) for g in (1.5, 2)]
