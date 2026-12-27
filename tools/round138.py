"""Round 138: the Breakout team on every GFT account size, and growing from the cheapest. Plan: results/ROUND138_PLAN.md. python tools/round138.py -> results/round138/"""
import itertools
import pickle
import random
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import round126 as R  # noqa: E402
OUT, G0, ND = R.Y.ROOT / "results/round138", R.G0, R.ND
NAMES = ("US100 breakout", "US500 breakout", "S&P 500 dip-buyer")
LV = {"g": (.004, .006, .0075), "c": (.0015, .002, .0025, .003), "b": (.001, .002, .003, .004)}
COL = [(k, v) for k in "gcb" for v in LV[k]]
GRID = [(COL.index(("g", a)), COL.index(("c", b)), COL.index(("b", c))) for a, b, c in itertools.product(*LV.values())]
SIZES = (5, 10, 25, 50, 100)
#            targets, day, total, days needed, cap of the first two payouts
KIND = {"2 Step": ((.08, .06), .04, .10), "1 Step": ((.10,), .03, .06), "Promo": ((.10, .05), .03, .08)}
PRICE = {("2 Step", 5): (22, 37), ("2 Step", 10): (39, 78), ("2 Step", 25): (88, 176), ("2 Step", 50): (173, 346), ("2 Step", 100): (261, 521),
         ("1 Step", 5): (48, 80), ("1 Step", 10): (70, 140), ("1 Step", 25): (120, 240), ("1 Step", 50): (170, 340), ("1 Step", 100): (287, 573), ("Promo", 100): (99, 99)}
WEEKDAY = (G0[::24].dayofweek < 5)[:ND]
A = {}


def hand():
    """R.prep(0) again, with the price / stop ratio kept for the lot size."""
    with Pool(3) as p:
        got = p.map(R.Y.trades, [(s, "ATR2") for s in R.Y.MK])
    qs = []
    for (s, _), rows, path in got:
        for (a, b, _, r, q, dist), (h, c, low, hx, _) in zip(rows, path):
            j = int(np.clip(G0.searchsorted(pd.Timestamp(a) + pd.Timedelta(hours=7), "right") - 1, 0, len(G0) - 1))
            qs.append((j, s, r - (0.07 / dist if s == "GOLD" else 0.0008 * q), q))
    return sorted(qs, key=lambda z: z[0])


def prep():
    T, H, sp = pickle.load(open(R.Y.ROOT / "results/round128/paths.pkl", "rb"))
    qs = hand()
    assert len(qs) == len(H) and all(a[0] == b[1] and a[1] == b[6] and abs(a[2] - b[5]) < 1e-9 for a, b in zip(qs, H))
    use = [(x[3], x[4], x[1], x[2], "b", x[5], x[6], x[7], x[8]) for x in T if x[0] in NAMES]
    use += [(z[1], z[2], {"GOLD": "GOLD", "BTCUSD": "BTC", "ETHUSD": "ETH"}[z[6]], 1, "gc"[z[0]], z[3], z[4], z[5], q[3]) for z, q in zip(H, qs)]
    out, live = [], {}
    for t in sorted(use, key=lambda x: x[0]):
        live[t[2]] = [y for y in live.get(t[2], []) if y[0] > t[0]]
        if any(y[1] != t[3] for y in live[t[2]]):                                # no opposite positions
            continue
        live[t[2]].append((t[1], t[3]))
        out.append(t)
    pickle.dump((out, sp), open(OUT / "trades.pkl", "wb"))


