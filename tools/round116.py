"""Round 116: every EMA crossover, EMA-touch entries, 9-point confluence score. Plan: results/ROUND116_PLAN.md
    python tools/round116.py [fresh]  -> results/round116/results.txt (+ trades.pkl, not for git)
"""
from __future__ import annotations

import itertools
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round99b as K  # noqa: E402
import round105 as Z  # noqa: E402
import round112 as A  # noqa: E402
import round113 as Q  # noqa: E402

OUT = R.ROOT / "results/round116"
EMAS = (5, 8, 9, 10, 13, 20, 21, 34, 50, 89, 100, 144, 200)
PAIRS = [(a, b) for a, b in itertools.combinations(EMAS, 2)]
TPAIRS = [(8, 21), (9, 21), (20, 50), (50, 200)]
TFS = ("1h", "4h", "D")
WARM = 260
CROSS = list(itertools.product(range(len(PAIRS)), ("X", "2R")))
TOUCH = list(itertools.product(range(len(TPAIRS)), ("fast", "slow"), (1.5, 3.0), (0, 4, 6, 8), ("2R", "RIDE")))
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def bars(m, tf):
    B = R.make_bars(m, tf)
    H, Lo, C = B["H"], B["L"], B["C"]
    O = m.o[B["cut"]]
    pc = np.r_[np.nan, C[:-1]]
    B["atr"] = pd.Series(np.fmax(H, pc) - np.fmin(Lo, pc)).rolling(14).mean().to_numpy()
    B["E"] = {n: A.ema(C, n) for n in EMAS}
    d = np.diff(C, prepend=np.nan)
    rs = Z.wilder(np.where(d > 0, d, 0.0), 14) / np.maximum(Z.wilder(np.where(d < 0, -d, 0.0), 14), 1e-12)
    rsi = 100 - 100 / (1 + rs)
    up, dn = np.r_[0, np.diff(H)], np.r_[0, -np.diff(Lo)]
    tr = np.fmax(H, pc) - np.fmin(Lo, pc)
    atw = Z.wilder(np.nan_to_num(tr), 14)
    pdi = 100 * Z.wilder(np.where((up > dn) & (up > 0), up, 0.0), 14) / np.maximum(atw, 1e-12)
    mdi = 100 * Z.wilder(np.where((dn > up) & (dn > 0), dn, 0.0), 14) / np.maximum(atw, 1e-12)
    adx = Z.wilder(100 * np.abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-12), 14)
    tr3, _, dy = Q.condition(m, B, "4h" if tf == "4h" else "1h") if tf != "D" else (Q.three(A.score(B)), None, np.r_[0, Q.three(A.score(B))[:-1]])
    rng = np.maximum(H - Lo, 1e-12)
    pos = (C - Lo) / rng
    lo50, hi50 = A.back(A.roll(Lo, 50, "min"), 1), A.back(A.roll(H, 50, "max"), 1)
    lo10, lo20 = A.roll(Lo, 10, "min"), A.back(A.roll(Lo, 20, "min"), 10)
    hi10, hi20 = A.roll(H, 10, "max"), A.back(A.roll(H, 20, "max"), 10)
    mins = ((m.t[B["cut"]] - m.t[B["cut"]].astype("datetime64[D]")) / np.timedelta64(1, "m")).astype(int)
    sess = (mins >= 180) & (mins < 720) if not m.sym.endswith("USD") or m.sym in R.FX else np.ones(B["nb"], bool)
    if tf == "D":
        sess = np.ones(B["nb"], bool)
    a = B["atr"]
    conf = {}
    for s in (1, -1):
        f = [tr3 == s, s * (C - B["E"][200]) > 0, dy == s, s * (rsi - 50) > 0, adx >= 25, (pos >= 2 / 3) if s > 0 else (pos <= 1 / 3),
             (C - lo50 <= 1.5 * a) if s > 0 else (hi50 - C <= 1.5 * a), (lo10 > lo20) if s > 0 else (hi10 < hi20), sess]
        conf[s] = np.sum([np.nan_to_num(x).astype(bool) for x in f], axis=0)
    B["conf"] = conf
    return B


def run(m, B, ent, d, dist_atr, tgt, ex):
    """Market entry at the next bar's open; one at a time; stop dist_atr x ATR, optional target; exit mask -> next open."""
    cut, nb, a = B["cut"], B["nb"], B["atr"]
    ent = np.flatnonzero(ent & (np.arange(nb) >= WARM) & np.isfinite(a) & (a > 0) & (np.arange(nb) < nb - 1))
    nxt = Q.A.np.minimum.accumulate(np.where(ex, np.arange(nb), nb)[::-1])[::-1] if ex is not None else None
    rows, k0 = [], WARM
    while True:
        p = int(np.searchsorted(ent, k0))
        if p >= len(ent):
            break
        k = int(ent[p])
        eb = min(int(nxt[k + 1]) + 1, nb) if k + 1 < nb else nb
        eod = eb >= nb
        j, end = int(cut[k + 1]), (m.n - 1 if eod else int(cut[eb]))
        r1, x = R.sim(m, j, end, d, dist_atr * a[k], tgt, 1.0, eod)
        r15, _ = R.sim(m, j, end, d, dist_atr * a[k], tgt, 1.5, eod)
        rows.append((k, d, r1, r15, m.t[j], m.t[x], dist_atr))
        k0 = max(int(np.searchsorted(cut, x, "right")) - 1 if x < end else eb - 1, k + 1)
    return rows


