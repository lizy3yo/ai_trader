"""Round 142: "take it or skip it" examples of the gold 15m 20/50 rule for the Trade by hand page. Every skip breaks exactly one rule. python results/round142/guide.py -> guide.json, guide.txt"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools")); sys.argv = ["x", "m1"]
import round142 as V  # noqa: E402  (loader from 2015)
Z = V.Z; Q, U, X = Z.Q, Z.U, Z.T.X
W = U.World("GOLD"); m, B4, b = W.m, W.B4, W.low("15m"); O, O4, k4, nb = m.o[b["cut"]], m.o[B4["cut"]], b["k4"], b["nb"]; n = np.arange(nb)
t = m.t[np.minimum(b["end"], m.n - 1)]; hr = pd.DatetimeIndex(t).hour.to_numpy(); E, E4 = b["E"], B4["E"]
man = lambda v: str(pd.Timestamp(v).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("Asia/Manila"))[:16]  # noqa: E731
last = lambda v: np.maximum.accumulate(np.where(v, n, -1))  # noqa: E731
bk = lambda v, k=1: np.r_[np.full(k, v[0]), v[:-k]]  # noqa: E731
live = b["ok"] & (n < nb - 1) & (b["end"] < m.n - 1); hours = (hr >= 3) & (hr < 10); SHOW = {}


def rules(d):
    """{name: signal bars} where every rule is fine ("take") or exactly one is broken, and the candle to point at."""
    f, w, o, c, h, lo = d * E[20], d * E[50], d * O, d * b["C"], (b["H"] if d > 0 else -b["L"]), (b["L"] if d > 0 else -b["H"])
    bot, up = np.minimum(o, c), f > w; x = last(Z.T.S.X.crosses(up) & b["ok"]); off, past, away = last(~up), last(bot < w), last(up & (bot > f))
    trend, four = d * (B4["C"] - E4[200])[k4] > 0, d * (E4[20] - E4[50])[k4] > 0
    cross, hold = up & (x >= 0) & (off <= x), past <= x; moved = bk(away, 2) >= x; after = n - 1 > x
    red, body, green, beyond = bk(c < o), bk(bot <= f), c > o, c > bk(h); ok4, tch, conf = trend & four, red & body, green & beyond
    calm = ~(bk(bot <= f, 2) | bk(bot <= f, 3) | bk(bot <= f, 4))                                    # no body in the zone just before
    G = {"take": live & ok4 & hours & cross & hold & moved & after & tch & conf}
    G["trend"] = live & ~trend & four & hours & cross & hold & moved & after & tch & conf
    G["four"] = live & trend & ~four & hours & cross & hold & moved & after & tch & conf
    G["hours"] = live & ok4 & ~hours & cross & hold & moved & after & tch & conf
    soon = np.r_[X.F.next_true(up), nb][:nb] - n
    G["cross"] = live & ok4 & hours & ~up & bk(~up) & (bk(last(bot > f), 2) > last(up)) & tch & conf & (n - last(up) > 5)
    SHOW[d] = (soon >= 2) & (soon <= 12)                                                              # only to pick a chart that also shows the late crossover; the averages use the whole group
    G["away"] = live & ok4 & hours & cross & hold & ~moved & after & tch & conf
    G["zone"] = live & ok4 & hours & cross & hold & moved & after & red & bk(bot > f) & bk(lo <= f) & bk(lo > w) & calm & conf
    G["hold"] = live & ok4 & hours & cross & ~hold & (n - past >= 1) & (n - past <= 8) & (bk(away, 2) >= x) & after & tch & conf
    G["early"] = live & ok4 & hours & cross & hold & moved & after & tch & green & ~beyond
    G["late"] = live & ok4 & hours & cross & hold & (bk(away, 3) >= x) & (n - 2 > x) & bk(c < o, 2) & bk(bot <= f, 2) & bk(c >= o) & bk(c <= bk(h)) & green & (c > bk(h, 2))
    point = {"zone": n - 1, "hold": past, "early": n, "late": n, "cross": n, "away": n - 1}
    return {k: np.flatnonzero(v) for k, v in G.items()}, point, x


def play(i, d, k):
    """Result with the normal stop and target. (The 4h exit is left out where the 4h side is the broken rule.)"""
    j = int(b["end"][i]); px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]; dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
    end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1)
    if k != "trend": end = min(end, max(int(np.r_[B4["end"], m.n - 1][NX[d][min(k4[i] + 1, B4["nb"])]]), j + 1))
    r, y = Q.trade(m, j, px, d, dist, end, 5, ("", None, None)); return r, int(y), j, px, dist


def example(i, d, k, point, x, res):
    r, y, j, px, dist = res; bx = int(np.searchsorted(b["end"], y, "right")); up = d * (E[20] - E[50]) > 0
    cr = i + int(np.argmax(up[i:])) if k == "cross" else int(x[i]); a0, a1 = max(min(cr - 6, i - 14), i - 40, 0), min(max(bx, cr if k == "cross" else 0) + 5, nb - 1); q = int(k4[i]); v0 = q - 44
    rd = lambda z: [round(float(v), 1) for v in z]  # noqa: E731
    return dict(d=d, R=round(float(r), 2), p=round(float(px), 1), sl=round(float(px - d * dist), 1), tp=round(float(px + 5 * d * dist), 1), cr=cr - a0, s=i - a0, o=bx - a0, tin=man(m.t[j]), tout=man(m.t[y]), mark=int(point[k][i]) - a0 if k in point else None,
                c=[rd((O[g], b["H"][g], b["L"][g], b["C"][g], E[20][g], E[50][g])) for g in range(a0, a1)], c4=[rd((O4[g], B4["H"][g], B4["L"][g], B4["C"][g], E4[20][g], E4[50][g], E4[200][g])) for g in range(v0, q + 1)])


up4 = np.sign(B4["C"] - E4[200]); NX = {d: np.r_[X.F.next_true(up4 != d), B4["nb"]] for d in (1, -1)}; out, tot, L = {}, {}, []
for d in (1, -1):
    G, point, x = rules(d); T = {}
    for k, idx in G.items():
        res = {int(i): play(int(i), d, k) for i in idx}; tot.setdefault(k, []).extend((750 * (v[0] - .07 / v[4]), v[0] > 0) for v in res.values()); T[k] = []; want = [1, 1, 0] if k == "take" else [None]
        for i in idx[::-1]:
            if k == "cross" and not SHOW[d][i]: continue
            r = res[int(i)][0]; end = "win" if r > 4.5 else "loss" if -1.1 < r < -.9 else None
            slot = next((q for q, z in enumerate(want) if end and (z is None or z == (end == "win"))), None)
            if slot is None: continue
            e = example(int(i), d, k, point, x, res[int(i)])
            if 30 <= len(e["c"]) <= 90: T[k].append(e); want.pop(slot)
            if not want: break
    out["buy" if d > 0 else "sell"] = T
    s = Z.signals(b, O, live & (d * (B4["C"] - E4[200])[k4] > 0) & (d * (E4[20] - E4[50])[k4] > 0), d)["FRESH", "BODY", 1] & hours; assert set(np.flatnonzero(s)) == set(G["take"]), "must be the same signals as the tested rule"
stat = {k: dict(n=len(v), avg=round(float(np.mean([a for a, _ in v]))), win=round(100 * float(np.mean([w for _, w in v])))) for k, v in tot.items() if v}
(H / "guide.json").write_text(json.dumps(dict(ex=out, stat=stat)), encoding="utf-8")
for k, v in stat.items(): L.append(f"{k:6s} {v['n']:5d} signals, wins {v['win']}%, ${v['avg']} a trade at $750")
for s, T in out.items(): L += [f"{s} {k}: {[(e['tin'], e['R'], len(e['c'])) for e in v]}" for k, v in T.items()]
print("\n".join(L)); (H / "guide.txt").write_text("\n".join(L), encoding="utf-8")
