"""Round 120: 4h trend + breakout leg + volume profile POC pullback + candle confirmation (+ candles on round 119's crosses). Plan: results/ROUND120_PLAN.md
    python tools/round120.py [fresh]  -> results/round120/results.txt (+ trades.pkl, not for git)
"""
from __future__ import annotations

import itertools
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round119 as U  # noqa: E402
import round115 as F  # noqa: E402
R = U.R

OUT = R.ROOT / "results/round120"
TFS = ("15m", "1h")
TR, LV, CD, ST, EX = ("T0", "TS", "T20", "T8"), ("POC", "MID"), ("LIMIT", "COLOR", "CLOSE", "ENGULF"), ("TIGHT", "LEG"), ("1R", "2R", "HIGH")
WAIT = 5
CAP = np.timedelta64(30, "D")
COLS = ["part", "sym", "tf", "tr", "lv", "cd", "st", "ex", "d", "R", "R15", "tin", "tout", "ratio", "tgt"]
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def candle(b, O, d):
    """Boolean per bar for each confirmation candle in direction d."""
    C, H, Lo = b["C"], b["H"], b["L"]
    pc, po = np.r_[np.nan, C[:-1]], np.r_[np.nan, O[:-1]]
    if d > 0:
        col, clo, eng = C > O, C > np.r_[np.nan, H[:-1]], (C > O) & (pc < po) & (C >= po) & (O <= pc)
    else:
        col, clo, eng = C < O, C < np.r_[np.nan, Lo[:-1]], (C < O) & (pc > po) & (C <= po) & (O >= pc)
    return {"COLOR": col, "CLOSE": clo, "ENGULF": eng}


def legs(W, V, d):
    """Walk the 4h bars. Yields for each breakout leg its touches: {level: (touch minute, level price, leg high, leg low, 4h ATR)} in real prices.
    Everything is seen through s = d x price, so a sell is a buy upside down."""
    B, m = W.B4, W.m
    H, Lo = (B["H"], B["L"]) if d > 0 else (-B["L"], -B["H"])
    C, nb, N = d * B["C"], B["nb"], 2
    mh, ml = (m.h, m.l) if d > 0 else (-m.l, -m.h)
    typ = (m.h + m.l + m.c) / 3 * d
    ask = m.sp if d > 0 else np.zeros(m.n)                                   # buys fill at the ask: the ask must reach the level
    ph, used, leg = None, True, None
    for k in range(260, nb - 1):
        i = k - N                                                           # swing high known now?
        if H[i] > H[i - N:i].max() and H[i] >= H[i + 1:i + N + 1].max():
            ph, used = i, False
        if not used and C[k] > H[ph] and B["atr"][k] > 0:
            used = True
            a = B["atr"][k]
            lo = ph + int(np.argmin(Lo[ph:k + 1]))
            j0 = int(B["cut"][lo])
            seg = slice(j0, int(B["end"][k]))
            j0 += int(np.argmin(ml[seg]))                                   # minute of the leg's low
            leg = dict(k=k, a=a, low=ml[j0], step=a / 20, hist=np.zeros(64), upto=j0, high=-np.inf, open=dict.fromkeys(LV), pos=int(B["end"][k]))
            x = j0 + int(np.argmax(mh[j0:int(B["end"][k])]))
            grow(leg, typ, V, x, mh[x])
        if leg is None:
            continue
        # follow the leg through the minutes of the next 4h bar, 15 minutes at a time
        p, end = leg["pos"], int(B["end"][k + 1])
        while p < end and leg is not None:
            q = min(p + 15, end)
            lv = {n: level(leg, n) for n in LV if leg["open"][n] is None}
            for n, v in lv.items():
                if v is None or leg["high"] - v < leg["a"]:
                    continue
                hit = ml[p:q] + ask[p:q] <= v
                if hit.any():
                    leg["open"][n] = True
                    yield n, p + int(np.argmax(hit)), v, leg["high"], leg["low"], leg["a"]
            if ml[p:q].min() < leg["low"] or all(leg["open"].values()):
                leg = None
                break
            x = p + int(np.argmax(mh[p:q]))
            if mh[x] > leg["high"]:
                grow(leg, typ, V, x, mh[x])
            p = q
        if leg is not None:
            leg["pos"] = end