def task(sym):
    m = A.R.R28.Mkt(sym)
    m.sym = sym
    out = []
    for tf in TFS:
        B = bars(m, tf)
        C, Lo, H, E = B["C"], B["L"], B["H"], B["E"]
        for g, (pi, ex) in enumerate(CROSS):
            f, s = E[PAIRS[pi][0]], E[PAIRS[pi][1]]
            above = f > s
            for d in (1, -1):
                st = above if d > 0 else ~above
                ent = st & ~np.r_[True, st[:-1]]
                back = ~st
                rows = run(m, B, ent, d, 3.0 if ex == "X" else 1.5, None if ex == "X" else 2.0, back)
                out += [(sym, tf, "C", g) + r for r in rows]
        for g, (pi, which, stop, need, ex) in enumerate(TOUCH):
            fa, sl = TPAIRS[pi]
            e = E[fa] if which == "fast" else E[sl]
            for d in (1, -1):
                trend = (E[fa] > E[sl]) if d > 0 else (E[fa] < E[sl])
                touch = ((Lo <= e) & (C > e)) if d > 0 else ((H >= e) & (C < e))
                ent = trend & touch & (B["conf"][d] >= need)
                quit_ = (C < E[sl]) if d > 0 else (C > E[sl])
                rows = run(m, B, ent, d, stop, 2.0 if ex == "2R" else None, quit_)
                out += [(sym, tf, "T", g) + r for r in rows]
    print(f"  {sym}: {len(out):,} trades", flush=True)
    return out


def name(kind, g):
    if kind == "C":
        (a, b), ex = PAIRS[CROSS[g][0]], CROSS[g][1]
        return f"cross {a}/{b} {ex}"
    pi, w, st, need, ex = TOUCH[g]
    return f"touch {TPAIRS[pi][0]}/{TPAIRS[pi][1]} {w} stop{st} conf>={need} {ex}"


def rand_group(a):
    """One market + bar size loaded once, many settings."""
    sym, tf, items = a
    m = A.R.R28.Mkt(sym)
    m.sym = sym
    B = bars(m, tf)
    print(f"  random {sym} {tf}: {len(items)} settings", flush=True)
    return [((kind, g), rand_job(m, B, kind, g, T, seed)) for kind, g, T, seed in items]


def rand_job(m, B, kind, g, T, seed):
    """20 runs: each trade moved to a random bar (same tf, side, stop, exit rule); one twin per trade."""
    rng = np.random.default_rng(seed)
    E, C = B["E"], B["C"]
    nb = B["nb"]
    ok = np.flatnonzero((np.arange(nb) >= WARM) & np.isfinite(B["atr"]) & (np.arange(nb) < nb - 2))
    if kind == "C":
        pi, ex = CROSS[g]
        sl_, tgt, dist = PAIRS[pi][1], (None if ex == "X" else 2.0), (3.0 if ex == "X" else 1.5)
        quit_ = {1: ~(E[PAIRS[pi][0]] > E[sl_]), -1: E[PAIRS[pi][0]] > E[sl_]}
    else:
        pi, w, dist, need, ex = TOUCH[g]
        sl_, tgt = TPAIRS[pi][1], (2.0 if ex == "2R" else None)
        quit_ = {1: C < E[sl_], -1: C > E[sl_]}
    nxt = {d: np.minimum.accumulate(np.where(quit_[d], np.arange(nb), nb)[::-1])[::-1] for d in (1, -1)}
    res = []
    for run_ in range(20):
        for d, per in T:
            k = int(rng.choice(ok))
            eb = min(int(nxt[d][k + 1]) + 1, nb)
            eod = eb >= nb
            j, end = int(B["cut"][k + 1]), (m.n - 1 if eod else int(B["cut"][eb]))
            res.append((run_, per, R.sim(m, j, end, d, dist * B["atr"][k], tgt, 1.0, eod)[0]))
    return res


