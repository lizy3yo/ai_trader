"""Round 128: the ten bots alone (T), with the three by-hand setups (D), or with the setups in place of the three similar bots (S), on GFT $100K rules hour by hour.
Plan: results/ROUND128_PLAN.md.  python tools/round128.py prep | run | check"""
import itertools
import pickle
import random
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round127 as Q  # noqa: E402
R = Q.R
Z = R.Y.Z
OUT = R.Y.ROOT / "results/round128"
LEV = (.0005, .001, .0015, .002, .0025, .003, .004, .005)
COMBO = [("T", 0, 0, r) for r in LEV] + [(s, g, c, r) for s in "DS" for g, c, r in itertools.product((.004, .006, .0075), (.001, .0015, .002), (.0005, .001, .0015, .002, .003))]
SAME = ("Gold trend", "BTC Keltner", "ETH Keltner")
XM = {"GOLD": "GOLD", "US500": "US500Cash", "US100": "US100Cash", "JP225": "JP225Cash", "BTC": "BTCUSD", "ETH": "ETHUSD"}
W, C = {}, {}


def hidx(t, side="right"):
    return int(np.clip(R.G0.searchsorted(pd.Timestamp(t) + pd.Timedelta(hours=7), side) - 1, 0, len(R.G0) - 1))


def breakout(sym):
    """tools/vbo_multi.py's bot-fill rule again, now with the entry and exit minute."""
    sys.path.insert(0, str(R.Y.ROOT))
    import tools.vbo_multi as V
    days, unit, prev, _ = V.load(sym)
    out = []
    for n, x in enumerate(days):
        if not (np.isfinite(unit[n]) and np.isfinite(prev[n])) or unit[n] <= 0 or x["date"] < pd.Timestamp("2017-01-01"):
            continue
        sp, o0 = x["sp"], x["o"][0]
        hl, hs = np.flatnonzero(x["h"] + sp >= o0 + .5 * prev[n]), np.flatnonzero(x["l"] <= o0 - .5 * prev[n])
        a, b = (hl[0] if len(hl) else 10**9), (hs[0] if len(hs) else 10**9)
        if a == b or min(a, b) + 1 >= len(x["o"]):
            continue
        d, j = (1, a + 1) if a < b else (-1, b + 1)
        px = x["o"][j] + (sp[j] if d > 0 else 0)
        stop = max(px - 2 * unit[n], o0) if d > 0 else min(px + 2 * unit[n], o0 + sp[j])
        if px == stop:
            continue
        bad = np.flatnonzero(x["l"][j + 1:] <= stop) if d > 0 else np.flatnonzero(x["h"][j + 1:] + sp[j + 1:] >= stop)
        e = j + 1 + bad[0] if len(bad) else len(x["o"]) - 1
        ex = (min(stop, x["o"][e]) if d > 0 else max(stop, x["o"][e] + sp[e])) if len(bad) else x["c"][-1] + (sp[-1] if d < 0 else 0)
        out.append((x["date"], j, e, d, (ex - px) * d / abs(px - stop)))
    return out


def paths(sym):
    """Every bot trade in one market: (name, sym, dir, first hour, exit hour, hourly close R, hourly low R, net R, notional per $1, path end - R)."""
    T = [t for t in Z.G.income_system() + Z.G.gold_bot() + Z.Q.adds() if t[3] == sym and t[1] > pd.Timestamp("2017-01-01").value and t[0] >= pd.Timestamp("2017-01-01").value]
    m = R.Y.H.R.R28.Mkt(XM[sym])
    real, bad = {}, 0
    if sym in ("US100", "US500"):
        for (date, j, e, d, r) in breakout(XM[sym]):
            real[date] = (j, e, d, r)
    hour = (pd.DatetimeIndex(m.t) + pd.Timedelta(hours=7)).floor("h").to_numpy()
    out = []
    for a, b, name, s, d, r, q, cl in T:
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        if name.endswith("breakout"):
            j, e, d2, r2 = real.get(a.normalize(), (0, 0, 0, 9))
            bad += d2 != d or abs(r2 - r) > 1e-6
            a, b = a.normalize() + pd.Timedelta(minutes=570 + int(j)), a.normalize() + pd.Timedelta(minutes=570 + int(e))
        i, k = int(np.searchsorted(m.t, a.to_datetime64())), int(np.searchsorted(m.t, b.to_datetime64()))
        k = min(max(k, i), m.n - 1)
        px = m.o[i] + (m.sp[i] if d > 0 else 0)
        dist = px / q
        h0, h1 = hidx(a), hidx(b)
        v, w = np.zeros(h1 - h0), np.zeros(h1 - h0)
        if h1 > h0 and k > i:
            g = np.clip(R.G0.searchsorted(pd.DatetimeIndex(hour[i:k])), h0, h1) - h0
            f = pd.DataFrame({"g": g, "c": (m.c[i:k] - px) * d / dist, "x": ((m.l[i:k] - px) if d > 0 else (px - m.h[i:k])) / dist}).query(f"g < {h1 - h0}").groupby("g").agg(c=("c", "last"), x=("x", "min")).reindex(range(h1 - h0))
            v = f.c.ffill().fillna(0).to_numpy()
            w = np.where(f.x.isna(), v, f.x)
        out.append((name, s, d, h0, h1, np.maximum(v, -1.2), np.maximum(w, -1.2), r, q, (m.o[k] - px) * d / dist - r))   # a stop ends the trade, so the open loss cannot be deeper
    return out, bad


