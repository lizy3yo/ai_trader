"""Round 115: fair value gaps on 1h / 4h / daily bars, optionally led by the market analysis. Plan: results/ROUND115_PLAN.md
    python tools/round115.py [fresh]   -> results/round115/results.txt (+ trades.pkl, not for git)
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

OUT = R.ROOT / "results/round115"
TFS, WARM, LIVE = ("1h", "4h", "D"), 260, 10
GRID = list(itertools.product(("T0", "T1", "T2"), (0.0, 0.5), ("edge", "mid"), ("S1", "S2"), ("2R", "TR")))
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def sim(m, j, px, d, stop, end, tgt, mult, eod):
    """Already filled at px in minute j. Stop from minute j, target from j+1, stop wins ties; else out at `end`. -> (R after swaps, exit minute).
    Looks ahead in growing chunks, so a trade never scans more of the history than it needs."""
    end = max(end, j + 1)
    dist = abs(px - stop)
    tp = px + d * tgt * dist if tgt else None
    a, w = j, 1440
    while a < end:
        b = min(end, a + w)
        sl = slice(a, b)
        sp = m.sp[sl] * mult
        hit = (m.l[sl] <= stop) if d > 0 else (m.h[sl] + sp >= stop)
        s = int(np.argmax(hit)) if hit.any() else None
        k = None
        if tp is not None:
            th = (m.h[sl] >= tp) if d > 0 else (m.l[sl] + sp <= tp)
            if a == j:
                th[0] = False
            if th.any():
                k = int(np.argmax(th))
        if k is not None and (s is None or k < s):
            x = a + k
            fill = max(tp, m.o[x]) if d > 0 else min(tp, m.o[x] + sp[k])
            break
        if s is not None:
            x = a + s
            fill = stop if x == j else (min(stop, m.o[x]) if d > 0 else max(stop, m.o[x] + sp[s]))
            break
        a, w = b, w * 2
    else:
        x = min(end, m.n - 1)
        fill = (m.c[x] if eod else m.o[x]) + (m.sp[x] * mult if d < 0 else 0.0)
    return ((fill - px) * d + m.swap(j, x, d, px)) / dist, x


def next_true(mask):
    """nxt[i] = first index >= i where mask is True (len(mask) if none)."""
    n = len(mask)
    idx = np.where(mask, np.arange(n), n)
    return np.minimum.accumulate(idx[::-1])[::-1]


def bars(m, tf):
    B = R.make_bars(m, "1h" if tf == "1h" else "4h") if tf != "D" else R.make_bars(m, "D")
    H, Lo, C = B["H"], B["L"], B["C"]
    pc = np.r_[np.nan, C[:-1]]
    B["atr"] = pd.Series(np.fmax(H, pc) - np.fmin(Lo, pc)).rolling(14).mean().to_numpy()
    S = A.score(B)
    e20, e200 = A.ema(C, 20), A.ema(C, 200)
    B["dir"] = {"T1": np.where(S >= 0.8 - 1e-9, 1, np.where(S <= -0.8 + 1e-9, -1, 0)), "T2": np.where(C > e200, 1, -1)}
    B["xup"], B["xdn"] = next_true(C < e20), next_true(C > e20)     # next trend-exit bar for a buy / a sell
    return B


def signals(B):
    """-> list of (k, d, near edge, middle, stop S1 level, gap size in ATR)."""
    H, Lo, at = B["H"], B["L"], B["atr"]
    out = []
    for k in range(max(WARM, 2), B["nb"] - 1):
        a = at[k]
        if not (np.isfinite(a) and a > 0):
            continue
        if Lo[k] > H[k - 2]:
            out.append((k, 1, Lo[k], (Lo[k] + H[k - 2]) / 2, Lo[k - 2], (Lo[k] - H[k - 2]) / a))
        elif H[k] < Lo[k - 2]:
            out.append((k, -1, H[k], (H[k] + Lo[k - 2]) / 2, H[k - 2], (Lo[k - 2] - H[k]) / a))
    return out


def trade(m, B, k, d, level, s1, stop_rule, exit_rule, market=False):
    """-> (R, R at 1.5x spread, fill minute, exit minute, stop distance in ATR) or None (never filled)."""
    cut, nb, a = B["cut"], B["nb"], B["atr"][k]
    if k + 1 >= nb:
        return None
    if market:
        j = int(cut[k + 1])
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
    else:
        lo, hi = int(cut[k + 1]), int(cut[min(k + 1 + LIVE, nb - 1)])
        if hi <= lo:
            return None
        hit = (m.l[lo:hi] + m.sp[lo:hi] <= level) if d > 0 else (m.h[lo:hi] >= level)
        if not hit.any():
            return None
        j = lo + int(np.argmax(hit))
        px = min(level, m.o[j] + m.sp[j]) if d > 0 else max(level, m.o[j])
    if stop_rule == "S1":
        stop = s1 if d * (px - s1) >= 0.3 * a else px - d * 0.3 * a
    else:
        stop = px - d * 3 * a
    if exit_rule == "TR":
        bk = int(np.searchsorted(cut, j, "right")) - 1
        eb = min(int((B["xup"] if d > 0 else B["xdn"])[bk]) + 1, nb)
        eod = eb >= nb
        end, tgt = (m.n - 1 if eod else int(cut[eb])), None
    else:
        end, tgt, eod = m.n - 1, 2.0, True
    r1, x = sim(m, j, px, d, stop, end, tgt, 1.0, eod)
    r15, _ = sim(m, j, px, d, stop, end, tgt, 1.5, eod)
    return r1, r15, j, x, abs(px - stop) / a


def task(sym):
    m = A.R.R28.Mkt(sym)
    rows = []
    for tf in TFS:
        B = bars(m, tf)
        sig = signals(B)
        for g, (flt, size, ent, stp, ex) in enumerate(GRID):
            cand = []
            for k, d, edge, mid, s1, gs in sig:                                 # every gap on its own ...
                if gs < size or (flt != "T0" and B["dir"][flt][k] != d):
                    continue
                r = trade(m, B, k, d, edge if ent == "edge" else mid, s1, stp, ex)
                if r is not None:
                    cand.append((r[2], k, d, s1, r))
            busy = -1
            for j, k, d, s1, r in sorted(cand, key=lambda z: (z[0], z[1])):     # ... then taken in the order they FILL, one at a time
                if j <= busy:
                    continue
                busy = r[3]
                c = trade(m, B, k, d, None, s1, stp, ex, market=True)          # control A: at market on the next bar
                rows.append((sym, tf, g, k, d, r[0], r[1], m.t[r[2]], m.t[r[3]], r[4], c[0] if c else np.nan))
    print(f"  {sym}: {len(rows):,} trades", flush=True)
    return rows


def rand_task(a):
    """Control B: each trade moved to a random bar (same tf, same side allowed by the filter, same stop in ATR, same exit), 20 runs -> mean R per period."""
    sym, tf, flt, stp, ex, T, seed = a
    m = A.R.R28.Mkt(sym)
    B = bars(m, tf)
    rng = np.random.default_rng(seed)
    ok = {d: np.flatnonzero(((B["dir"][flt] == d) if flt != "T0" else np.ones(B["nb"], bool)) & (np.arange(B["nb"]) >= WARM) & np.isfinite(B["atr"])
                            & (np.arange(B["nb"]) < B["nb"] - 2)) for d in (1, -1)}
    out = []
    for run in range(20):
        for d, ratio, per in T:
            if not len(ok[d]):
                continue
            k = int(rng.choice(ok[d]))
            j = int(B["cut"][k + 1])
            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
            a = B["atr"][k]
            if ex == "TR":
                eb = min(int((B["xup"] if d > 0 else B["xdn"])[k + 1]) + 1, B["nb"])
                eod, end, tgt = eb >= B["nb"], (m.n - 1 if eb >= B["nb"] else int(B["cut"][eb])), None
            else:
                eod, end, tgt = True, m.n - 1, 2.0
            out.append((run, per, sim(m, j, px, d, px - d * ratio * a, end, tgt, 1.0, eod)[0]))
    return out


def line(name, g):
    r = {p: R.st_(g[g.per == p].R) for p in R.PER}
    r15 = [g[g.per == p].R15.mean() for p in R.PER]
    ok = bool(r["BUILD"][0] >= 100 and r["BUILD"][2] >= 2 and all(v[1] > 0 for v in r.values()) and all(v > 0 for v in r15))
    s = f"  {name:30} | " + " / ".join(f"n{v[0]:5d} ${v[1] * R.DOL:+6.2f} t{v[2]:+5.1f}" for v in r.values()) + " | 1.5x " + " / ".join(f"${v * R.DOL:+.2f}" for v in r15) \
        + f" | win {100 * (g.R > 0).mean():.0f}%"
    return ok, s


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(5) as p:
            df = pd.DataFrame([r for part in p.map(task, R.MARKETS, chunksize=1) for r in part],
                              columns=["sym", "tf", "g", "k", "d", "R", "R15", "tin", "tout", "ratio", "Rmkt"])
        df.to_pickle(f)
    df["per"] = df.tin.map(R.per_of)
    df = df[df.per.notna()]
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    say("Round 115: fair value gaps. $ = R x $33 a trade, today's XM costs. Periods 2017-22 / 2023-24 / 2025-26. Setting = filter, min gap, entry, stop, exit")
    surv, best = [], []
    for grp in R.GROUPS:
        for tf in TFS:
            say(f"=================== {grp} {tf}")
            for gi, gr in enumerate(GRID):
                x = df[(df.grp == grp) & (df.tf == tf) & (df.g == gi)]
                if len(x) < 10:
                    continue
                ok, s = line(f"{gr[0]} gap>={gr[1]} {gr[2]} {gr[3]} {gr[4]}", x)
                best.append((x[x.per == "BUILD"].R.mean(), s, grp, tf))
                say(s + ("  GATE" if ok else ""))
                if ok:
                    surv.append((grp, tf, gi, gr, x))
    say(f"\nTries {len(best)}, gate passes {len(surv)}")
    for grp in R.GROUPS:
        for tf in TFS:
            x = df[(df.grp == grp) & (df.tf == tf)]
            say(f"  {grp} {tf}: settings positive in all 3 periods {sum(all(x[(x.g == g) & (x.per == p)].R.mean() > 0 for p in R.PER) for g in range(len(GRID)))} of {len(GRID)}; "
                f"all trades avg $" + " / ".join(f"{x[x.per == p].R.mean() * R.DOL:+.2f}" for p in R.PER) + " vs at market $" + " / ".join(f"{x[x.per == p].Rmkt.mean() * R.DOL:+.2f}" for p in R.PER))
    say("=================== does the gap matter? (A: vs entering at market on the next bar; B: vs random bars, 20 runs)")
    passed = []
    for grp, tf, gi, gr, x in surv:
        nm = f"{grp} {tf} {gr[0]} gap>={gr[1]} {gr[2]} {gr[3]} {gr[4]}"
        a = [x[x.per == p].R.mean() for p in R.PER]
        b = [x[x.per == p].Rmkt.mean() for p in R.PER]
        okA = all(u > v for u, v in zip(a, b))
        jobs = [(s, tf, gr[0], gr[3], gr[4], list(zip(y.d, y.ratio, y.per)), 115 + i) for i, (s, y) in enumerate(x.groupby("sym"))]
        with Pool(5) as p:
            rr = pd.DataFrame(sum(p.map(rand_task, jobs), []), columns=["run", "per", "R"])
        mu = rr.groupby(["run", "per"]).R.mean().unstack()
        beat = [100 * (mu[p] < a[i]).mean() for i, p in enumerate(R.PER)]
        okB = min(beat) >= 90
        say(f"  {nm}: R a trade {' / '.join(f'{v:+.2f}' for v in a)} | at market {' / '.join(f'{v:+.2f}' for v in b)} -> {'yes' if okA else 'no'} | "
            f"beats random {' / '.join(f'{v:.0f}%' for v in beat)} -> {'yes' if okB else 'no'}")
        if okA and okB:
            passed.append((nm, grp, x))
    say("=================== against the bots we have ($ a week, at that bot's own worst drop)")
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
    if not passed:
        say("  none reached this step")
    say("=================== top 8 settings by 2017-22 $ a trade (for information)")
    for _, s, grp, tf in sorted(best, key=lambda z: -np.nan_to_num(z[0], nan=-9))[:8]:
        say(f"  {grp} {tf} {s.strip()}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
