"""Round 111: riskier trades - chase strength, tight stops, quick re-entry, stacked units, 30R targets.

Plan (written before any result): results/ROUND111_PLAN.md
    python tools/round111.py [fresh]   -> results/round111/results.txt (+ trades.pkl, not for git)
"""
from __future__ import annotations

import heapq
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round109b as Q  # noqa: E402
import round110 as Y  # noqa: E402

OUT = R.ROOT / "results/round111"
SYMS = {"CRYPTO": ("BTCUSD", "ETHUSD"), "GOLD": ("GOLD",)}
ENTRIES, STYLES = ("KELT", "BRK", "SPIKE"), {"T05": 0.5, "T1": 1.0, "RE": 1.0, "PYR": 1.5}
BARS = {"30m": 48, "1h": 24, "4h": 6}
RISKS = (1, 2, 5, 10)
Z0 = pd.Timestamp("2017-01-01")
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def setup(sym, tf):
    m = R.R28.Mkt(sym)
    return m, prep(m, tf)


def prep(m, tf):
    B = (Q.make_bars if tf == "30m" else R.make_bars)(m, tf)
    C, H, Lo = B["C"], B["H"], B["L"]
    pc = np.r_[np.nan, C[:-1]]
    tr = np.fmax(H - Lo, np.fmax(np.abs(H - pc), np.abs(Lo - pc)))
    B["a"] = pd.Series(tr).ewm(alpha=1 / 24, adjust=False).mean().to_numpy()
    B["mid"] = pd.Series(C).ewm(span=24, adjust=False).mean().to_numpy()
    return B


def entries(B, tf, name, d):
    C, a, mid = B["C"], B["a"], B["mid"]
    if name == "KELT":
        on = d * (C - mid) > 2 * a
    elif name == "BRK":
        n = 20 * BARS[tf]
        lv = pd.Series(B["H"]).rolling(n).max().shift(1) if d > 0 else pd.Series(B["L"]).rolling(n).min().shift(1)
        on = d * (C - lv.to_numpy()) > 0
    else:
        on = np.r_[False, d * np.diff(C) > 2 * a[:-1]]
    on &= d * (C - mid) > 0
    sig = on & ~np.r_[False, on[:-1]]
    sig[:100] = False
    return np.flatnonzero(sig)


def scan(m, a, b, stop, d, mult, first):
    """First stop hit in minutes [a, b) -> (minute, fill) or None. `first`: minute a is the entry minute."""
    hit = (m.l[a:b] <= stop) if d > 0 else (m.h[a:b] + m.sp[a:b] * mult >= stop)
    if not hit.any():
        return None
    i = a + int(np.argmax(hit))
    if first and i == a:
        return i, stop
    return i, (min(stop, m.o[i]) if d > 0 else max(stop, m.o[i] + m.sp[i] * mult))


def campaign(m, B, k, d, style, eb, mult):
    """Signal on bar k, trend over at bar eb's open. -> (units [(in, out, R, stop / price)], last bar) or None."""
    cut, C, A, nb = B["cut"], B["C"], B["a"][k], B["nb"]
    eod = eb >= nb
    end = m.n - 1 if eod else int(cut[eb])
    dist = STYLES[style] * A
    last = min(eb, nb) - 1
    ask = lambda i: m.o[i] + m.sp[i] * mult if d > 0 else m.o[i]  # noqa: E731
    out_px = lambda: (m.c[end] if eod else m.o[end]) + (m.sp[end] * mult if d < 0 else 0.0)  # noqa: E731
    val = lambda j, x, px, f: (j, x, ((f - px) * d + m.swap(j, x, d, px)) / dist, dist / px)  # noqa: E731
    j = int(cut[k + 1])
    if j >= end or not dist > 3 * m.sp[j]:
        return None
    units = []
    if style == "PYR":
        pos, px, a, q0 = [(j, ask(j))], ask(j), j, k
        while True:
            stop = px - d * dist
            f = np.flatnonzero(d * (C[q0 + 1:last] - px) >= A) if len(pos) < 4 else ()
            q = q0 + 1 + int(f[0]) if len(f) else None
            b = int(cut[q + 1]) if q is not None else end
            h = scan(m, a, b, stop, d, mult, a == pos[-1][0])
            if h or q is None:
                x, fl = h if h else (end, out_px())
                return [val(i, x, p, fl) for i, p in pos], int(np.searchsorted(cut, x, "right")) - 1
            q0, a, px = q, b, ask(b)
            pos.append((b, px))
    for _ in range(6 if style == "RE" else 1):
        px = ask(j)
        h = scan(m, j, end, px - d * dist, d, mult, True)
        x, fl = h if h else (end, out_px())
        units.append(val(j, x, px, fl))
        kb = int(np.searchsorted(cut, x, "right")) - 1
        if not h or style != "RE":
            return units, kb
        best = np.maximum.accumulate(d * C[k:last])
        f = np.flatnonzero(d * C[kb:last] > np.r_[best[kb - 1 - k:]][:last - kb]) if kb < last else ()
        if not len(f):
            return units, last
        j = int(cut[kb + int(f[0]) + 1])
    return units, last