def line(nm, g):
    r = {p: R.st_(g[g.per == p].R) for p in R.PER}
    r15 = [g[g.per == p].R15.mean() for p in R.PER]
    ok = bool(r["BUILD"][0] >= 100 and r["BUILD"][2] >= 2 and all(v[1] > 0 for v in r.values()) and all(v > 0 for v in r15))
    return ok, f"  {nm:44} | " + " / ".join(f"n{v[0]:5d} ${v[1] * R.DOL:+6.2f} t{v[2]:+5.1f}" for v in r.values()) + " | 1.5x " + " / ".join(f"${v * R.DOL:+.2f}" for v in r15)


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(5) as p:
            df = pd.DataFrame([r for part in p.map(task, R.MARKETS, chunksize=1) for r in part],
                              columns=["sym", "tf", "kind", "g", "k", "d", "R", "R15", "tin", "tout", "dist"])
        df.to_pickle(f)
    df["per"] = df.tin.map(R.per_of)
    df = df[df.per.notna()]
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    say("Round 116: every EMA cross + EMA touch + confluence score. $ = R x $33 a trade, today's XM costs. 2017-22 / 2023-24 / 2025-26")
    surv, tries = [], 0
    stats = df.groupby(["grp", "tf", "kind", "g", "per"]).R.agg(["size", "mean", "std"]).reset_index()
    for grp in R.GROUPS:
        for tf in TFS:
            for kind in ("C", "T"):
                X = df[(df.grp == grp) & (df.tf == tf) & (df.kind == kind)]
                gs = sorted(X.g.unique())
                pos = sum(all(X[(X.g == g) & (X.per == p)].R.mean() > 0 for p in R.PER) for g in gs)
                tries += len(gs)
                say(f"=== {grp} {tf} {'CROSS' if kind == 'C' else 'TOUCH'}: {pos} of {len(gs)} positive in all 3 periods; all trades $" + " / ".join(
                    f"{X[X.per == p].R.mean() * R.DOL:+.2f}" for p in R.PER))
                for g in gs:
                    ok, s = line(name(kind, g), X[X.g == g])
                    if ok:
                        say(s + "  GATE")
                        surv.append((grp, tf, kind, g, X[X.g == g]))
                if kind == "T":
                    say("     by confluence needed (all touch settings): " + " | ".join(
                        f">={n}: $" + "/".join(f"{X[(X.g.map(lambda q: TOUCH[q][3]) == n) & (X.per == p)].R.mean() * R.DOL:+.2f}" for p in R.PER) for n in (0, 4, 6, 8)))
    say(f"\nTries {tries}, gate passes {len(surv)}")
    say("=================== beats random entries? (>= 90% of 20 runs in every period)")
    passed, groups = [], {}
    for grp, tf, kind, g, x in surv:
        for i, (sym, y) in enumerate(x.groupby("sym")):
            groups.setdefault((sym, tf), []).append((kind, g, list(zip(y.d, y.per)), 116 + i))
    with Pool(6) as p:
        got = p.map(rand_group, [(s, tf, it) for (s, tf), it in groups.items()], chunksize=1)
    R_ = {}
    for (s, tf), part in zip(groups, got):
        for key, res in part:
            R_.setdefault((tf,) + key, []).extend(res)
    for grp, tf, kind, g, x in surv:
        rr = pd.DataFrame(R_[(tf, kind, g)], columns=["run", "per", "R"])
        mu = rr.groupby(["run", "per"]).R.mean().unstack()
        a = [x[x.per == p].R.mean() for p in R.PER]
        beat = [100 * (mu[p] < a[i]).mean() for i, p in enumerate(R.PER)]
        ok = min(beat) >= 90
        say(f"  {grp} {tf} {name(kind, g)}: " + " / ".join(f"{v:+.2f}R" for v in a) + " | random " + " / ".join(f"{mu[p].mean():+.2f}R" for p in R.PER)
            + " | beats " + " / ".join(f"{v:.0f}%" for v in beat) + (" PASS" if ok else " fail"))
        if ok:
            passed.append((f"{grp} {tf} {name(kind, g)}", grp, x))
    say("=================== against the bots we have ($ a week at that bot's own worst drop)")
    if passed:
        with Pool(2) as p:
            kel = K.frame([r for part in p.map(Z.kelt, K.COINS) for r in part])
        gold = K.frame(Z.goldbot())
        base = {"CRYPTO": kel, "GOLD": gold, "FX": pd.concat([kel, gold])}
        for nm, grp, g in passed:
            b = base[grp]
            F = K.frame([(r.sym, r.tin, r.d, r.R, r.tin, r.tout) for r in g.itertuples()])
            k, c, t = ({p: K.curve(y, p) for p in R.PER} for y in (b, F, pd.concat([b, F])))
            eq = lambda q: [q[p][0] * k[p][1] / q[p][1] if q[p][1] < 0 else np.nan for p in R.PER]  # noqa: E731
            say(f"  {nm}: bot " + " / ".join(f"${k[p][0]:+.1f}" for p in R.PER) + " | alone " + " / ".join(f"${v:+.1f}" for v in eq(c)) + " | together "
                + " / ".join(f"${v:+.1f}" for v in eq(t)) + f" | adds money: {all(v > k[p][0] for v, p in zip(eq(t), R.PER))}")
    else:
        say("  none reached this step")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
