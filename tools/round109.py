"""Round 109: round 108's 9 chart patterns, unchanged, on BTC / ETH and the 7 FX majors, with and without the trend.

Plan (written before any result): results/ROUND109_PLAN.md
    python tools/round109.py [fresh]   -> results/round109/results.txt (+ trades.pkl, not for git)
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round105 as Z  # noqa: E402
import round108 as P  # noqa: E402

R, K = P.R, P.K
OUT = R.ROOT / "results/round109"
OUT.mkdir(parents=True, exist_ok=True)
GROUPS = {"CRYPTO": R.GROUPS["CRYPTO"], "FX": R.GROUPS["FX"]}
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def task(sym):
    m = R.R28.Mkt(sym)
    rows = []
    for tf in ("15m", "1h", "4h"):
        x = P.Ctx(m, tf)
        for d in (-1, 1):
            for name, sig in P.patterns(x, d).items():
                for w in ("W0", "W1"):
                    s = [z for z in sig if w == "W0" or x.down[z[0]] == d]
                    for ex in ("I1", "I2"):
                        rows += P.run(x, [(k, a if ex == "I1" else b) for k, a, b in s], d, "V", (sym, tf, name, P.SIDE[d], w, ex))
    print(f"  {sym}: {len(rows)}", flush=True)
    return rows


def rand_job(a):
    sym, tf, trades, draws, seed = a
    x = P.Ctx(R.R28.Mkt(sym), tf)
    rng = np.random.default_rng(seed)
    lo = np.searchsorted(x.t, x.t - np.timedelta64(60, "D"))
    hi = np.searchsorted(x.t, x.t + np.timedelta64(60, "D"), "right") - 1
    res = np.full((draws, len(trades)), np.nan)
    for i, (k, d, ratio) in enumerate(trades):
        for r in range(draws):
            k2 = int(rng.integers(max(int(lo[k]), P.WARM), min(int(hi[k]), x.nb - 2) + 1))
            z = P.trade(x, k2, d, x.view[d][2][k2] + (ratio - 0.5) * x.A[k2], "V", 1.0)
            if z:
                res[r, i] = z[0]
    return res


def usd(S):
    return "  ".join(f"{p[:1]} ${S[S.per == p].R1.mean() * 10:+6.2f}" for p in R.PER) + f"  win {100 * (S.R1 > 0).mean():.0f}% n {len(S)}"


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            rows = [r for part in p.map(task, sum(GROUPS.values(), []), chunksize=1) for r in part]
        df = pd.DataFrame(rows, columns=["sym", "tf", "name", "side", "flt", "exit", "t", "k", "d", "R1", "R15", "ratio", "tin", "tout"])
        df.to_pickle(f)
    df["per"] = df.t.map(R.per_of)
    df["grp"] = df.sym.map({s: g for g, ss in GROUPS.items() for s in ss})
    df = df[df.per.notna()].reset_index(drop=True)
    g8 = pd.read_pickle(P.OUT / "trades.pkl")
    g8 = g8[g8.part == "B"].copy()
    g8[["name", "side"]] = g8["name"].str.split(" ", expand=True)
    g8["per"], g8["grp"], g8["sym"] = g8.t.map(R.per_of), "GOLD", "GOLD"
    al = pd.concat([df, g8[g8.per.notna()]], ignore_index=True)
    say("Round 109: 9 chart patterns, invalidation exits. Today's XM costs. $ = $10 risk a trade. B 2017-22, C 2023-24, E 2025-26")
    say()
    say("=================== all patterns pooled: with the trend (W1) vs any time (W0); GOLD = round 108")
    for grp in ("GOLD", *GROUPS):
        for sd in ("BUY", "SELL"):
            for w in ("W1", "W0"):
                say(f"  {grp:6} {sd:4} {w} {usd(al[(al.grp == grp) & (al.side == sd) & (al.flt == w)])}")
    say()
    say("=================== each pattern with the trend (W1), bar sizes and exits pooled")
    for p, t in P.PATS.items():
        for sd in ("BUY", "SELL"):
            for grp in ("GOLD", *GROUPS):
                say(f"  {t:22} {sd:4} {grp:6} {usd(al[(al['name'] == p) & (al.side == sd) & (al.grp == grp) & (al.flt == 'W1')])}")
    say()
    surv = []
    for grp in GROUPS:
        tot = allp = t2 = 0
        best = []
        for key, g in df[df.grp == grp].groupby(["tf", "name", "side", "flt", "exit"]):
            r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
            tot += 1
            allp += all(r[p][1] > 0 for p in R.PER)
            t2 += bool(r["BUILD"][2] >= 2)
            txt = f"{grp} {' '.join(key):24} " + " | ".join(
                f"{p[:1]} n {r[p][0]:4d} win {r[p][3]:3.0f}% ${r[p][1] * 10:+5.2f} t{r[p][2]:+4.1f}" for p in R.PER)
            if r["BUILD"][0] >= 60:
                best.append((r["BUILD"][2], txt))
            if (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0 and r["EXAM"][1] > 0
                    and all(g[g.per == p].R15.mean() > 0 for p in R.PER)):
                surv.append((grp, key, g, txt))
        say(f"{grp}: {tot} tries, positive in all three periods {allp}, BUILD t >= 2: {t2}. Best 8 by BUILD t (n >= 60):")
        for _, t in sorted(best, reverse=True)[:8]:
            say("  " + t)
        say()
    say(f"=================== gate passes: {len(surv)}; random control (same side, stop size and exit rule)")
    base = None
    for i, (grp, key, g, txt) in enumerate(surv):
        say("  " + txt)
        g = g.sort_values(["sym", "k"])
        args = [(s, key[0], list(zip(q.k, q.d, q.ratio)), 100, 1090 + 10 * i + n) for n, (s, q) in enumerate(g.groupby("sym"))]
        with Pool(4) as p:
            res = np.concatenate(p.map(rand_job, args), axis=1)
        beats = []
        for ps in (("BUILD",), ("CHECK", "EXAM")):
            msk = g.per.isin(ps).to_numpy()
            beats.append((g.R1.to_numpy()[msk].mean() > np.nanmean(res[:, msk], axis=1)).mean() * 100)
        ok = min(beats) >= 90
        say(f"     beats random {beats[0]:.0f}% (B) / {beats[1]:.0f}% (C+E) -> {'PASS' if ok else 'fail'}")
        if ok and grp == "CRYPTO":
            if base is None:
                with Pool(2) as p:
                    base = K.frame([r for part in p.map(Z.kelt, K.COINS) for r in part])
            kw, rs, adds = Z.adds_money(base, list(zip(g.sym, g.t, g.d, g.R1, g.tin, g.tout)))
            say("     Keltner alone " + " | ".join(f"${kw[p][0]:+.1f}" for p in R.PER) + "  together "
                + " | ".join(f"${v:+.1f}" for v in rs) + f" a week at $33 -> {'ADDS MONEY' if adds else 'no'}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