def run(m, B, tf, name, d, style, mult=1.0):
    across = np.flatnonzero(d * (B["C"] - B["mid"]) < 0)
    k0, out = 0, []
    for k in entries(B, tf, name, d):
        if k < k0 or k + 1 >= B["nb"]:
            continue
        q = int(np.searchsorted(across, k, "right"))
        eb = int(across[q]) + 1 if q < len(across) else B["nb"]
        c = campaign(m, B, k, d, style, eb, mult)
        if c is None:
            continue
        out.append((k, eb - k, c[0]))
        k0 = max(c[1], k + 1)
    return out


def task(a):
    sym, tf = a
    m, B = setup(sym, tf)
    T = pd.DatetimeIndex(m.t)
    res = {}
    for name in ENTRIES:
        for d in (1, -1):
            for st in STYLES:
                r1, r2 = run(m, B, tf, name, d, st), run(m, B, tf, name, d, st, 1.5)
                res[(tf, name, d, st)] = {
                    "t": [T[u[0][0]] for _, _, u in r1], "R": [sum(v[2] for v in u) for _, _, u in r1], "k": [(k, h) for k, h, _ in r1],
                    "u": [(T[i], T[x], r, q) for _, _, u in r1 for i, x, r, q in u],
                    "t2": [T[u[0][0]] for _, _, u in r2], "R2": [sum(v[2] for v in u) for _, _, u in r2]}
    return sym, float(m.c[-1]), res


def rand_job(a):
    sym, (tf, name, d, st), ks, seed, draws = a
    m, B = setup(sym, tf)
    rng = np.random.default_rng(seed)
    bt, w = B["t"], np.timedelta64(60, "D")
    res = np.full((draws, len(ks)), np.nan)
    for i, (k, h) in enumerate(ks):
        lo, hi = max(int(np.searchsorted(bt, bt[k] - w)), 100), min(int(np.searchsorted(bt, bt[k] + w)), B["nb"] - 2)
        for r in range(draws):
            k2 = int(rng.integers(lo, hi))
            c = campaign(m, B, k2, d, st, k2 + h, 1.0)
            if c:
                res[r, i] = sum(v[2] for v in c[0])
    return res


def c30(sym):
    """Round 28's stored crypto breakout trades, with the exit time of the 30R version worked out again."""
    m = R.R28.Mkt(sym)
    with open(R.ROOT / f"results/round28/today/trades_{sym}.pkl", "rb") as f:
        r = pickle.load(f)["res"]["C1"]
    out, err = [], []
    for t, d, rr, px, risk in zip(r["T"], r["d"], r["R"][:, 4], r["px"], r["risk"]):
        j = int(np.searchsorted(m.t, t))
        e = min(m.n, int(m.idx_at(t + np.timedelta64(28, "D"))) + 1)
        h = scan(m, j, e, px - d * risk, d, 1.0, True)
        tg = (m.h[j:e] >= px + 30 * risk) if d > 0 else (m.l[j:e] + m.sp[j:e] <= px - 30 * risk)
        tg[0] = False
        k = j + int(np.argmax(tg)) if tg.any() else m.n
        s = h[0] if h else m.n
        x = min(s, k, e - 1)
        fl = h[1] if x == s else (px + 30 * d * risk if x == k else m.c[x] + (m.sp[x] if d < 0 else 0))
        err.append(abs(((fl - px) * d + m.swap(j, x, d, px)) / risk - rr))
        out.append((pd.Timestamp(m.t[j]), pd.Timestamp(m.t[x]), float(rr), risk / px))
    return sym, float(m.c[-1]), out, float(np.mean(np.array(err) < 0.5))


def init_risks():
    Y.RISKS = RISKS


def money_rows(units, E, last):
    """[(sym, in, out, R, ratio)] -> round110.play rows sorted by entry."""
    day = pd.Timedelta(days=1)
    return sorted(((i - Z0) / day, (x - Z0) / day, r, q * last[s] * E[s][0], E[s][1], E[s][2]) for s, i, x, r, q in units if np.isfinite(r))


