"""Round 154: real examples of the 1h cross (won, lost, skipped) with the 4h chart, for a drawing. python results/round154/show.py"""
import sys, json; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1] / "tools"), str(H)]; sys.argv = ["x", "GOLD"]
import numpy as np, pandas as pd, round153 as Z, cross as X
W = Z.U.World("GOLD"); m, B4 = W.m, W.B4; b = Z.U.bars(m, 60, 20); C, end = b["C"], b["end"]; O = m.o[b["cut"]]; e, f = Z.ema(C, 20), Z.ema(C, 50); T = pd.read_pickle(H / "x_GOLD.pkl"); q = X.run(T, g=1.5)
S = T[(T.tf == 60) & (T.pair == "20/50") & ~T.t200 & ~T.t2050]; man = lambda v: pd.Timestamp(v).tz_localize("America/New_York").tz_convert("Asia/Manila").strftime("%Y-%m-%d %H:%M")  # noqa: E731
def ex(r, src, name):
    i = int(np.searchsorted(end, r.j)); x = int(src.loc[r.Index, "x3 1.5"]); k = int(np.searchsorted(end, x, "right")); R = float(src.loc[r.Index, "r3 1.5"]); D = 3 * r.at; a, z = i - 13, k + 2; base = round(min(b["L"][a:z].min(), r.px - D, r.px - 1.5 * D))
    k4 = int(np.searchsorted(B4["end"], end[i], "right") - 1); s = range(k4 - 23, k4 + 1); E = B4["E"]; b4 = round(min(min(B4["C"][g], E[200][g]) for g in s)); h = lambda v, o: round(float(v - o))  # noqa: E731
    return dict(n=name, d=int(r.d), t=man(m.t[r.j]), o=man(m.t[x]), R=round(R, 2), p=round(float(r.px), 1), sl=round(float(r.px - r.d * D), 1), tp=round(float(r.px + r.d * 1.5 * D), 1), at=round(float(r.at), 1), s=i - a, x=k - a, base=base, c=[[h(v, base) for v in (O[g], b["H"][g], b["L"][g], C[g])] + [round(float(e[g] - base), 1), round(float(f[g] - base), 1)] for g in range(a, z)], b4=b4, h4=[[h(v, b4) for v in (B4["C"][g], E[20][g], E[50][g], E[200][g])] for g in s])
def newest(src, d, win):
    for r in list(src.itertuples())[::-1]:
        R, n = src.loc[r.Index, "r3 1.5"], None
        if r.d != d or not (R > 1.4 if win else -1.06 < R < -.95): continue
        i = int(np.searchsorted(end, r.j)); k = int(np.searchsorted(end, int(src.loc[r.Index, "x3 1.5"]), "right"))
        if 5 <= k - i <= 17: return r
for src, d, win, n in ((q, 1, 1, "buy won"), (q, -1, 1, "sell won"), (q, 1, 0, "buy lost"), (S, 1, 0, "skip")): print(json.dumps(ex(newest(src, d, win), src, n), separators=(",", ":")))