def init(size, slip):
    """Hourly closed profit, open result, open low and floating loss per risk level, as a part of the account, for the whole history."""
    tr, sp = pickle.load(open(OUT / "trades.pkl", "rb"))
    n, K, usd = len(G0) + 1, len(COL), size * 1000
    bal, op, lo, fl, cnt = (np.zeros((K, n), np.float32) for _ in range(5))
    L, skip = [], np.zeros((K, 2))
    for h0, h1, sym, d, g, v, w, r, q in tr:
        N, vmin, st = sp[sym]
        r = r - (slip if r < 0 else 0)
        for k, (g2, lev) in enumerate(COL):
            if g2 != g:
                continue
            per = N / q
            lots = np.floor(lev * usd / per / st + 1e-9) * st
            if lots < vmin:
                lots = vmin if vmin * per <= 1.5 * lev * usd else 0
            skip[k] += (lots == 0, 1)
            if not lots:
                continue
            f = lots * per / usd
            op[k, h0:h1] += f * v
            lo[k, h0:h1] += f * w
            fl[k, h0:h1] += np.minimum(f * w, 0)
            cnt[k, h0:h1] += 1
            bal[k, h1] += f * r
            fl[k, h1] += min(f * r, 0)
            L.append((k, h0, h1, f, v, w, r))
    A.clear()
    A.update(size=size, cum=np.cumsum(bal, 1, dtype=np.float64), op=op, lo=lo, fl=fl, cnt=cnt, L=L, j=np.array([x[1] for x in L]), x=np.array([x[2] for x in L]), k=np.array([x[0] for x in L]), skip=skip, day={})
    for i, (k, h0, h1, f, v, w, r) in enumerate(L):
        A["day"].setdefault((k, h1 // 24), []).append((h0, f * r))


def cut(d0, days, c):
    """Everything an account that starts on day d0 sees; trades opened before are taken out."""
    days = min(days, ND - d0)
    a, z = d0 * 24, (d0 + days) * 24
    c = list(c)
    B = (A["cum"][c, a:z] - (A["cum"][c, a - 1][:, None] if a else 0)).sum(0)
    O, X, F, N = (A[q][c, a:z].sum(0).astype(float) for q in ("op", "lo", "fl", "cnt"))
    for i in np.flatnonzero((A["j"] < a) & (A["x"] >= a) & np.isin(A["k"], c)):
        _, h0, h1, f, v, w, r = A["L"][i]
        e = min(h1, z)
        s = slice(a - h0, e - h0)
        O[:e - a] -= f * v[s]
        X[:e - a] -= f * w[s]
        F[:e - a] -= np.minimum(f * w[s], 0)
        N[:e - a] -= 1
        if h1 < z:
            B[h1 - a:] -= f * r
            F[h1 - a] -= min(f * r, 0)
    E = B + O
    low = np.minimum(B + X, E)
    q = np.arange(days) * 24
    ref = np.r_[0, np.maximum(B[q[1:] - 1], E[q[1:] - 1])]
    mn = low.reshape(-1, 24).min(1)
    cl = np.diff(np.r_[0, B[q + 23]])
    return ref - mn, mn, cl, F.reshape(-1, 24).min(1), (N.reshape(-1, 24) < .5).any(1), days


def closed(d, d0, c):
    return [r for k in c for h0, r in A["day"].get((k, d), ()) if h0 >= d0 * 24]


def exam(d0, c, kind, end):
    targets, dl, ml = KIND[kind]
    t = d0
    for g in targets:
        if t >= end:
            return "open", end
        fall, mn, cl, _, _, n = cut(t, end - t, c)
        bad = (fall >= dl) | (mn <= -ml)
        ok = (np.cumsum(cl) >= g - 1e-7) & (np.cumsum(cl >= .005 - 1e-7) >= 3)
        b, o = (int(np.argmax(z)) if z.any() else 10**6 for z in (bad, ok))
        if b <= o and b < 10**6:
            return "fail", t + b
        if o == 10**6:
            return "open", end
        t += o + 1
    return "pass", t


def funded(d0, c, kind, end, buf=0.0):
    """Payouts [(day, dollars to the user)], how it ended."""
    _, dl, ml = KIND[kind]
    size, out = A["size"] * 1000, []
    if d0 >= end:
        return out, "alive"
    promo, cap = kind == "Promo", .04 if (kind, A["size"]) == ("2 Step", 5) else .06
    fall, mn, cl, f, flat, n = cut(d0, end - d0, c)
    top = 4000 / size
    taken = acct = best = big = small = 0.0
    last = good = hits = 0
    inside = traded = False
    for d in range(n):
        if fall[d] >= dl or mn[d] - taken <= (0 if promo and out else -ml):
            return out, "lost"
        hit = f[d] <= -.01
        hits += hit and not inside
        inside = hit
        if hits >= 4:
            return out, "lost"
        g = min(cl[d], top)
        taken += cl[d] - g
        acct += g
        good += g >= .005 - 1e-7
        best = max(best, g)
        if cl[d]:
            v = closed(d0 + d, d0, c)
            if v:
                traded, big, small = True, max(big, *v), min(small, *v)
        if d - last >= 14 and good >= 4 and traded and big >= -small and flat[d] and WEEKDAY[d0 + d] and acct * size >= 100:
            if promo:
                if best > .4 * acct or acct < .02 + buf:
                    continue
                a = .02
            else:
                a = min(acct, cap) if len(out) < 2 else acct
            out.append((d0 + d, a * size * (.8, .6, .4, .2)[hits] * .97))
            gone = a if promo else acct                                          # what is over the cap is deducted
            taken += gone
            acct -= gone
            last, good, best, big, small, traded = d, 0, 0.0, 0.0, 0.0, False
    return out, "alive"


def life(d0, c, kind, months, buf=0.0):
    end = min(d0 + round(months * 30.44), ND)
    res, t = exam(d0, c, kind, end)
    p, how = funded(t, c, kind, end, buf) if res == "pass" else ([], "-")
    return res, t, p, how


def job(a):
    d0, kind, combos = a
    return [(d0, kind, c, b, res, (t - d0) / 30.44, sum(x[1] for x in p), len(p), how) for c, b in combos for res, t, p, how in [life(d0, c, kind, 24, b)]]


def tab(rows):
    d = pd.DataFrame(rows, columns="d0 kind c b res mo paid n how".split())
    d["era"] = np.where(d.d0 >= 2191, 1, 0)
    return d.groupby(["kind", "c", "b", "era"]).apply(lambda g: pd.Series(dict(ok=100 * (g.res == "pass").mean(), fail=100 * (g.res == "fail").mean(), mo=g.mo[g.res == "pass"].median(), paid=g.paid.mean(), mid=g.paid.median(), none=100 * (g.paid == 0).mean(), n=g.n.mean(), lost=100 * (g.how == "lost").mean())), include_groups=False)


def nm(c, b, size):
    u = [COL[k][1] * size * 1000 for k in c]
    return f"gold ${u[0]:g}, crypto ${u[1]:g}, index bots ${u[2]:g}" + (f", leaves {100 * b:g}%" if b else "")


def lines(a):
    """Life of each picked account for every start day of the growing test."""
    d0, kind, c, b, m = a
    return d0, life(d0, c, kind, m, b)


def one(size):
    kinds = ["2 Step", "1 Step"] + (["Promo"] if size == 100 else [])
    S = [s for s in R.START if s + 730 <= ND]
    init(size, 0.0)
    sk = " ".join(f"{k}{100 * v:g}%:{100 * a / b:.0f}" for (k, v), (a, b) in zip(COL, A["skip"]))
    t = tab(sum((job((s, k, [(c, b) for c in GRID for b in ((0, .02, .04) if k == "Promo" else (0,))])) for s in S for k in kinds), []))
    pick = {}
    for k in kinds:
        q = t.loc[k].xs(0, level="era")
        ok = q[(q.fail <= 5) & (q.lost <= 5)]
        pick[k] = (ok.paid.idxmax(), len(ok), len(q)) if len(ok) else ((q.fail + q.lost).idxmin(), 0, len(q))
    init(size, .15)
    u = tab(sum((job((s, k, [pick[k][0]])) for s in S for k in kinds), []))
    return size, sk, {k: (pick[k], [t.loc[(k, *pick[k][0], e)].to_dict() for e in (0, 1)], [u.loc[(k, *pick[k][0], e)].to_dict() for e in (0, 1)]) for k in kinds}


def lives(a):
    """Every start day of one picked account, 36 months long: exam end and payouts."""
    size, kind, c, b, slip = a
    init(size, slip)
    return (size, kind, slip), {d0: life(d0, c, kind, 36, b) for d0 in range(0, ND - 30, 1)}


def check(size):
    """A plain walk, trade by trade and hour by hour, against the fast version."""
    init(size, 0.0)
    random.seed(size)
    bad, seen = 0, {}
    for _ in range(12):
        d0, kind = random.choice(R.START[:96]), random.choice(["2 Step", "1 Step"] + (["Promo"] if size == 100 else []))
        c, (targets, dl, ml) = random.choice(GRID), KIND[kind]
        res, t = "pass", d0
        for g in targets:
            tr = [x for x in A["L"] if x[0] in c and x[1] >= t * 24]
            B, ref, good, day, i, done = 0.0, 0.0, 0, 0.0, 0, None
            live, h = [], t * 24
            while h < (d0 + 730) * 24 and not done:
                for x in [x for x in tr if x[2] == h and x[1] < h]:
                    B += x[3] * x[6]
                    day += x[3] * x[6]
                for x in [x for x in tr if x[1] == h and x[2] == h]:
                    B += x[3] * x[6]
                    day += x[3] * x[6]
                live = [x for x in tr if x[1] <= h < x[2]]
                E = B + sum(x[3] * x[4][h - x[1]] for x in live)
                lo = min(E, B + sum(x[3] * x[5][h - x[1]] for x in live))
                if ref - lo >= dl or lo <= -ml:
                    done = "fail"
                    break
                h += 1
                if h % 24 == 0:
                    good += day >= .005 - 1e-7
                    if B >= g - 1e-7 and good >= 3:
                        done = "pass"
                    day, ref = 0.0, max(B, E)
            if done != "pass":
                res = done or "open"
                break
            t = h // 24
        a = exam(d0, c, kind, d0 + 730)
        bad += a[0] != res or (res == "pass" and a[1] != t)
        seen[res] = seen.get(res, 0) + 1
    return size, bad, seen


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    L = []

    def say(s):
        print(s, flush=True)
        L.append(s)
    prep()
    with Pool(5) as p:
        ck = p.map_async(check, SIZES, chunksize=1)
        got = p.map(one, SIZES, chunksize=1)
        for s, b, seen in ck.get():
            say(f"check ${s}K: 12 random exams, different {b}, endings {seen}")
        P = {}
        for size, sk, q in got:
            say(f"=== ${size}K | skipped because the smallest lot is too big, % of trades: {sk}")
            for k, ((c, ok, n), a, u) in q.items():
                P[k, size] = c
                say(f"{k} ${size}K, ${PRICE[k, size][0]}: {nm(*c, size)} ({ok} of {n} risks safe)")
                for tag, z in (("  ", a), ("  WORSE FILLS ", u)):
                    say(tag + " | ".join(f"{e}: passed {x['ok']:.0f}%, failed {x['fail']:.0f}%, {x['mo']:.1f} months, paid ${x['paid']:,.0f} (middle ${x['mid']:,.0f}, {x['n']:.1f} payouts, never {x['none']:.0f}%), lost {x['lost']:.0f}%" for e, x in zip(("2017-22", "2023-24"), z)))
        LF = dict(p.map(lives, [(s, k, *c, sl) for (k, s), c in P.items() for sl in (0.0, .15)], chunksize=1))
    pickle.dump((P, LF), open(OUT / "lives.pkl", "wb"))
    PATHS = [[(k, 5), (k, 25), (k, 100)] for k in ("2 Step", "1 Step")] + [[(k, 10), (k, 100)] for k in ("2 Step", "1 Step")] + [[(k, 25), (k, 100)] for k in ("2 Step", "1 Step")] + [[(k, s), ("Promo", 100)] for k in ("2 Step", "1 Step") for s in (5, 10)] + [[("Promo", 100)], [("2 Step", 100)], [("1 Step", 100)], [("2 Step", 5)], [("1 Step", 5)], [("2 Step", 10)], [("1 Step", 10)]]
    for months in (24, 36):
        say(f"=== growing, {months} months from the first fee, every monthly start (all years)")
        for path in PATHS:
            for slip in (0.0, .15):
                o = []
                for d0 in [s for s in R.START if s + round(months * 30.44) <= ND]:
                    end, t, cash, ev, bought = d0 + round(months * 30.44), d0, 0.0, [], []
                    for n, (k, s) in enumerate(path):
                        if n:
                            need, run, t2 = PRICE[k, s][1], cash, None
                            for x in sorted(ev):
                                run += x[1]
                                if x[0] >= t and run >= need:
                                    t2 = x[0] + 3
                                    break
                            if t2 is None or t2 >= min(end, ND - 30):
                                break
                            cash -= need
                            t = t2
                        bought.append((t - d0) / 30.44)
                        ev += [x for x in LF[s, k, slip][t][2] if x[0] < end]
                    o.append((sum(x[1] for x in ev) + cash - PRICE[path[0]][0], len(bought), bought[-1], min([x[0] for x in ev], default=10**6) - d0))
                v = np.array(o, float)
                say(f"{'WORSE FILLS ' if slip else ''}{' > '.join(f'{k} ${s}K' for k, s in path)}: in ${PRICE[path[0]][0]}, kept after all fees average ${v[:, 0].mean():,.0f}, middle ${np.median(v[:, 0]):,.0f}, worst 10% ${np.percentile(v[:, 0], 10):,.0f}, lost money {100 * (v[:, 0] < 0).mean():.0f}%, first payout after {np.median(v[:, 3]) / 30.44:.1f} months, reached the last account {100 * (v[:, 1] == len(path)).mean():.0f}%{'' if len(path) == 1 else f', after {np.median(v[v[:, 1] == len(path), 2]) if (v[:, 1] == len(path)).any() else np.nan:.1f} months'}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
