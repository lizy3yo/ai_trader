"""Round 153: data of the "Bitcoin 1h, 50 line" tab on the Trade by hand page ($750 a trade, wins capped at 5R). python results/round153/page.py -> page.json"""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1] / "tools"), str(H)]; sys.argv = ["x", "BTCUSD"]
import numpy as np, pandas as pd
import round153 as Z, btc as X
W = Z.U.World("BTCUSD"); m, B4, b = W.m, W.B4, W.low("1h"); O, n, nb, k4, at = m.o[b["cut"]], np.arange(b["nb"]), b["nb"], b["k4"], b["atr"]; ma = Z.sma(b["C"], 50); bk, last = Z.R.bk, Z.last
man = lambda v: str(pd.Timestamp(v).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("Asia/Manila"))[:16]  # noqa: E731
side = np.sign(B4["C"] - B4["E"][200])


def groups(d):
    """Signal candles where every rule is fine ("take") or exactly one is broken."""
    o, c, f = d * O, d * b["C"], d * ma; h, l = (b["H"], b["L"]) if d > 0 else (-b["L"], -b["H"]); body = np.minimum(o, c); live = b["ok"] & (n < nb - 1) & (b["end"] < m.n - 1)
    with np.errstate(invalid="ignore"): away, broke = last(body > f), last((body < f - .5 * at) | ~np.isfinite(f - .5 * at)); touch, near = bk(body <= f), bk((body > f) & (l <= f))
    four = (side == d)[k4] & (d * (B4["E"][20] - B4["E"][50])[k4] > 0); red, green, past = bk(c < o), c > o, c > bk(h); ok = bk(away, 2) > broke; base = live & red & green
    calm = ~(bk(body <= f, 2) | bk(body <= f, 3) | bk(body <= f, 4))
    return {"take": base & four & ok & touch & past, "four": base & ~four & ok & touch & past, "early": base & four & ok & touch & ~past, "wick": base & four & ok & near & calm & past,
            "deep": base & four & touch & past & (n - broke <= 1) & (bk(away, 2) > bk(broke, 2))}


def play(i, d, four):
    j = int(b["end"][i]); px = m.o[j] + (m.sp[j] if d > 0 else 0); dist = max((px - (b["L"][i] - at[i])) if d > 0 else (b["H"][i] + at[i] - px), .5 * at[i]); cap = min(int(np.searchsorted(m.t, m.t[j] + Z.U.CAP)), m.n - 1)
    if four: nx = np.r_[Z.F.next_true(side != d), B4["nb"]]; cap = min(cap, max(int(np.r_[B4["end"], m.n - 1][nx[min(k4[i] + 1, B4["nb"])]]), j + 1))
    r, x = Z.Q.trade(m, j, px, d, dist, cap, 5, ("", None, None)); return float(r), int(x), j, px, dist


def example(i, d, k):
    r, x, j, px, dist = play(i, d, k != "four"); bx = int(np.searchsorted(b["end"], x, "right")); a0, a1 = max(i - 22, 0), min(bx + 5, nb - 1); lim = ma - d * .5 * at
    return dict(k=k, d=d, R=round(r, 2), p=round(float(px), 1), sl=round(float(px - d * dist), 1), tp=round(float(px + 5 * d * dist), 1), s=i - a0, o=bx - a0, tin=man(m.t[j]), tout=man(m.t[x]), four=bool(side[k4[i]] == d and d * (B4["E"][20] - B4["E"][50])[k4[i]] > 0),
                c=[[round(float(v), 1) for v in (O[g], b["H"][g], b["L"][g], b["C"][g], ma[g], lim[g])] for g in range(a0, a1)])


T = pd.read_pickle(H / "BTCUSD.pkl"); g = X.run(T, "SMA 50"); G = {d: groups(d) for d in (1, -1)}
S = T[(T.tf == "1h") & T.tr & T["L:SMA 50"]]
for d in (1, -1): assert set(np.flatnonzero(G[d]["take"])) == set(S.i[S.d == d]), "must be the same signals as the tested rule"
ex = []
for k, d, ok in [("take", 1, "won"), ("take", -1, "won"), ("take", 1, "lost"), ("take", -1, "lost"), ("early", 1, ""), ("wick", 1, ""), ("deep", -1, ""), ("four", -1, "")]:
    pool = g.i[g.d == d].to_numpy() if k == "take" else np.flatnonzero(G[d][k])                    # newest first
    for i in pool[::-1]:
        e = example(int(i), d, k)
        if (e["R"] > 4.8 if ok == "won" else -1.15 < e["R"] < -.95 if ok == "lost" else e["R"] > 4.8 or -1.15 < e["R"] < -.95) and 30 <= len(e["c"]) <= 90: ex.append(e); print(k, d, e["tin"], e["tout"], e["R"], len(e["c"])); break
    else: raise SystemExit(f"no example for {k} {d} {ok}")
stat = {}
for k in G[1]: z = [750 * min(play(int(i), d, k != "four")[0], 5) for d in (1, -1) for i in np.flatnonzero(G[d][k])]; stat[k] = dict(n=len(z), win=round(100 * float(np.mean(np.array(z) > 0))), avg=round(float(np.mean(z)))); print(k, stat[k])
u = 750 * np.minimum(g.r5.to_numpy(), 5); t = g.t + pd.Timedelta(hours=7); q = pd.DataFrame(dict(y=t.dt.year, m=t.dt.month, u=u)); P = lambda f: q.pivot_table(index="y", columns="m", values="u", aggfunc=f).reindex(index=range(2017, 2027), columns=range(1, 13)).to_numpy()  # noqa: E731
months = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in P("sum")]; count = [[None if np.isnan(v) else int(v) for v in r] + [int(np.nansum(r))] for r in P("count")]; run = best = 0
for v in u: run = run + 1 if v <= 0 else 0; best = max(best, run)
out = dict(months=months, count=count, n=len(g), wins=round(100 * float((u > 0).mean())), total=int(round(u.sum())), drop=int(round(X.dd(u))), streak=best, ex=ex, stat=stat); (H / "page.json").write_text(json.dumps(out), encoding="utf-8")
print({k: v for k, v in out.items() if k not in ("ex", "months", "count", "stat")}, [r[12] for r in months]); print({d: {k: int(v.sum()) for k, v in z.items()} for d, z in G.items()})