def prep():
    with Pool(4) as p:
        got = p.map(paths, ["GOLD", "BTC", "ETH", "US100", "US500", "JP225"], chunksize=1)
    T, L = [x for g, _ in got for x in g], []
    L.append(f"index breakout trades that differ from the stored list: {sum(b for _, b in got)}")
    for n in sorted({x[0] for x in T}):
        e = np.array([x[9] for x in T if x[0] == n])
        L.append(f"  {n:20} {len(e):5} trades from 2017, sum {sum(x[7] for x in T if x[0] == n):7.1f}R | price path at the exit minus recorded result: middle {np.median(e):+.2f}R, 5-95% {np.percentile(e, 5):+.2f} to {np.percentile(e, 95):+.2f}R")
    print("\n".join(L))
    (OUT / "prep.txt").write_text("\n".join(L), encoding="utf-8")
    pickle.dump((T, R.prep(0.0), Z.specs()), open(OUT / "paths.pkl", "wb"))


def init(slip):
    """W[set] = trades as (column, first hour, exit hour, close, low, R, sym); columns: 0 gold setup, 1 crypto setups, 2.. the bots at each risk level with real lots."""
    T, hand, sp = pickle.load(open(OUT / "paths.pkl", "rb"))
    bots = [(x[3], x[4], x[1], x[2], 2, x) for x in T]
    mine = [(z[1], z[2], {"GOLD": "GOLD", "BTCUSD": "BTC", "ETHUSD": "ETH"}[z[6]], 1, z[0], z) for z in hand]
    for s in "TDS":
        use = sorted([b for b in bots if s != "S" or b[5][0] not in SAME] + (mine if s != "T" else []), key=lambda x: x[0])
        out, live, skipped = [], {}, 0
        for h0, h1, sym, d, col, x in use:
            live[sym] = [y for y in live.get(sym, []) if y[0] > h0]
            if any(y[1] != d for y in live[sym]):
                skipped += 1
                continue
            live[sym].append((h1, d))
            if col < 2:
                out.append((col, h0, h1, x[3], x[4], x[5] - (slip if x[5] < 0 else 0), sym))
                continue
            r = x[7] - (slip if x[7] < 0 else 0)
            n, vmin, st = sp[sym]
            for k, lev in enumerate(LEV):
                usd, per = lev * 1e5, n / x[8]
                lots = np.floor(usd / per / st + 1e-9) * st
                if lots < vmin:
                    lots = vmin if vmin * per <= 1.5 * usd else 0
                if lots:
                    f = lots * per / usd
                    out.append((2 + k, h0, h1, x[5] * f, x[6] * f, r * f, sym))
        W[s] = out, np.array([z[1] for z in out]), skipped
    C.clear()
    R.daily = daily