def grow(leg, typ, V, x, high):
    """Extend the leg (and its volume profile) to minute x, its new high."""
    b = np.maximum(((typ[leg["upto"]:x + 1] - leg["low"]) / leg["step"]).astype(int), 0)
    if len(b) and b.max() >= len(leg["hist"]):
        leg["hist"] = np.r_[leg["hist"], np.zeros(b.max() + 64 - len(leg["hist"]))]
    leg["hist"] += np.bincount(b, V[leg["upto"]:x + 1], minlength=len(leg["hist"]))
    leg["upto"], leg["high"] = x + 1, high


def level(leg, n):
    if n == "MID":
        return (leg["low"] + leg["high"]) / 2
    return leg["low"] + (int(np.argmax(leg["hist"])) + 0.5) * leg["step"]


def play(m, d, j, px, stop, tgt):
    """-> (R, R at 1.5x spread, exit minute) after swaps, 30-day cap."""
    end = min(int(np.searchsorted(m.t, m.t[j] + CAP)), m.n - 1)
    r, x = F.sim(m, j, px, d, stop, end, tgt, 1.0, False)
    return r, F.sim(m, j, px, d, stop, end, tgt, 1.5, False)[0], x


def task(sym):
    t0 = time.time()
    W = U.World(sym)
    m = W.m
    V = np.asarray(R.R28.R6.load_min(sym)["v"], float)
    assert len(V) == m.n
    LB = {tf: W.low(tf) for tf in TFS}
    OP = {tf: m.o[LB[tf]["cut"]] for tf in TFS}
    rows = {}

    def add(key, k4, d, sig, j, px, stop, a, high, exits=EX):
        trs = ["T0"] + (["TS"] + [n for n, e in (("T20", (20, 50)), ("T8", (8, 13, 21))) if W.st[e][k4] == d] if W.ls[k4] == d else [])
        dist = d * (px - stop)
        for ex in exits:
            tgt = {"1R": 1.0, "2R": 2.0, "HIGH": (d * (high - px)) / dist}[ex]
            if tgt < 1.0 - 1e-9:
                continue
            r = play(m, d, j, px, stop, tgt)
            for tr in trs:
                rows.setdefault((key[0], tr) + key[1:] + (ex,), []).append((j, d) + r + (dist / a, tgt))
    for d in (1, -1):
        cn = {tf: candle(LB[tf], OP[tf], d) for tf in TFS}
        for n, j0, v, high, low, a in legs(W, V, d):
            v, high, low = d * v, d * high, d * low                          # back to real prices
            k4 = int(np.searchsorted(W.B4["end"], j0, "right")) - 1          # the last 4h bar closed before the touch
            px = min(v, m.o[j0] + m.sp[j0]) if d > 0 else max(v, m.o[j0])
            for st, stop in (("TIGHT", px - d * a), ("LEG", low - d * 0.1 * a)):
                if d * (px - stop) >= 0.5 * a:
                    add(("both", n, "LIMIT", st), k4, d, j0, j0, px, stop, a, high)
            for tf in TFS:
                b = LB[tf]
                i0 = int(np.searchsorted(b["end"], j0, "right"))              # the bar containing the touch
                for cd in CD[1:]:
                    for i in range(i0, min(i0 + WAIT + 1, b["nb"] - 1)):
                        ext = b["L"][i0:i + 1].min() if d > 0 else b["H"][i0:i + 1].max()
                        if d * (ext - low) < 0:
                            break
                        if cn[tf][cd][i] and d * (b["C"][i] - v) > 0:
                            j = int(b["end"][i])
                            if j >= m.n - 1:
                                break
                            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                            k = int(np.searchsorted(W.B4["end"], j, "right")) - 1
                            for st, stop in (("TIGHT", ext - d * 0.1 * a), ("LEG", low - d * 0.1 * a)):
                                if d * (px - stop) < 0.5 * a:
                                    stop = px - d * 0.5 * a
                                add((tf, n, cd, st), k, d, i, j, px, stop, a, high)
                            break
    out = []
    for key, v in rows.items():
        busy = -1
        for r in sorted(v):
            if r[0] <= busy:
                continue
            busy = r[4]
            out.append(("A", sym) + key + (r[1], r[2], r[3], m.t[r[0]], m.t[r[4]], r[5], r[6]))
    # part B: candles on round 119's crosses
    for tf in TFS:
        b = LB[tf]
        for tr, e in (("T20", (20, 50)), ("T8", (8, 13, 21))):
            s = U.state(b["E"], e)
            for cd in ("NONE",) + CD[1:]:
                for ex in ("2R", "RIDE"):
                    parts = []
                    for d in (1, -1):
                        x = np.flatnonzero((s == d) & np.r_[False, s[:-1] != d] & b["ok"])
                        if cd != "NONE":
                            c = np.flatnonzero(candle(b, OP[tf], d)[cd])
                            q = np.searchsorted(c, x)
                            good = q < len(c)
                            y = c[np.minimum(q, len(c) - 1)]
                            x = np.unique(y[good & (y - x <= WAIT) & (s[y] == d) & b["ok"][y]])
                        k = b["k4"][x]
                        x = x[(W.st[e][k] == d) & (W.ls[k] == d)]
                        res = []
                        for mult in (1.0, 1.5):
                            j, px, dist = W.orders(b, x, d, mult)
                            res.append(U.outcome(W.P[mult], d, j, px, dist, W.flip[e, d][b["k4"][x]], ex == "RIDE"))
                        parts.append((j, res[0][1], res[0][0], res[1][0], np.full(len(j), d)))
                    q = [np.concatenate(z) for z in zip(*parts)]
                    o = np.argsort(q[0], kind="stable")
                    q = [z[o] for z in q]
                    for g in U.one_at_a_time(q[0], q[1]):
                        out.append(("B", sym, tf, tr, "cross", cd, "-", ex, q[4][g], q[2][g], q[3][g], m.t[q[0][g]], m.t[q[1][g]], np.nan, np.nan))
    print(f"  {sym}: {len(out):,} trades, {time.time() - t0:.0f}s", flush=True)
    return out


