"""Round 154: a real recent trade of the 1h cross as a small drawing. python results/round154/draw.py"""
import sys, json; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1] / "tools"), str(H)]; sys.argv = ["x", "GOLD"]
import numpy as np, pandas as pd, round153 as Z, cross as X
W = Z.U.World("GOLD"); m = W.m; b = Z.U.bars(m, 60, 20); C, end = b["C"], b["end"]; O = m.o[b["cut"]]; e, f = Z.ema(C, 20), Z.ema(C, 50); q = X.run(pd.read_pickle(H / "x_GOLD.pkl"), g=1.5)
for r in list(q.itertuples())[::-1]:
    i = int(np.searchsorted(end, r.j)); x = int(q.loc[r.Index, "x3 1.5"]); k = int(np.searchsorted(end, x, "right")); R = q.loc[r.Index, "r3 1.5"]
    if r.d > 0 and R > 1.4 and 8 <= k - i <= 24:
        a, z = i - 16, k + 3; D = 3 * r.at; man = lambda v: (pd.Timestamp(v).tz_localize("America/New_York").tz_convert("Asia/Manila")).strftime("%Y-%m-%d %H:%M"); lo = min(b["L"][a:z].min(), r.px - D); hi = max(b["H"][a:z].max(), r.px + 1.5 * D); Yy = lambda v: round(330 - (v - lo) / (hi - lo) * 280, 1); st = 520 / (z - a); xx = lambda g: round(14 + st * (g - a + .5), 1)
        s = "".join(f'<path d="M{xx(g)} {Yy(b["H"][g])}V{Yy(b["L"][g])}" stroke="{"#2ea067" if C[g] >= O[g] else "#d64848"}"/><rect x="{round(xx(g) - st * .32, 1)}" y="{Yy(max(O[g], C[g]))}" width="{round(st * .64, 1)}" height="{max(1.5, round(abs(Yy(O[g]) - Yy(C[g])), 1))}" fill="{"#2ea067" if C[g] >= O[g] else "#d64848"}"/>' for g in range(a, z))
        L = lambda v, c: f'<polyline fill="none" stroke="{c}" stroke-width="2" points="{" ".join(f"{xx(g)},{Yy(v[g])}" for g in range(a, z))}"/>'
        print(man(m.t[r.j]), man(m.t[x]), "entry", round(r.px, 1), "stop", round(r.px - D, 1), "target", round(r.px + 1.5 * D, 1), "R", round(R, 2), "atr", round(r.at, 1), "| x entry", round(xx(i) + st / 2, 1), "x out", xx(k), "y", Yy(r.px), Yy(r.px - D), Yy(r.px + 1.5 * D)); print(s + L(e, "#378add") + L(f, "#d98b1f")); break
