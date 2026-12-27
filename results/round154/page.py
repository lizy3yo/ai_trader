"""Round 154: data of the "20/50 crossover, gold 1h" tab on the Trade by hand page ($750 a trade). python results/round154/page.py -> page.json"""
import json, sys; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1] / "tools"), str(H)]; sys.argv = ["x", "GOLD"]
import numpy as np, pandas as pd, round153 as Z, cross as X
W = Z.U.World("GOLD"); m, B4 = W.m, W.B4; b = Z.U.bars(m, 60, 20); C, end = b["C"], b["end"]; O, O4 = m.o[b["cut"]], m.o[B4["cut"]]; e, f = Z.ema(C, 20), Z.ema(C, 50); T = pd.read_pickle(H / "x_GOLD.pkl"); A = T[(T.tf == 60) & (T.pair == "20/50")]; Q = {g: X.run(T, g=g) for g in (1.5, 2)}
man = lambda v: pd.Timestamp(v).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("Asia/Manila").strftime("%Y-%m-%d %H:%M"); rd = lambda z: [round(float(v), 1) for v in z]  # noqa: E731
def ex(r, k):
    i, j, x = int(np.searchsorted(end, r.j)), int(r.j), int(A.loc[r.Index, "x3 1.5"]); bx = int(np.searchsorted(end, x, "right")); a0, a1 = i - 18, min(bx + 5, len(C) - 1); q = int(np.searchsorted(B4["end"], end[i], "right") - 1); D = 3 * r.at; E = B4["E"]
    return dict(k=k, d=int(r.d), R=round(float(A.loc[r.Index, "r3 1.5"]), 2), p=round(float(r.px), 1), sl=round(float(r.px - r.d * D), 1), tp=round(float(r.px + r.d * 1.5 * D), 1), s=i - a0, o=bx - a0, tin=man(m.t[j]), tout=man(m.t[x]), c=[rd((O[g], b["H"][g], b["L"][g], C[g], e[g], f[g])) for g in range(a0, a1)], c4=[rd((O4[g], B4["H"][g], B4["L"][g], B4["C"][g], E[20][g], E[50][g], E[200][g])) for g in range(q - 44, q + 1)])
def newest(src, d, win, k):
    for r in list(src[src.d == d].itertuples())[::-1]:
        R = A.loc[r.Index, "r3 1.5"]; i = int(np.searchsorted(end, r.j)); n = int(np.searchsorted(end, int(A.loc[r.Index, "x3 1.5"]), "right")) - i
        if (R > 1.4 if win else -1.06 < R < -.95) and 5 <= n <= 45: return ex(r, k)
    raise SystemExit(f"no example {k} {d} {win}")
no = A[~A.t200 & ~A.t2050]; mix = A[A.t200 ^ A.t2050]; q = Q[1.5]; L = [newest(q, 1, 1, "take"), newest(q, -1, 1, "take"), newest(q, 1, 0, "take"), newest(q, -1, 0, "take"), newest(no, 1, 0, "against"), newest(mix, -1, 0, "mixed")]; stat = {}
for k, z in (("take", A[A.t200 & A.t2050]), ("against", no), ("mixed", mix)): u = X.usd(z, g=1.5); stat[k] = dict(n=len(z), win=round(100 * float((u > 0).mean())), avg=round(float(u.mean()))); print(k, stat[k])
out = dict(ex=L, stat=stat)
for g, q in Q.items():
    u = X.usd(q, g=g); t = q.t + pd.Timedelta(hours=7); h = pd.DataFrame(dict(y=t.dt.year, m=t.dt.month, u=u)); P = lambda a: h.pivot_table(index="y", columns="m", values="u", aggfunc=a).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy(); run = best = 0  # noqa: E731
    for v in u: run = run + 1 if v <= 0 else 0; best = max(best, run)
    out[str(g)] = dict(months=[[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in P("sum")], count=[[None if np.isnan(v) else int(v) for v in r] + [int(np.nansum(r))] for r in P("count")], n=len(q), wins=round(100 * float((u > 0).mean())), total=int(round(u.sum())), drop=int(round(X.dd(u))), streak=best); print(g, {k: v for k, v in out[str(g)].items() if k not in ("months", "count")})
(H / "page.json").write_text(json.dumps(out), encoding="utf-8"); print([(v["k"], v["d"], v["tin"], v["R"], len(v["c"])) for v in L])