def rand_task(a):
    """Each trade at a random 15m bar with the same 4h trend state and side: same stop (4h ATR) and target (R). 20 runs."""
    sym, items = a
    W = U.World(sym)
    m, b, rng, out = W.m, W.low("15m"), np.random.default_rng(120), []
    a4 = W.B4["atr"][b["k4"]]
    for key, T in items:
        for (d, per), y in T.groupby(["d", "per"]):
            ok = b["ok"] & np.isfinite(a4)
            tr = key[2]
            if tr != "T0":
                ok &= W.ls[b["k4"]] == d
            if tr in ("T20", "T8"):
                ok &= W.st[(20, 50) if tr == "T20" else (8, 13, 21)][b["k4"]] == d
            lo, hi = (np.datetime64(z) for z in R.PER[per])
            tb = m.t[np.minimum(b["end"], m.n - 1)]
            ok = np.flatnonzero(ok & (tb >= lo) & (tb < hi))
            for run in range(20):
                s = 0.0
                for i, ra, tg in zip(rng.choice(ok, len(y)), y.ratio, y.tgt):
                    j = int(b["end"][i])
                    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                    end = min(int(np.searchsorted(m.t, m.t[j] + CAP)), m.n - 1)
                    s += F.sim(m, j, px, d, px - d * ra * a4[i], end, tg, 1.0, False)[0]
                out.append((str(key), run, per, s, len(y)))
    return out


def hand(g):
    """By-hand numbers at $33 a trade."""
    g = g.sort_values("tout")
    u = g.R * R.DOL
    c = u.cumsum().to_numpy()
    l = (g.R <= 0).astype(int).reset_index(drop=True)
    mo = u.groupby(pd.DatetimeIndex(g.tout).to_period("M")).sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0)
    win, run, pm, dd = 100 * (g.R > 0).mean(), int(l.groupby((l == 0).cumsum()).sum().max()), len(g) / 119, (c - np.maximum.accumulate(np.r_[0, c])[1:]).min()
    ok = win >= 40 and run <= 10 and pm <= 10 and dd > -825
    pmn = [u[(g.tin >= a) & (g.tin < b)].sum() / n for (a, b), n in zip(R.PER.values(), (72, 24, 23))]
    return ok, f"win {win:.0f}%, {run} losses in a row, {pm:.1f} trades a month, worst drop ${dd:,.0f}, $ a month " + " / ".join(f"{v:+.0f}" for v in pmn) + f", worst month ${mo.min():+,.0f}, best ${mo.max():+,.0f} -> by hand {'YES' if ok else 'no'}"


