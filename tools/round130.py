"""Round 130: the user's 20/50 pullback and the 50/200 crossover, month by month and on a GFT 2 Step $100K. Plan: results/ROUND130_PLAN.md"""
import itertools
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round123 as S  # noqa: E402
import round127 as Q  # noqa: E402
R, F, U, H = Q.R, S.F, S.U, Q.R.Y.H
OUT = R.Y.ROOT / "results/round130"
SETS = {"P": [("GOLD", 5), ("BTCUSD", None), ("ETHUSD", None)], "P2": [("GOLD", 2), ("BTCUSD", 2), ("ETHUSD", 2)], "C": [("BTCUSD", None), ("ETHUSD", None)]}
NAME = {"P": "20/50 pullback", "P2": "20/50 pullback, 2R target", "C": "50/200 crossover"}
GRID = {"P": list(itertools.product((.0025, .005, .0075), (.0005, .001, .0015, .002, .0025))), "P2": list(itertools.product((.0025, .005, .0075), (.001, .002, .0025))), "C": [(0, c) for c in (.0005, .001, .0015, .002, .0025, .003)]}


def job(a):
    """All trades of one market for every rule: rows, and the hourly open result for the account."""
    sym, tf = a if isinstance(a, tuple) else (a, "1h")
    W = U.World(sym)
    m, B, b = W.m, W.B4, W.low(tf)
    O, k4, n, nb = m.o[b["cut"]], b["k4"], np.arange(b["nb"]), b["nb"]
    up = np.sign(B["C"] - B["E"][200])
    awake = H.manila(m.t[np.minimum(b["end"], m.n - 1)]) >= 6
    lo_, hi_ = np.datetime64("2017-01-01"), np.datetime64("2026-12-01")
    hour = (pd.DatetimeIndex(m.t) + pd.Timedelta(hours=7)).floor("h").to_numpy()
    G0, out, ex = R.G0, {}, []
    sig = {}
    for d in (1, -1):
        bad = up != d
        nx = np.r_[F.next_true(bad), B["nb"]]
        on = b["ok"] & ~bad[k4]
        y = S.signals(b, O, (20, 50), d)[0]
        for i in y[on[y]]:
            sig.setdefault("P", []).append((int(i), d, int(np.r_[B["end"], m.n - 1][nx[min(k4[i] + 1, B["nb"])]])))
        f, w = d * b["E"][50], d * b["E"][200]
        x = np.flatnonzero(S.X.crosses(f > w) & b["ok"])
        c = np.r_[False, (b["C"][1:] > b["H"][:-1]) if d > 0 else (b["C"][1:] < b["L"][:-1])]
        for x0 in x:
            for i in range(x0, min(x0 + 6, nb - 1)):
                if not f[i] > w[i]:
                    break
                if c[i]:
                    if b["ok"][i]:
                        sig.setdefault("C", []).append((i, d, m.n - 1))
                    break
    for k, target in [(k, t) for k, v in SETS.items() for s, t in v if s == sym]:
        for aw in (False, True):
            rows, free = [], -1
            for i, d, lim in sorted(sig[k[0]]):
                j = int(b["end"][i])
                if j <= free or j >= m.n - 1 or (aw and not awake[i]) or i >= nb - 1:
                    continue
                at = b["atr"][i]
                px = m.o[j] + (m.sp[j] if d > 0 else 0)
                dist = 2 * at if k == "C" else max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
                end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1, max(lim, j + 1))
                r, x = F.sim(m, j, px, d, px - d * dist, end, target, 1.0, False)
                free = x
                if not lo_ <= m.t[j] < hi_:
                    continue
                h0, h1 = int(np.clip(G0.searchsorted(pd.Timestamp(hour[j])), 0, len(G0) - 1)), int(np.clip(G0.searchsorted(pd.Timestamp(hour[x])), 0, len(G0) - 1))
                v, w = np.zeros(h1 - h0), np.zeros(h1 - h0)
                if h1 > h0:
                    q = np.clip(G0.searchsorted(pd.DatetimeIndex(hour[j:x])), h0, h1) - h0
                    g = pd.DataFrame({"g": q, "c": (m.c[j:x] - px) * d / dist, "x": ((m.l[j:x] - px) if d > 0 else (px - m.h[j:x])) / dist}).groupby("g").agg(c=("c", "last"), x=("x", "min")).reindex(range(h1 - h0))
                    v = g.c.ffill().fillna(0).to_numpy()
                    w = np.maximum(np.where(g.x.isna(), v, g.x), -1.2)
                cost = .07 / dist if sym == "GOLD" else .0008 * px / dist
                rows.append(dict(sym=sym, tin=m.t[j], tout=m.t[x], d=d, R=float(r), z=(int(sym != "GOLD"), h0, h1, v, w, float(r) - cost, sym)))
                if k == "P" and not aw and sym == "GOLD" and m.t[j] >= np.datetime64("2024-01-01"):
                    bx = int(np.searchsorted(b["end"], x, "right"))
                    f, s = d * b["E"][20], d * b["E"][50]
                    cr = i - int(np.argmax((f <= s)[:i + 1][::-1])) + 1
                    if i - cr <= 30 and bx - i <= 45:
                        a0, a1 = max(cr - 6, 0), min(bx + 5, nb - 1)
                        man = lambda t: str(pd.Timestamp(t).tz_localize("America/New_York").tz_convert("Asia/Manila"))[:16]  # noqa: E731
                        ex.append(dict(d=d, R=round(float(r), 2), p=round(px, 1), sl=round(px - d * dist, 1), tp=round(px + 5 * d * dist, 1), cr=cr - a0, s=i - a0, o=bx - a0, tin=man(m.t[j]), tout=man(m.t[x]),
                                       c=[[round(float(z), 1) for z in (O[g], b["H"][g], b["L"][g], b["C"][g], b["E"][20][g], b["E"][50][g])] for g in range(a0, a1)]))
            out[k, aw] = rows
    return sym, out, ex


