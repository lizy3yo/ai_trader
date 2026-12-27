"""Round 145: second calculation, luck check, month tables. python results/round145/read.py"""
import json, pickle, sys
from pathlib import Path
sys.argv = ["x"]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round145 as V
import numpy as np, pandas as pd
T, S, _ = pickle.load(open(H / "15m.pkl", "rb")); W = V.U.World("GOLD"); B, mt = W.B4, W.m.t; page = json.loads((H.parent / "round142/page.json").read_text())
bad = n = 0; O4 = W.m.o[B["cut"]]
for q in T.sample(120, random_state=5).itertuples():                      # walk back candle by candle from the entry minute
    k = int(np.sum(B["end"] <= q.j)) - 1; a = 0; wall = True; d = q.d
    while d * (B["E"][20][k - a - 1] - B["E"][50][k - a - 1]) > 0: a += 1
    for g in range(k - a + 1, k + 1): wall &= min(d * O4[g], d * B["C"][g]) >= d * B["E"][50][g]
    n += 1; bad += a != q.age or wall != q.wall
print("checked", n, "different", bad); per = 141 * 7241 / 100
base = V.pick(T, "BASE"); rng = np.random.default_rng(7); O = {t: pickle.load(open(H / f"{t}.pkl", "rb"))[1] for t in ("10m", "20m", "30m")}; oth = lambda v: sum(O[t][v]["total"] for t in O); od = lambda v: sum(O[t][v]["total"] for t in O) / sum(O[t][v]["drop"] for t in O)
for v in V.VER[1:]:
    q = V.pick(T, v); s = S[v]; av = q.usd.mean(); r = np.array([base.usd.to_numpy()[rng.choice(len(base), len(q), replace=False)].mean() for _ in range(4000)])
    print(f"{v:12s} signals {len(q):3d} avg {av:5.0f} beats {100 * np.mean(r < av):3.0f}% of random picks | same-drop total {s['per'] * per:8,.0f} | other charts {oth(v):8,.0f} per$ {od(v):5.2f} (base {oth('BASE'):,.0f}, {od('BASE'):.2f})")
for v in ("first 3", "ORDER"):
    m_ = len(V.pick(T, v)); z = []
    for _ in range(1500):
        z.append(V.stat(V.book(base.iloc[np.sort(rng.choice(len(base), m_, replace=False))]))["per"])
    print(v, f"per $100 of drop {S[v]['per']:.1f}; random removal of as many signals gives at least that in {100 * np.mean(np.array(z) >= S[v]['per']):.0f}%")
for v in ("BASE", "age<=30", "first 1", "first 3", "no200"):
    u = V.book(V.pick(T, v)); tx = pd.DatetimeIndex(mt[u.x]) + pd.Timedelta(hours=7); pv = lambda f: u.assign(y=tx.year, mo=tx.month).pivot_table(index="y", columns="mo", values="usd", aggfunc=f).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]
    if v == "BASE": assert M == [[x or 0 for x in r] for r in page["months"]]
    c = [(x, 2015 + a, k + 1) for a, r in enumerate(M) for k, x in enumerate(r[:12]) if C[a][k]]; Y = [(r[12], 2015 + a) for a, r in enumerate(M)]
    print("MONTHS", v, len(u), round(100 * (u.usd > 0).mean()), round(u.usd.sum()), "drop", round(S[v]["drop"]), "best", max(c), "worst", min(c), "best yr", max(Y), "worst yr", min(Y), "neg", sum(y[0] < 0 for y in Y))
    if v != "BASE": print(json.dumps([M, C], separators=(",", ":")))
