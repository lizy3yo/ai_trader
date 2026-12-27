"""Round 139: the Breakout team on GFT Instant accounts. Plan: results/ROUND139_PLAN.md. python tools/round139.py -> results/round139/results.txt"""
import itertools
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import round138 as X  # noqa: E402
LV = {"g": (.002, .003, .004, .006), "c": (.001, .0015, .002), "b": (.0005, .001, .0015, .002, .003)}
X.COL = COL = [(k, v) for k in "gcb" for v in LV[k]]
GRID = [(COL.index(("g", a)), COL.index(("c", b)), COL.index(("b", c))) for a, b, c in itertools.product(*LV.values())]
OUT, ND, A = X.R.Y.ROOT / "results/round139", X.ND, X.A
#           total, days, consistency, split
KIND = {"HERO": (.05, 6, .15, .90), "GOAT": (.06, 5, .15, .80), "Premium": (.06, 5, None, .80), "Daily trailing": (.03, 0, None, 0), "Daily static": (.03, 0, None, 0)}
FEE = {"HERO": (17, 48, 108, 161, 296), "GOAT": (49, 76, 154, 237, 396), "Premium": (67, 148, 298, 418, 666), "Daily trailing": (58, 103, 238, 412), "Daily static": (88, 160, 387, 581)}
SIZES = X.SIZES


def view(d0, days, c):
    """Hourly balance, equity and low, daily closed, open loss with everything netted, flat hours."""
    n = min(days, ND - d0)
    a, z, c = d0 * 24, (d0 + n) * 24, list(c)
    B = (A["cum"][c, a:z] - (A["cum"][c, a - 1][:, None] if a else 0)).sum(0)
    O, W, N = (A[q][c, a:z].sum(0).astype(float) for q in ("op", "lo", "cnt"))
    for i in np.flatnonzero((A["j"] < a) & (A["x"] >= a) & np.isin(A["k"], c)):
        _, h0, h1, f, v, w, r = A["L"][i]
        e = min(h1, z)
        O[:e - a] -= f * v[a - h0:e - h0]
        W[:e - a] -= f * w[a - h0:e - h0]
        N[:e - a] -= 1
        if h1 < z:
            B[h1 - a:] -= f * r
    E = B + O
    low = np.minimum(B + W, E)
    net = np.minimum(np.minimum(W, O), 0) + np.minimum(np.diff(np.r_[0, B]), 0)
    return n, B, E, low, net.reshape(-1, 24).min(1), N.reshape(-1, 24).min(1) < .5


def life(d0, c, kind, buf=0.0):
    ml, need, cons, split = KIND[kind]
    size, daily = A["size"] * 1000, kind.startswith("Daily")
    n, B, E, low, net, flat = view(d0, 30 if daily else 730, c)
    cap, top, out = .04 if (kind, A["size"]) == ("HERO", 5) else .06, 4000 / size, []
    taken = acct = best = big = small = peak = 0.0
    last = good = 0
    lock = traded = False
    for d in range(n):
        s = slice(d * 24, d * 24 + 24)
        ref = max(B[s.start - 1], E[s.start - 1]) if d else 0.0
        if net[d] <= -.01 or (not daily and ref - low[s].min() >= .03):
            return out, d, "lost"
        if kind == "Daily static":
            bad = low[s].min() - taken <= -ml
        else:
            pk = np.maximum(np.maximum.accumulate(np.r_[peak, np.maximum(B[s], E[s]) - taken])[:-1], peak)
            bad = (low[s] - taken <= (0 if lock else np.minimum(pk - ml, 0)) + (1e-12 if not lock else 0)).any()
            peak = max(peak, (np.maximum(B[s], E[s]) - taken).max())
        if bad:
            return out, d, "lost"
        c0 = B[s.stop - 1] - (B[s.start - 1] if d else 0)
        g = min(c0, top)
        taken += c0 - g
        acct += g
        good += g >= .005 - 1e-7
        best = max(best, g)
        if c0:
            v = X.closed(d0 + d, d0, c)
            if v:
                traded, big, small = True, max(big, *v), min(small, *v)
        if not (traded and big >= -small and flat[d] and X.WEEKDAY[d0 + d]):
            continue
        if daily:
            a = min(acct - buf, .02 if kind == "Daily static" else .03)
            if d < 1 or a < .01:
                continue
            out.append(a * size * (.6, .6, .7, .7, .8)[min(len(out), 4)] * .97)
            taken += a
            acct -= a
            lock = True
        elif d - last >= 14 and good >= need and acct * size >= 100 and (not cons or best <= cons * acct):
            out.append((min(acct, cap) if len(out) < 2 else acct) * size * split * .97)
            taken += acct
            acct = peak = 0.0
        else:
            continue
        last, good, best, big, small, traded = d, 0, 0.0, 0.0, 0.0, False
    return out, n, "alive"


def one(size):
    kinds = [k for k in KIND if SIZES.index(size) < len(FEE[k])]
    S = [s for s in X.R.START if s + 730 <= ND]
    bufs = lambda k: (0, .005, .01, .02) if k.startswith("Daily") else (0,)  # noqa: E731

    def tab(jobs):
        w = pd.DataFrame([(k, c, b, int(s >= 2191), sum(p), len(p), d / 30.44, how == "lost") for k, c, b in jobs for s in S for p, d, how in [life(s, c, k, b)]], columns="k c b era paid n mo lost".split())
        w["none"] = w.paid == 0
        w["fee"] = [FEE[k][SIZES.index(size)] for k in w.k]
        w["net"], w["loss"] = w.paid - w.fee, w.paid < w.fee
        return w.groupby(["k", "c", "b", "era"])[["paid", "net", "n", "mo", "lost", "none", "loss"]].mean()
    X.init(size, 0.0)
    t = tab([(k, c, b) for k in kinds for c in GRID for b in bufs(k)])
    pick = {k: t.loc[k].xs(0, level="era").net.idxmax() for k in kinds}
    X.init(size, .15)
    u = tab([(k, *pick[k]) for k in kinds])
    return size, {k: (pick[k], [t.loc[(k, *pick[k], e)] for e in (0, 1)], [u.loc[(k, *pick[k], e)] for e in (0, 1)]) for k in kinds}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    L = []
    with Pool(5) as p:
        got = p.map(one, SIZES, chunksize=1)
    for k in KIND:
        for size, q in got:
            if k in q:
                (c, b), a, u = q[k]
                x = [COL[i][1] * size * 1000 for i in c]
                L.append(f"{k} ${size}K, ${FEE[k][SIZES.index(size)]}: gold ${x[0]:g}, crypto ${x[1]:g}, index bots ${x[2]:g}" + (f", leaves {100 * b:g}%" if b else ""))
                for tag, z in (("  ", a), ("  WORSE FILLS ", u)):
                    L.append(tag + " | ".join(f"{e}: paid ${v.paid:,.0f}, after the fee ${v.net:,.0f}, {v.n:.1f} payouts, never {100 * v.none:.0f}%, less than the fee {100 * v.loss:.0f}%, account lost {100 * v.lost:.0f}% (lasts {v.mo:.1f} months)" for e, v in zip(("2017-22", "2023-24"), z)))
    print("\n".join(L))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