def main():
    t0 = time.time()
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(6) as p:
            df = pd.DataFrame([r for q in p.map(task, R.MARKETS, chunksize=1) for r in q], columns=COLS)
        df["per"] = ""
        for n, (a, b) in R.PER.items():
            df.loc[(df.tin >= a) & (df.tin < b), "per"] = n
        df = df[df.per != ""]
        df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
        df.to_pickle(f)
    say("Round 120: 4h trend, breakout leg, pullback to the volume profile POC (or the middle), candle confirmation. $ = R x $33 a trade, today's XM costs. 2017-22 / 2023-24 / 2025-26")
    say("Setting = bar size, 4h trend, level, candle, stop, target")
    S, tries = [], 0
    K = ["part", "grp", "tf", "tr", "lv", "cd", "st", "ex"]
    allst = []
    for k, g in df.groupby(K):
        if g.per.nunique() < 3 or len(g) < 15:
            continue
        tries += 1
        ok, s = F.line(" ".join(k[2:]), g)
        mu = [g[g.per == p].R.mean() * R.DOL for p in R.PER]
        allst.append((k, min(mu), all(v > 0 for v in mu), s, ok))
        if ok:
            S.append((k, g, s))
    say(f"Tries {tries}, gate passes {len(S)}, positive in all periods {sum(a[2] for a in allst)}")
    A = df[df.part == "A"]
    B = df[df.part == "B"]
    avg = lambda x: " / ".join(f"{x[x.per == p].R.mean() * R.DOL:+.2f}" for p in R.PER) + f" ({100 * (x.R > 0).mean():.0f}% win)"  # noqa: E731
    for grp in R.GROUPS:
        a, b = A[A.grp == grp], B[B.grp == grp]
        say(f"=================== {grp}: all level trades $ " + avg(a) + f" | settings positive in all periods {sum(q[2] for q in allst if q[0][0] == 'A' and q[0][1] == grp)} of {sum(q[0][0] == 'A' and q[0][1] == grp for q in allst)}")
        for c, n in (("lv", "level"), ("cd", "candle"), ("tr", "4h trend"), ("st", "stop"), ("ex", "target"), ("tf", "bars")):
            say(f"  {n:8}: " + " | ".join(f"{v} " + avg(x) for v, x in a.groupby(c)))
        say("  the user's strategy (T20 POC, 2R, tight stop): " + " | ".join(f"{tf} {cd} " + avg(x) for (tf, cd), x in a[(a.tr == "T20") & (a.lv == "POC") & (a.ex == "2R") & (a.st == "TIGHT")].groupby(["tf", "cd"])))
        say("  candles on the EMA crosses (part B): " + " | ".join(f"{ex} {cd} " + avg(x) for (ex, cd), x in b.groupby(["ex", "cd"])))
        for k, mn, pos, s, ok in sorted([q for q in allst if q[0][1] == grp], key=lambda q: -q[1])[:3]:
            say("  best worst-period:" + s + f" [{k[0]}]")
    say("=================== gate passes against random entries in the same 4h trend")
    pa = [(k, g, s) for k, g, s in S if k[0] == "A"]
    jobs = {}
    for k, g, _ in pa:
        for sym, y in g.groupby("sym"):
            jobs.setdefault(sym, []).append((k[1:], y))
    jobs = {s: [((z[0][0],) + z[0][1:], z[1]) for z in v] for s, v in jobs.items()}
    rr = []
    if jobs:
        with Pool(min(6, len(jobs))) as p:
            rr = sum(p.map(rand_task, list(jobs.items()), chunksize=1), [])
    Z = pd.DataFrame(rr, columns=["key", "run", "per", "s", "n"]).groupby(["key", "run", "per"]).sum() if rr else None
    for k, g, s in S:
        say(s + f" [{k[1]}, part {k[0]}]")
        if k[0] == "A":
            z = Z.loc[str(k[1:])]
            z = (z.s / z.n).unstack()
            beat = [100 * (z[p] < g[g.per == p].R.mean()).mean() for p in R.PER]
            say("      random $ " + " / ".join(f"{z[p].mean() * R.DOL:+.2f}" for p in R.PER) + " | beats " + " / ".join(f"{b:.0f}%" for b in beat) + f" -> {'yes' if min(beat) >= 90 else 'no'}")
        say("      " + hand(g)[1])
    if not S:
        say("  none reached this step")
    say(f"({time.time() - t0:.0f}s)")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
