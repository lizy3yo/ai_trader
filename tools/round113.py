"""Round 113: a bot that reads the market's condition and switches trade type, re-learning monthly from the past only.

Plan (written before any result): results/ROUND113_PLAN.md
    python tools/round113.py [fresh]   -> results/round113/results.txt (+ trades.pkl, not for git)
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

OUT = R.ROOT / "results/round113"
START = pd.Timestamp("2019-01-01")
TFS = {"1h": 24, "4h": 6}
TREND, ACT = {1: "up", 0: "mixed", -1: "down"}, ("quiet", "normal", "busy")
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def three(s):
    return np.where(s >= 0.8 - 1e-9, 1, np.where(s <= -0.8 + 1e-9, -1, 0))


def condition(m, B, tf):
    """-> trend (-1 / 0 / 1), activity (0 / 1 / 2, -1 unknown), daily trend of the last FINISHED day."""
    n = 250 * TFS[tf]
    act = B["atr"] / B["C"]
    rank = pd.Series(act).rolling(n, min_periods=n // 2).rank(pct=True).to_numpy()
    a = np.where(np.isfinite(rank), np.minimum((rank * 3).astype(float), 2.999), -1).astype(int)
    D = R.make_bars(m, "D")
    closes = np.r_[m.t[D["cut"][1:]], np.datetime64("2100-01-01")]               # a day is known once the next one has begun
    end = np.r_[m.t[B["cut"][1:]], m.t[-1]]
    i = np.searchsorted(closes, end, "right") - 1
    d = np.where(i >= 0, three(A.score(D))[np.maximum(i, 0)], 0)
    return three(A.score(B)), a, d


def plays(B):
    """name -> (d, entry mask, exit mask, stop in ATR)"""
    C, S, e20 = B["C"], A.score(B), A.ema(B["C"], 20)
    hh, ll = A.back(A.roll(B["H"], 20, "max"), 1), A.back(A.roll(B["L"], 20, "min"), 1)
    for d, s in ((1, "buy"), (-1, "sell")):
        yield f"RIDE {s}", d, d * S >= 0.8 - 1e-9, d * S <= 1e-9, 3.0
        yield f"BREAK {s}", d, (C > hh) if d > 0 else (C < ll), d * (C - e20) < 0, 3.0
        yield f"FADE {s}", d, d * (C - e20) < -1.5 * B["atr"], d * (C - e20) >= 0, 2.0


def task(sym):
    m = R.R28.Mkt(sym)
    out = []
    for tf in TFS:
        B = R.make_bars(m, tf)
        tr, ac, dy = condition(m, B, tf)
        for name, d, en, ex, stop in plays(B):
            B2 = {**B, "atr": B["atr"] * stop / 3}
            for ver, st in (("9", tr * 10 + ac), ("27", (dy * 100 + tr * 10 + ac))):
                for s in np.unique(st[(ac >= 0) & en]):
                    sel = en & (st == s) & (ac >= 0)
                    meta = []
                    rows = A.run(m, B2, sel, ex, d, 0, meta)
                    out += [(sym, tf, ver, name, int(tr[r[1]]), int(ac[r[1]]), int(dy[r[1]]), d, r[3], r[4], m.t[j], m.t[x]) for r, (j, x) in zip(rows, meta)]
    print(f"  {sym}: {len(out):,} trades", flush=True)
    return out


def one_at_a_time(T):
    """First signal wins, one open position per market. T sorted by entry time."""
    busy, keep = {}, []
    for i, (s, a, b) in enumerate(zip(T.sym.to_numpy(), T.tin.to_numpy(), T.tout.to_numpy())):
        if s not in busy or a >= busy[s]:
            busy[s] = b
            keep.append(i)
    return T.iloc[keep]


def learn(T, cell, years, tmin):
    """Walk forward: at each month start switch on cells whose CLOSED trades look good; -> bool mask of traded rows + switch log."""
    tin, tout, R1 = T.tin.to_numpy(), T.tout.to_numpy(), T.R.to_numpy()
    nc = cell.max() + 1
    on = np.zeros(len(T), bool)
    log = []
    o = np.argsort(tout, kind="stable")
    to, co, ro = tout[o], cell[o], R1[o]
    c1 = lambda a, b, w: np.bincount(co[a:b], w, nc)  # noqa: E731
    for mth in pd.date_range(START, "2026-12-01", freq="MS"):
        b = np.searchsorted(to, np.datetime64(mth))
        a = 0 if years is None else np.searchsorted(to, np.datetime64(mth - pd.DateOffset(years=years)))
        n = np.bincount(co[a:b], minlength=nc)
        s1, s2 = c1(a, b, ro[a:b]), c1(a, b, ro[a:b] ** 2)
        with np.errstate(all="ignore"):
            av = s1 / n
            t = av / np.sqrt(np.maximum(s2 / n - av ** 2, 1e-12) / n)
        good = (n >= 20) & (av > 0) & (t >= tmin)
        i0, i1 = np.searchsorted(tin, [np.datetime64(mth), np.datetime64(mth + pd.DateOffset(months=1))])
        on[i0:i1] = good[cell[i0:i1]]
        log.append(good)
    return on, np.array(log)


def stats(g):
    return {p: R.st_(g[g.per == p].R) for p in R.PER}, [g[g.per == p].R15.mean() for p in R.PER]


def line(name, g):
    r, r15 = stats(g)
    ok = bool(r["BUILD"][0] >= 100 and r["BUILD"][2] >= 2 and all(v[1] > 0 for v in r.values()) and all(v > 0 for v in r15))
    say(f"  {name:34} | " + " / ".join(f"n{v[0]:5d} ${v[1] * R.DOL:+6.2f} t{v[2]:+5.1f}" for v in r.values()) + " | 1.5x " + " / ".join(f"${v * R.DOL:+.2f}" for v in r15)
        + f" | wins {100 * (g.R > 0).mean():.0f}%{'  GATE' if ok else ''}")
    return ok


def shuffle_job(a):
    T, cell, play, years, tmin, seed, draws = a
    rng = np.random.default_rng(seed)
    res = []
    for _ in range(draws):
        c = cell.copy()
        for p in np.unique(play):
            i = np.flatnonzero(play == p)
            c[i] = c[i][rng.permutation(len(i))]
        g = one_at_a_time(T[learn(T, c, years, tmin)[0]])
        res.append([g[g.per == "BUILD"].R.mean(), g[g.per != "BUILD"].R.mean()])
    return res


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            rows = [r for part in p.map(task, R.MARKETS, chunksize=1) for r in part]
        df = pd.DataFrame(rows, columns=["sym", "tf", "ver", "play", "tr", "ac", "dy", "d", "R", "R15", "tin", "tout"])
        df.to_pickle(f)
    df["per"] = df.tin.map(R.per_of)
    df = df[df.per.notna()]
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    say("Round 113: adaptive bot. $ = R x $33 a trade, today's XM costs. Periods 2019-22 / 2023-24 / 2025-26 (2017-18 is only for learning)")
    say("=================== what each trade type makes in each condition, 4h bars, whole history ($ a trade, n) - hindsight, for information only")
    for grp in R.GROUPS:
        G = df[(df.grp == grp) & (df.tf == "4h") & (df.ver == "9")]
        for p in sorted(G.play.unique()):
            say(f"  {grp:6} {p:10} " + " | ".join(f"{TREND[t]} {ACT[a]} " + (f"${x.R.mean() * R.DOL:+.1f} ({len(x)})" if len(x := G[(G.play == p) & (G.tr == t) & (G.ac == a)]) else "-")
                                                   for t in (1, 0, -1) for a in (0, 1, 2) if not (p.startswith("RIDE") and t != (1 if "buy" in p else -1))))
    surv, n = [], 0
    for grp in R.GROUPS:
        say(f"=================== {grp} (n, $ a trade, t)")
        for tf in TFS:
            G = {v: df[(df.grp == grp) & (df.tf == tf) & (df.ver == v)].sort_values(["tin", "sym", "play"], kind="stable").reset_index(drop=True) for v in ("9", "27")}
            T = G["9"]
            txt = (T.play.str.startswith("RIDE") | (T.play.str.startswith("FADE") & (T.tr == 0) & (T.ac < 2))) & (T.tin >= START)
            n += 1
            g = one_at_a_time(T[txt])
            if line(f"{tf} TEXTBOOK", g):
                surv.append((grp, tf, "TEXTBOOK", None, None, g, None))
            for years, tmin in itertools.product((2, None), (1, 2)):
                pl = pd.factorize(T.play, sort=True)[0]
                blind = one_at_a_time(T[learn(T, pl, years, tmin)[0]])
                for v in ("9", "27"):
                    X = G[v]
                    key = X.play + X.tr.astype(str) + X.ac.astype(str) + (X.dy.astype(str) if v == "27" else "")
                    cell = pd.factorize(key, sort=True)[0]
                    g = one_at_a_time(X[learn(X, cell, years, tmin)[0]])
                    n += 1
                    if line(f"{tf} {v} conditions {years or 'all'}y t>={tmin}", g):
                        surv.append((grp, tf, v, years, tmin, g, blind))
                line(f"{tf}   (blind learner {years or 'all'}y t>={tmin})", blind)
    say(f"Tries {n}, gate passes {len(surv)}")
    say("=================== does seeing the condition help? (vs the blind learner, and vs shuffled conditions)")
    passed = []
    for grp, tf, v, years, tmin, g, blind in surv:
        nm = f"{grp} {tf} {v} {years or 'all'}y t>={tmin}"
        if blind is None:
            passed.append((nm, grp, g))
            say(f"  {nm}: no learning, goes straight to the money test")
            continue
        wk = lambda x: [x[x.per == p].R.sum() for p in R.PER]  # noqa: E731
        a, b = [g[g.per == p].R.mean() for p in R.PER], [blind[blind.per == p].R.mean() for p in R.PER]
        bl = all(x > (y if y == y else 0) for x, y in zip(a, b))
        X = df[(df.grp == grp) & (df.tf == tf) & (df.ver == v)].sort_values(["tin", "sym", "play"], kind="stable").reset_index(drop=True)
        cell = pd.factorize(X.play + X.tr.astype(str) + X.ac.astype(str) + (X.dy.astype(str) if v == "27" else ""), sort=True)[0]
        X = X[["sym", "tin", "tout", "R", "per", "play"]]
        with Pool(8) as p:
            res = np.array(sum(p.map(shuffle_job, [(X, cell, X.play.to_numpy(), years, tmin, 113 + i, 25) for i in range(8)]), []))
        act = (g[g.per == "BUILD"].R.mean(), g[g.per != "BUILD"].R.mean())
        bt = [100 * np.mean(~(res[:, i] >= act[i])) for i in (0, 1)]
        ok = bl and min(bt) >= 90
        say(f"  {nm:30}: R a trade {' / '.join(f'{x:+.2f}' for x in a)} vs blind {' / '.join(f'{x:+.2f}' for x in b)} (total R {' / '.join(f'{x:+.0f}' for x in wk(g))} vs "
            f"{' / '.join(f'{x:+.0f}' for x in wk(blind))}); beats shuffled {bt[0]:.0f}% / {bt[1]:.0f}% -> {'PASS' if ok else 'fail'}")
        if ok:
            passed.append((nm, grp, g))
    say("=================== against the bots we have ($ a week from 2019, at that bot's own worst drop)")
    with Pool(2) as p:
        kel = K.frame([r for part in p.map(Z.kelt, K.COINS) for r in part])
    gold = K.frame(Z.goldbot())
    base = {"CRYPTO": kel, "GOLD": gold, "FX": pd.concat([kel, gold])}
    for nm, grp, g in passed or [(f"{s[0]} {s[1]} {s[2]} {s[3] or 'all'}y t>={s[4]} (failed above)", s[0], s[5]) for s in surv]:
        b = base[grp][base[grp].t >= START]
        F = K.frame([(r.sym, r.tin, r.d, r.R, r.tin, r.tout) for r in g.itertuples()])
        k, c, t = ({p: K.curve(x, p) for p in R.PER} for x in (b, F, pd.concat([b, F])))
        eq = lambda q: [q[p][0] * k[p][1] / q[p][1] if q[p][1] < 0 else np.nan for p in R.PER]  # noqa: E731
        say(f"  {nm}: bot " + " / ".join(f"${k[p][0]:+.1f}" for p in R.PER) + " | alone " + " / ".join(f"${x:+.1f}" for x in eq(c)) + " | together " + " / ".join(f"${x:+.1f}" for x in eq(t))
            + f" | adds money: {all(x > k[p][0] for x, p in zip(eq(t), R.PER))}, better alone: {all(x > k[p][0] for x, p in zip(eq(c), R.PER))}")
        say("     trades by type: " + ", ".join(f"{q} {len(x)} (${x.R.mean() * R.DOL:+.1f})" for q, x in g.groupby("play")))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