def monthly(units, rk, a="2023-01-01", z="2026-10-31"):
    bal, op, ev = 1.0, [], []
    for s, i, x, r, q in sorted(units, key=lambda v: v[1]) + [("", pd.Timestamp("2099-01-01"), pd.Timestamp("2099-01-01"), 0.0, 1)]:
        while op and op[0][0] <= i:
            t, p = heapq.heappop(op)
            bal = max(bal + p, 1e-9)
            ev.append((t, bal))
        heapq.heappush(op, (x, r * rk / 100 * bal))
    s = pd.Series([v for _, v in ev], index=[t for t, _ in ev]).resample("ME").last().ffill()
    return (s / s.shift(1).fillna(1.0) - 1)[a:z]


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        D = pd.read_pickle(f)
    else:
        with Pool(5, maxtasksperchild=2) as p:
            D = p.map(task, [(s, tf) for g in SYMS.values() for s in g for tf in BARS], chunksize=1)
        pd.to_pickle(D, f)
    last, res = {}, {}
    for s, la, r in D:
        last[s] = la
        for k, v in r.items():
            res[(s, *k)] = v
    say("Round 111: riskier trades (longs / shorts, tight stops, re-entry, stacked units). R per campaign, today's XM costs; $ = R x $33")
    surv, pos, n_all = [], 0, 0
    for g, ss in SYMS.items():
        say(f"=================== {g}: campaigns a year | avg R 2017-22 (t) / 2023-24 / 2025-26 | 1.5x spread | wins")
        for tf in BARS:
            for name in ENTRIES:
                for d in (1, -1):
                    for st in STYLES:
                        v = [res[(s, tf, name, d, st)] for s in ss]
                        F = pd.DataFrame({"t": sum((x["t"] for x in v), []), "R": sum((x["R"] for x in v), [])})
                        X = pd.DataFrame({"t": sum((x["t2"] for x in v), []), "R": sum((x["R2"] for x in v), [])})
                        F["p"], X["p"] = F.t.map(R.per_of), X.t.map(R.per_of)
                        q, q2 = [F[F.p == p].R for p in R.PER], [X[X.p == p].R.mean() for p in R.PER]
                        t = q[0].mean() / (q[0].std(ddof=1) / np.sqrt(len(q[0]))) if len(q[0]) > 2 else 0
                        av = [x.mean() for x in q]
                        n_all += 1
                        pos += all(x > 0 for x in av)
                        ok = len(q[0]) >= 100 and t >= 2 and all(x > 0 for x in av) and all(x > 0 for x in q2)
                        if ok:
                            surv.append((g, tf, name, d, st, av[0]))
                        say(f"  {tf:3} {name:5} {'buy ' if d > 0 else 'sell'} {st:3} {F.p.notna().sum() / 9.9:4.0f}/yr | {av[0]:+.2f} ({t:+.1f}) / {av[1]:+.2f} / "
                            f"{av[2]:+.2f} | {q2[0]:+.2f} / {q2[1]:+.2f} / {q2[2]:+.2f} | {100 * (F[F.p.notna()].R > 0).mean():.0f}%{'  GATE' if ok else ''}")
    say(f"  positive in all three periods: {pos} of {n_all}; pass the gate: {len(surv)}")
    say("=================== random-start control")
    jobs, own = [], []
    for i, (g, tf, name, d, st, _) in enumerate(surv):
        for s in SYMS[g]:
            jobs.append((s, (tf, name, d, st), res[(s, tf, name, d, st)]["k"], 1110 + 7 * len(jobs), 60))
            own.append(i)
    with Pool(6, maxtasksperchild=3) as p:
        rr = p.map(rand_job, jobs, chunksize=1) if jobs else []
    passed = []
    for i, sv in enumerate(surv):
        g, tf, name, d, st, av = sv
        mat = np.concatenate([rr[q] for q in range(len(jobs)) if own[q] == i], axis=1)
        v = [res[(s, tf, name, d, st)] for s in SYMS[g]]
        rs, per = np.concatenate([x["R"] for x in v]), np.array([str(R.per_of(t)) for x in v for t in x["t"]])
        b = []
        for pp in (("BUILD",), ("CHECK", "EXAM")):
            k = np.isin(per, pp)
            b.append((100 * np.mean(np.nanmean(mat[:, k], axis=1) < rs[k].mean()), np.nanmean(mat[:, k])))
        ok = b[0][0] >= 90 and b[1][0] >= 90
        say(f"  {g:6} {tf:3} {name:5} {'buy ' if d > 0 else 'sell'} {st:3}: beats {b[0][0]:3.0f}% / {b[1][0]:3.0f}% (random start makes {b[0][1]:+.2f} / {b[1][1]:+.2f}R)"
            f" -> {'PASS' if ok else 'fail'}")
        if ok:
            passed.append(sv)
    say()
    # ---------------------------------------------------------------- money
    E = {s: Y.econ(s) for s in last}
    units = lambda sv: [(s, *u) for s in SYMS[sv[0]] for u in res[(s, *sv[1:5])]["u"]]  # noqa: E731
    o = pd.read_pickle(R.ROOT / "results/round110/trades.pkl")
    o = o[o.stream.isin(Y.PACK["C"]) & np.isfinite(o.R)]
    OLD = [tuple(x) for x in o[["sym", "tin", "tout", "R", "ratio"]].itertuples(index=False)]
    with Pool(2) as p:
        cc = p.map(c30, SYMS["CRYPTO"])
    C30 = [(s, *u) for s, _, us, _ in cc for u in us]
    say("C30 exit times worked out again, trades matching round 28's R: " + ", ".join(f"{s} {100 * e:.0f}%" for s, _, _, e in cc))
    best = {}
    for sv in passed:
        if (sv[0], sv[2]) not in best or sv[5] > best[(sv[0], sv[2])][5]:
            best[(sv[0], sv[2])] = sv
    NEW = sum((units(sv) for sv in best.values()), [])
    nm = lambda sv: f"{sv[0]} {sv[1]} {sv[2]} {'buy' if sv[3] > 0 else 'sell'} {sv[4]}"  # noqa: E731
    P = {"OLD": OLD, "C30": C30, **{nm(sv): units(sv) for sv in passed}, "OLD+C30": OLD + C30}
    if passed:
        P["OLD+NEW"], P["OLD+NEW+C30"] = OLD + NEW, OLD + NEW + C30
        say("NEW = " + "; ".join(nm(sv) for sv in best.values()))
    day = lambda x: (pd.Timestamp(x) - Z0) / pd.Timedelta(days=1)  # noqa: E731
    rows = {k: money_rows(v, E, last) for k, v in P.items()}
    jobs, names = [], []
    for k, v in rows.items():
        for i, (pool, (x, y)) in enumerate(Y.POOLS.items()):
            jobs.append(([r for r in v if day(x) <= r[0] < day(y)], day(x), day(y), 1200 + i))
            names.append((k, pool))
    with Pool(8, initializer=init_risks) as p:
        odds = dict(zip(names, p.map(Y.year_odds, jobs, chunksize=1)))
    for start in Y.STARTS:
        say(f"=================== start ${start:,.0f}: one year (middle result | double | end down | bust | middle worst drop)")
        pick = None
        for k in P:
            for rk in RISKS:
                q = [odds[(k, pool)][(start, rk)] for pool in Y.POOLS]
                rp = Y.play([r for r in rows[k] if r[0] >= day("2025-01-01")], start, rk / 100)
                ok, w = all(v[3] <= 0.10 for v in q), min(v[0] for v in q)
                if ok and (pick is None or w > pick[0]):
                    pick = (w, k, rk)
                say(f"  {k:26} {rk:2d}% | " + " | ".join(f"{pool} ${v[0]:8,.0f} x2 {100 * v[1]:3.0f}% down {100 * v[2]:3.0f}% bust {100 * v[3]:3.0f}% drop "
                    f"{100 * v[4]:3.0f}% n {v[5]:4.0f}" for pool, v in zip(Y.POOLS, q)) + f" | 2025-> ${rp[0]:,.0f} (drop {100 * rp[1]:.0f}%){'  ok' if ok else ''}")
        say(f"  CHOSEN by the rule: {pick[1]} at {pick[2]}%: ${pick[0]:,.0f}" if pick else "  CHOSEN: none")
    say("=================== month by month, 2023-01 to 2026-10, $ on $1,650 at the start of the month (exact sizing)")
    for k, v in P.items():
        for rk in RISKS:
            m = monthly(v, rk)
            e = m["2025":]
            say(f"  {k:26} {rk:2d}% | up {100 * (m > 0).mean():3.0f}% | middle ${1650 * m.median():+6.0f} | best ${1650 * m.max():+7,.0f} worst ${1650 * m.min():+6.0f} | "
                f"+50% months {(m >= 0.5).sum()} of {len(m)} | 2025-26 up {100 * (e > 0).mean():3.0f}% middle ${1650 * e.median():+6.0f}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