def whole(a):
    d0, c = a
    res, t = Q.exam(d0, c, Q.RULE["2 Step"])
    p, how = Q.funded(t, c, Q.RULE["2 Step"], 730 - (t - d0)) if res == "pass" and t - d0 < 730 else (0.0, "none")
    f, fh = Q.funded(d0, c, Q.RULE["2 Step"])
    R.TR["c"].clear()
    return d0, c, res, (t - d0) / 30.44, p * 1e5, how, f * 1e5 / 12, fh


def main():
    L, J = [], {}

    def say(s):
        print(s, flush=True)
        L.append(s)
    with Pool(3) as p:
        got = p.map(job, ["GOLD", "BTCUSD", "ETHUSD"], chunksize=1)
    pickle.dump(sorted(sum((g[2] for g in got), []), key=lambda e: e["tin"]), open(OUT / "examples.pkl", "wb"))
    keep = {}
    for k in SETS:
        for aw in (False, True):
            rows = sum((g[1].get((k, aw), []) for g in got), [])
            d = pd.DataFrame(rows).drop(columns="z").sort_values("tin")
            v = 33 * d.R.to_numpy()
            keep[k, aw] = sorted((x["z"] for x in rows), key=lambda z: z[1])
            o = d.sort_values("tout")
            c = np.r_[0, 33 * o.R.cumsum()]
            run = best = 0
            for r in o.R:
                run = run + 1 if r <= 0 else 0
                best = max(best, run)
            per = [v[(d.tin >= a) & (d.tin < b)].sum() / n for a, b, n in (("2017", "2023", 72), ("2023", "2025", 24), ("2025", "2027", 23))]
            say(f"=== {NAME[k]}{', awake only' if aw else ''}: {len(d)} trades, at $33: total ${v.sum():,.0f} ({', '.join(f'{s} ${33 * g.R.sum():,.0f}' for s, g in d.groupby('sym'))}), $ a month {' / '.join(f'{x:.0f}' for x in per)}, wins {100 * (d.R > 0).mean():.0f}%, "
                f"losses in a row {best}, worst drop ${(np.maximum.accumulate(c) - c).max():,.0f}, best 5 trades {100 * np.sort(v)[-5:].sum() / v.sum():.0f}% of it | buys ${33 * d.R[d.d > 0].sum():,.0f}, sells ${33 * d.R[d.d < 0].sum():,.0f}")
    S24 = [s for s in R.START if s + 730 <= R.ND]
    for (k, aw), t in keep.items():
        with Pool(6, R.init, (t,)) as p:
            w = pd.DataFrame(p.map(whole, [(s, c) for s in S24 for c in GRID[k]], chunksize=len(GRID[k]) * 3), columns="s c res mo paid how f fh".split())
        w["e"] = np.where(w.s >= 2191, 1, 0)
        q = w.groupby(["c", "e"]).apply(lambda g: pd.Series(dict(paid=g.paid.mean(), none=100 * (g.paid == 0).mean(), ok=100 * (g.res == "pass").mean(), fail=100 * g.res.str.startswith("fail").mean(), mo=g.mo[g.res == "pass"].median(), lost=100 * g.how.isin(["day", "total", "guard"]).mean(),
                                                                  f=g.f.mean(), fl=100 * (g.fh != "alive").mean())), include_groups=False)
        q = {key: row for key, row in q.iterrows()}
        good = [c for c in GRID[k] if q[c, 0].fail <= 5 and q[c, 0].lost <= 5]
        say(f"--- $100K 2 Step, {NAME[k]}{', awake only' if aw else ''}: {len(good)} of {len(GRID[k])} risks within the limits in 2017-22")
        pick = max(good, key=lambda c: q[c, 0].paid) if good else None
        for c in GRID[k]:
            a, b = q[c, 0], q[c, 1]
            say(f"  {'PICK ' if c == pick else ''}gold ${c[0] * 1e5:.0f} crypto ${c[1] * 1e5:.0f}: 24 months ${a.paid:,.0f} / ${b.paid:,.0f} (nothing {a.none:.0f} / {b.none:.0f}%), passed {a.ok:.0f} / {b.ok:.0f}%, failed {a.fail:.0f} / {b.fail:.0f}%, {a.mo:.1f} / {b.mo:.1f} months | funded ${a.f:,.0f} / ${b.f:,.0f} a month, lost {a.fl:.0f} / {b.fl:.0f}%")
        if not pick:
            continue
        d = pd.DataFrame([(z[6], G := R.G0[z[2]], z[5] * 1e5 * pick[z[0]]) for z in t], columns=["sym", "t", "usd"])
        J[f"{k}{'a' if aw else ''}"] = {}
        for m, g in [("Y", d)] + [(s[0], g) for s, g in d.groupby("sym")]:
            x = g.pivot_table(index=g.t.dt.year, columns=g.t.dt.month, values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13))
            z = x.fillna(0).to_numpy().ravel()[:119]
            u = x.stack().dropna().sort_values()
            J[f"{k}{'a' if aw else ''}"][m] = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in x.to_numpy()]
            f = lambda s: ", ".join(f"{i[0]}-{i[1]:02d} {v:,.0f}" for i, v in s.items())  # noqa: E731
            say(f"    months {m}: average {z.mean():,.0f}, middle {np.median(z):,.0f}, up {(z > 0).sum()} down {(z < 0).sum()} | best {f(u[::-1][:3])} | worst {f(u[:3])} | years " + ", ".join(f"{a} {np.nansum(b):,.0f}" for a, b in zip(x.index, x.to_numpy())))
        fall, _, _, fl, _ = (R.init(t), R.daily(0, R.ND, *pick))[1]
        b = np.r_[0, np.array(pick) @ R.build(0, R.ND)[0]]
        say(f"    whole history: worst day {100 * fall.max():.2f}%, worst drop ${1e5 * (np.maximum.accumulate(b) - b).max():,.0f}, days with 1% open loss {(fl <= -.01 + 1e-12).sum()}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
    json.dump(J, open(OUT / "months.json", "w"))


if __name__ == "__main__":
    main()
