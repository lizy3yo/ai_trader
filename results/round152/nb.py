"""The versions that got through, on other indexes and with other swing sizes. python results/round152/nb.py"""
from pathlib import Path; import pandas as pd
H = Path(__file__).resolve().parent; F = {p.name[:-8]: pd.read_pickle(p) for p in sorted(H.glob("*_ver.pkl"))}; ky = ["tf", "kind", "ent", "stp", "trend", "hours", "tg", "rr"]
for s in ("US100Cash", "US500Cash"):
    O = F[s]; g = O[(O.kind != "NONE") & (O.n >= 100) & (O.p1 > 0) & (O.p2 > 0) & (O.p3 > 0) & (O.per >= 5)]
    for _, v in g.iterrows():
        print("==", s, *[v[k] for k in ky])
        for n, o in F.items():
            q = o[(o[ky] == v[ky]).all(axis=1)]
            if len(q): r = q.iloc[0]; print(f"   {n:14s} {r.n:5d} trades {r.win:3.0f}% {r.total:10,.0f} drop {r['drop']:8,.0f} per {r.per:5.1f} [{r.p1:,.0f} / {r.p2:,.0f} / {r.p3:,.0f}]")
