"""Round 156 lead: 1h gap + swing low above it, no new high, close back out of the gap. python tools/round156x.py [neigh|rand]"""
import sys, pickle
from pathlib import Path
MODE = sys.argv[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["x", "GOLD", "1h"]
import numpy as np
import pandas as pd
import round156 as G  # noqa: E402
Z, U = G.Z, G.U
G.TG = (.75, 1, 1.25, 1.5, 2, 3)


def signals(m, b, mn, gap=.1, near=1., leg=True, liqN=2, orgN=5, wait=10, buf=.1, state=1, spread=1.):
    at, cut, end, n = b["atr"], b["cut"], b["end"], b["nb"]
    rows = []
    for d in (1, -1):
        c, o = d * b["C"], d * m.o[cut]
        h, l = (b["H"], b["L"]) if d > 0 else (-b["L"], -b["H"])
        lo, sl, sh = Z.swing(-l, orgN), Z.swing(-l, liqN), Z.swing(h, orgN)
        g = np.flatnonzero((l[2:] - h[:-2]) >= gap * np.nan_to_num(at[2:], nan=1e9)) + 2
        for i in g[(g > 300) & (g < n - 5)]:
            top, bot, z = l[i], h[i - 2], min(i + 201, n - 1)
            t = l[i + 1:z] <= top
            if not t.any():
                continue
            t = i + 1 + int(np.argmax(t))
            p = sl[np.searchsorted(sl, i, "right"):np.searchsorted(sl, t - liqN)]
            if not len(p):
                continue
            st, liq = 1, l[p[-1]]
            for q in p[::-1]:
                if c[q + 1:t].max() > h[i:q + 1].max():
                    st, liq = 2, l[q]
                    break
            s = lo[np.searchsorted(lo, i) - 1]
            if (state is not None and st != state) or i - s > 200 or s + orgN > t or liq - top > near * at[t - 1]:
                continue
            s2 = np.searchsorted(sh, s) - 1
            if leg and not h[i:t].max() > h[sh[s2]]:
                continue
            for u in range(t, min(t + wait, n - 1)):
                if c[u] < bot:
                    break
                if c[u] > top and c[u] > o[u]:
                    j = int(end[u])
                    if j < m.n - 2:
                        px = m.o[j] + (m.sp[j] if d > 0 else 0)
                        dist = max(d * px - (l[s:i + 1].min() - buf * at[t - 1]), .5 * at[t - 1])
                        rows.append(dict(j=j, u=u, d=d, px=px, dist=dist, t=m.t[j], gapbar=i, liq=d * liq, top=d * top, bot=d * bot, touch=t, org=s))
                    break
    T = pd.DataFrame(rows).sort_values("j", kind="stable")
    en = np.searchsorted(m.t, T.t.to_numpy() + np.timedelta64(30, "D"))
    R = [G.multi(m, j, px, d, dist, max(int(e), j + 1)) for j, px, d, dist, e in zip(T.j, T.px, T.d, T.dist, en)]
    for tp in G.TG:
        T[f"r{tp}"], T[f"x{tp}"] = [r[tp][0] - .07 / q for r, q in zip(R, T.dist)], [r[tp][1] for r in R]
    return T.reset_index(drop=True)


def book(T, tp):
    keep, busy = [], -1
    for n, (a, x) in enumerate(zip(T.j, T[f"x{tp}"])):
        if a > busy:
            keep.append(n)
            busy = x
    return T.iloc[keep]


def line(nm, T, tp):
    q = book(T, tp)
    v, p = 750 * q[f"r{tp}"].to_numpy(), np.digitize(pd.DatetimeIndex(q.t).year, [2023, 2025])
    o = np.r_[0, v.cumsum()]
    dd = (np.maximum.accumulate(o) - o).max()
    P = [v[p == k].sum() for k in range(3)]
    y = pd.Series(v).groupby(pd.DatetimeIndex(q.t).year).sum()
    print(f"{nm:28s} {len(v):4d} trades {100 * (v > 0).mean():3.0f}% ${v.sum():8,.0f} drop {dd:7,.0f} | {P[0]:7,.0f} {P[1]:7,.0f} {P[2]:7,.0f} | years up {(y > 0).sum()}/{len(y)} {'OK' if min(P) > 0 else '--'}", flush=True)
    return min(P) > 0


def main():
    m = (W := U.World("GOLD")).m
    B = {k: U.bars(m, k, max(1, k // 3)) for k in (30, 45, 60, 90, 120)}
    T = signals(m, B[60], 60)
    if MODE == "neigh":
        pickle.dump(T, open(G.OUT / "lead.pkl", "wb"))
        ok = []
        line("LEAD 1R", T, 1)
        for tp in (.75, 1.25, 1.5, 2, 3):
            ok.append(line(f"target {tp}R", T, tp))
        for nm, k in [(f"near {x}", dict(near=x)) for x in (.5, .75, 1.5, 2, 99)] + [("no leg rule", dict(leg=False))] + [(f"gap {x}", dict(gap=x)) for x in (0, .05, .2, .3)] + [(f"swing low {x}", dict(liqN=x)) for x in (1, 3)] + \
                [(f"leg swing {x}", dict(orgN=x)) for x in (3, 4, 7, 10)] + [(f"wait {x}", dict(wait=x)) for x in (1, 3, 5, 20)] + [(f"stop room {x}", dict(buf=x)) for x in (0, .25, .5, 1)]:
            ok.append(line(nm, signals(m, B[60], 60, **k), 1))
        for k in (30, 45, 90, 120):
            ok.append(line(f"chart {k}m", signals(m, B[k], k), 1))
        print("neighbours up in all three periods:", sum(ok), "of", len(ok))
        line("with the break (his rule)", signals(m, B[60], 60, state=2), 1)
        line("either", signals(m, B[60], 60, state=None), 1)
        for x in (1.5, 2):
            m.sp = m.sp * (x if x == 1.5 else 2 / 1.5)
            line(f"{x}x spread", signals(m, B[60], 60), 1)
    else:
        b, q = B[60], book(T, 1)
        B4 = W.B4
        e = b["end"][:-1]
        k4 = np.searchsorted(B4["end"], e, "right") - 1
        tr = np.sign(B4["C"] - B4["E"][200])[np.maximum(k4, 0)]
        yr, at = pd.DatetimeIndex(m.t[e]).year.to_numpy(), b["atr"][:-1]
        rng, v = np.random.default_rng(4), 750 * q.r1.to_numpy()
        ia = q.u.to_numpy()
        G.TG = (1,)
        print("with / against the 4h 200 EMA:", {k: (len(g), round(750 * g.r1.mean()), round(100 * (g.r1 > 0).mean())) for k, g in q.groupby(tr[np.searchsorted(e, q.j.to_numpy())] == q.d.to_numpy())}, "buys / sells", {k: (len(g), round(750 * g.r1.mean()), round(100 * (g.r1 > 0).mean())) for k, g in q.groupby("d")})
        for nm, same in (("side, year", False), ("side, year, 4h side", True)):
            res = np.zeros((40, len(q)))
            for a in range(len(q)):
                d, y = q.d.iloc[a], pd.Timestamp(q.t.iloc[a]).year
                z = (yr == y) & np.isfinite(at)
                if same:
                    z &= tr == tr[np.searchsorted(e, q.j.iloc[a])]
                for w, i in enumerate(rng.choice(np.flatnonzero(z), 40)):
                    j = int(e[i]); px = m.o[j] + (m.sp[j] if d > 0 else 0); dist = q.dist.iloc[a] / b["atr"][ia[a]] * at[i]
                    res[w, a] = 750 * (G.multi(m, j, px, d, dist, max(int(np.searchsorted(m.t, m.t[j] + np.timedelta64(30, "D"))), j + 1))[1][0] - .07 / dist)
            sim = np.array([res[rng.integers(0, 40, len(q)), np.arange(len(q))].mean() for _ in range(5000)])
            print(f"random entries, same {nm}: ${res.mean():.0f} each ({100 * (res > 0).mean():.0f}% wins), real ${v.mean():.0f}; beats {100 * (v.mean() > sim).mean():.1f}%")


main()