def build(s, d0, days):
    if (s, d0, days) not in C:
        t, first, _ = W[s]
        n, K = min(days, R.ND - d0) * 24, 2 + len(LEV)
        bal, op, lo, fl, ev = np.zeros((K, n + 1)), np.zeros((K, n)), np.zeros((K, n)), np.zeros((K, n)), []
        end = d0 * 24 + n
        for i in range(np.searchsorted(first, d0 * 24), len(t)):
            c, j, x, v, w, r, _ = t[i]
            if j >= end:
                break
            a, b = j - d0 * 24, min(x - d0 * 24, n)
            op[c, a:b] += v[:b - a]
            lo[c, a:b] += w[:b - a]
            fl[c, a:b] += np.minimum(w[:b - a], 0)
            if x < end:
                bal[c, b] += r
                fl[c, b] += min(r, 0.0)
                ev.append((b // 24, c, r))
        C[s, d0, days] = np.cumsum(bal[:, :n], 1), op, lo, fl, ev
    return C[s, d0, days]


def daily(d0, days, s, g, c, r):
    bal, op, lo, fl, ev = build(s, d0, days)
    w = np.zeros(2 + len(LEV))
    w[0], w[1] = g, c
    if r:
        w[2 + LEV.index(r)] = r
    q = np.flatnonzero(w)
    B, O, X, F = (w[q] @ z[q] for z in (bal, op, lo, fl))
    E, low, n = B + O, np.minimum(B + X, B + O), len(B) // 24
    k = np.arange(n) * 24
    ref = np.r_[0, np.maximum(B[k[1:] - 1], E[k[1:] - 1])]
    mn = np.minimum.reduceat(low, k)
    ev = [(e[0], w[e[1]] * e[2]) for e in ev if w[e[1]]]
    cl = np.bincount([e[0] for e in ev], [e[1] for e in ev], n) if ev else np.zeros(n)
    return ref - mn, mn, cl, np.minimum.reduceat(F, k), ev


def job(a):
    """First 24 months from buying for every risk; and 12 months funded for the chosen ones."""
    d0, combos, full = a
    o = []
    for n in Q.RULE:
        for c in combos:
            res, t = Q.exam(d0, c, Q.RULE[n])
            paid, how = Q.funded(t, c, Q.RULE[n], 730 - (t - d0)) if res == "pass" and t - d0 < 730 else (0.0, "none")
            o.append((d0, n, c, res, (t - d0) / 30.44, paid * 1e5, how) + (Q.funded(d0, c, Q.RULE[n]) if full else (0, "")))
    C.clear()
    return o


def nm(c):
    return ("ten bots" if c[0] == "T" else "ten bots + 3 setups" if c[0] == "D" else "7 bots + 3 setups") + f" | bots ${c[3] * 1e5:.0f}" + ("" if c[0] == "T" else f", gold ${c[1] * 1e5:.0f}, crypto ${c[2] * 1e5:.0f}")


def table(d):
    d["era"] = np.where(d.d0 >= 2191, 1, 0)
    return d.groupby(["n", "c", "era"]).apply(lambda g: pd.Series(dict(paid=g.paid.mean(), mid=g.paid.median(), none=100 * (g.paid == 0).mean(), ok=100 * (g.res == "pass").mean(), fail=100 * g.res.str.startswith("fail").mean(),
                                                                          mo=g.mo[g.res == "pass"].median(), lost=100 * g.how.isin(["day", "total", "guard"]).mean(), f12=g.f.mean() * 1e5 / 12, flost=100 * (~g.fh.isin(["alive", ""])).mean())), include_groups=False)


COLS = ["d0", "n", "c", "res", "mo", "paid", "how", "f", "fh"]


def run():
    S24 = [s for s in R.START if s + 730 <= R.ND]
    L = []

    def say(s):
        print(s, flush=True)
        L.append(s)

    def line(t, n, c):
        a, b = t.loc[(n, c, 0)], t.loc[(n, c, 1)]
        return f"{n} {nm(c)}: first 24 months ${a.paid:,.0f} / ${b.paid:,.0f} (middle ${a.mid:,.0f} / ${b.mid:,.0f}, nothing {a.none:.0f} / {b.none:.0f}%), passed {a.ok:.0f} / {b.ok:.0f}%, failed {a.fail:.0f} / {b.fail:.0f}%, {a.mo:.1f} / {b.mo:.1f} months, funded lost {a.lost:.0f} / {b.lost:.0f}%"
    with Pool(6, init, (0.0,)) as p:
        t = table(pd.DataFrame(sum(p.map(job, [(s, COMBO, False) for s in S24], chunksize=2), []), columns=COLS))
        pick = []
        for n in Q.RULE:
            for s in "TDS":
                q = [c for c in COMBO if c[0] == s]
                ok = [c for c in q if t.loc[(n, c, 0)].fail <= 5 and t.loc[(n, c, 0)].lost <= 5]
                say(f"=== {n}, set {s}: {len(ok)} of {len(q)} risks stay within the limits in 2017-22")
                for c in (q if s == "T" else sorted(ok, key=lambda c: -t.loc[(n, c, 0)].paid)[:6]):
                    say("  " + line(t, n, c))
                if ok:
                    pick.append((n, max(ok, key=lambda c: t.loc[(n, c, 0)].paid)))
                    say("  PICK " + nm(pick[-1][1]))
        t.reset_index().assign(c=lambda x: x.c.map(nm)).round(1).to_csv(OUT / "grid.csv", index=False)
        cs = list(dict.fromkeys(c for _, c in pick))
        u = table(pd.DataFrame(sum(p.map(job, [(s, cs, True) for s in S24], chunksize=2), []), columns=COLS))
    with Pool(6, init, (0.15,)) as p:
        x = table(pd.DataFrame(sum(p.map(job, [(s, cs, True) for s in S24], chunksize=2), []), columns=COLS))
    init(0.0)
    say("=== the picks (2017-22 / 2023-24 starts)")
    for n, c in pick:
        for lab, z in (("", u), ("STRESS ", x)):
            a, b = z.loc[(n, c, 0)], z.loc[(n, c, 1)]
            say(f"  {lab}{line(z, n, c)} | 12 months funded ${a.f12:,.0f} / ${b.f12:,.0f} a month, lost {a.flost:.0f} / {b.flost:.0f}%")
        fall, mn, cl, f, ev = daily(0, R.ND, *c)
        k = np.zeros(2 + len(LEV))
        k[0], k[1], k[2 + LEV.index(c[3])] = c[1:]
        b = np.r_[0, k @ build(c[0], 0, R.ND)[0]]                                # by closing hour (the first version added trades in opening order)
        say(f"    whole history: worst day {100 * fall.max():.2f}%, worst drop ${1e5 * (np.maximum.accumulate(b) - b).max():,.0f}, open loss of 1% on {(f <= -.01 + 1e-12).sum()} days, total ${1e5 * b[-1]:,.0f}; opposite trades skipped {W[c[0]][2]}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
    pickle.dump(pick, open(OUT / "pick.pkl", "wb"))


def check():
    src = (R.Y.ROOT / "results/round126/check.py").read_text(encoding="utf-8").split("if __name__")[0].replace("T[k:k + 9]", "T[k:k + 40]")
    K1 = {"__file__": str(R.Y.ROOT / "results/round126/check.py")}
    K2 = dict(K1)
    exec(src, K1)                                                                # 2 Step: 4% / 10%
    exec(src.replace(">= .04:", ">= .03:").replace("<= -.10", "<= -.06"), K2)    # 1 Step: 3% / 6%
    old = R.daily
    init(0.0)
    T, hand, _ = pickle.load(open(OUT / "paths.pkl", "rb"))
    random.seed(3)
    bad, kinds = [0, 0, 0], {}
    for _ in range(60):
        s, n, c = random.choice(R.START), random.choice(list(Q.RULE)), random.choice(COMBO)
        w = {0: c[1], 1: c[2], 2 + LEV.index(c[3]): c[3]}
        t = [(0, z[1], z[2], z[3] * w[z[0]], z[4] * w[z[0]], z[5] * w[z[0]]) for z in W[c[0]][0] if w.get(z[0])]
        walk = (K1 if n == "2 Step" else K2)["walk"]
        a, d, res = Q.exam(s, c, Q.RULE[n]), s, "pass"
        for tg in Q.RULE[n][0]:
            left = 730 - (d - s)
            if left < 30 or d >= R.ND - 30:
                res = "open"
                break
            res, x = walk(t, d, 1, 1, "exam", tg, left)
            if res != "pass":
                break
            d = x + 1
        bad[0] += a[0] != res or (res == "pass" and a[1] != d)
        f, g = Q.funded(s, c, Q.RULE[n]), walk(t, s, 1, 1, "funded", days=365)
        bad[1] += f[1] != g[1] or abs(f[0] - g[0]) > 1e-9
        for k in (a[0], f[1]):
            kinds[k] = kinds.get(k, 0) + 1
        # the setups alone (no bots, no skipped trades) against round 127
        c2, o = random.choice([c for c in Q.COMBO if all(c)]), []
        R.TR.clear()
        R.init(hand)
        R.daily = old
        o.append((Q.exam(s, c2, Q.RULE[n]), Q.funded(s, c2, Q.RULE[n])))
        R.daily = daily
        keep = W["D"]
        W["D"] = hand, np.array([z[1] for z in hand]), 0
        C.clear()
        o.append((Q.exam(s, ("D", *c2, 0), Q.RULE[n]), Q.funded(s, ("D", *c2, 0), Q.RULE[n])))
        bad[2] += o[0][0] != o[1][0] or o[0][1][1] != o[1][1][1] or abs(o[0][1][0] - o[1][1][0]) > 1e-9
        W["D"] = keep
        C.clear()
    s = f"60 random starts, sets and risks: exam different {bad[0]}, funded different {bad[1]}, setups alone against round 127 different {bad[2]}; endings seen {kinds}"
    print(s)
    (OUT / "check.txt").write_text(s, encoding="utf-8")


if __name__ == "__main__":
    {"prep": prep, "run": run, "check": check}[sys.argv[1]]()
