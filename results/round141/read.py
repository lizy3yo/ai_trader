"""Round 141: reads the pickles. python results/round141/read.py SYM"""
import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; SYM = sys.argv[1] if len(sys.argv) > 1 else "GOLD"; MON = np.array([72, 24, 23]); L, allr = [], []; G = ("ALL", "TREND", "CHECKS")
for mins in (1, 2, 3, 4, 5):
    f = H / f"{SYM}_{mins}m.pkl"
    if not f.exists(): continue
    res, base = pickle.load(open(f, "rb")); rows = []
    for (kind, q, g, e), s in res.items():
        if isinstance(e, str) and e != "FLIP": continue
        n, z, zz, w = s.T; N = n.sum(); m = z.sum() / max(N, 1); sd = max(zz.sum() / max(N, 1) - m * m, 1e-9) ** .5
        gross = (res[kind, q, g, "FLIPgross"] if e == "FLIP" else z.sum() + res[kind, q, g, "cost"]) / max(N, 1)
        rows.append((mins, kind, q[0], q[1], G[g], str(e), int(N), n.min(), 100 * w.sum() / max(N, 1), *(33 * z / np.maximum(n, 1)), 33 * m, 33 * gross, m / sd * N ** .5))
    T = pd.DataFrame(rows, columns="tf kind a b side exit n nmin win p0 p1 p2 avg gross t".split()); T["ok"] = (T.n >= 100) & (T.nmin >= 15) & (T[["p0", "p1", "p2"]].min(axis=1) > 0); allr.append(T); u = T[(T.n >= 100) & (T.nmin >= 15)]
    L.append(f"=== {SYM} {mins}m: {len(u):,} versions with enough trades | make money after the spread {100 * (u.avg > 0).mean():.1f}% | before the spread {100 * (u.gross > 0).mean():.1f}% | in every period {u.ok.sum()} | average ${u.avg.mean():.2f} a trade, before the spread ${u.gross.mean():.2f}")
    for k in ("CROSS", "PULL"):
        for g in G: v = u[(u.kind == k) & (u.side == g)]; L.append(f"   {k:5s} {g:6s}: {len(v):5d}, make money {100 * (v.avg > 0).mean():5.1f}%, every period {v.ok.sum():4d}, average ${v.avg.mean():6.2f}, before spread ${v.gross.mean():6.2f} | random candle: " + " / ".join(f"{t}R ${33 * base[G.index(g), n_][:, 1].sum() / base[G.index(g), n_][:, 0].sum():.2f}" for n_, t in enumerate((1, 2, 3, 5))))
    for _, r in u.sort_values("t", ascending=False).head(4).iterrows(): L.append(f"   best: {r.kind} {r.a}/{r.b} {r.side} {r.exit}: {r.n} signals, wins {r.win:.0f}%, $ a trade {r.p0:.1f} / {r.p1:.1f} / {r.p2:.1f}, all {r.avg:.1f} (before spread {r.gross:.1f}), t {r.t:.1f}")
A = pd.concat(allr); A.to_pickle(H / f"{SYM}_all.pkl"); L.append(f"TOTAL {len(A):,} versions, {A.ok.sum()} make money in every period"); L += [f"   {r.tf}m {r.kind} {r.a}/{r.b} {r.side} {r.exit}: {r.n} signals, wins {r.win:.0f}%, {r.p0:.1f} / {r.p1:.1f} / {r.p2:.1f}, all {r.avg:.1f}, t {r.t:.1f}" for _, r in A[A.ok].sort_values("t", ascending=False).head(25).iterrows()]
print("\n".join(L)); (H / f"{SYM}.txt").write_text("\n".join(L), encoding="utf-8")
