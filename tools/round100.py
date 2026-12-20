"""Round 100: the user's trend / pullback / entry rules (close above-below, engulfing, double top-bottom).

Plan (written before any result): results/ROUND100_PLAN.md
    python tools/round100.py           -> results/round100/results.txt (+ trades.pkl, not for git)
    python tools/round100.py examples  -> results/round100/examples.txt (recent GOLD 1h signals to check on a chart)
Today's XM costs (round 27 "today") and 1.5 x spread; stops / targets on the minute path. Live bots untouched.
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402  (R.R28 -> today's costs; R.sim, R.st_, R.per_of, periods, $33)

OUT = R.ROOT / "results/round100"
OUT.mkdir(parents=True, exist_ok=True)
TFS = ("15m", "1h", "4h")
NEED = {"5m": 3, "15m": 8, "1h": 30, "4h": 120, "D": 600}
ENTRIES = ("E1", "E1+", "E2", "E3", "E3+")
ENAME = {"E1": "close above/below prev body", "E1+": "E1 + retest of prev low/high", "E2": "engulfing wick to wick",
         "E3": "double bottom/top", "E3+": "double bottom/top, full retest"}
EXITS = ("1R", "2R", "3R", "RIDE")
TGT = {"1R": 1.0, "2R": 2.0, "3R": 3.0, "RIDE": None}
NPIV = 3
CAP = 100
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def make_bars(m, tf):
    t = m.t
    if tf == "5m":
        key = t.astype("datetime64[m]").astype("int64") // 5
    elif tf == "15m":
        key = t.astype("datetime64[m]").astype("int64") // 15
    elif tf == "1h":
        key = t.astype("datetime64[h]").astype("int64")
    elif tf == "4h":
        key = (t + np.timedelta64(7, "h")).astype("datetime64[h]").astype("int64") // 4
    else:                                                     # "D": 17:00 New York day
        key = (t + np.timedelta64(7, "h")).astype("datetime64[D]").astype("int64")
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[cut[1:], m.n]
    H, Lo = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut)
    keep = (ends - cut) >= NEED[tf]
    cut, ends, H, Lo = cut[keep], ends[keep], H[keep], Lo[keep]
    O, C = m.o[cut], m.c[ends - 1]
    pc = pd.Series(C).shift(1)
    tr = pd.concat([pd.Series(H - Lo), (pd.Series(H) - pc).abs(), (pd.Series(Lo) - pc).abs()], axis=1).max(axis=1)
    return {"cut": cut, "O": O, "H": H, "L": Lo, "C": C, "t": m.t[cut], "nb": len(cut),
            "atr": tr.rolling(14).mean().to_numpy()}


def pivots(H, Lo, n):
    s = pd.Series(H)
    lh = s.shift(1).rolling(n).max().to_numpy()                 # n bars to the left
    rh = s[::-1].shift(1).rolling(n).max().to_numpy()[::-1]     # n bars to the right
    s2 = pd.Series(Lo)
    ll = s2.shift(1).rolling(n).min().to_numpy()
    rl = s2[::-1].shift(1).rolling(n).min().to_numpy()[::-1]
    return (H >= lh) & (H > rh), (Lo <= ll) & (Lo < rl)


def scan(B, n=NPIV):
    """One pass over the bars. Returns trend state after each close (+1 / -1 / 0) and the signals
    {entry: [(bar, side, stop price)]}. Pivots at bar p are used only from bar p + n (when they are known)."""
    O, H, Lo, C, A, nb = B["O"], B["H"], B["L"], B["C"], B["atr"], B["nb"]
    ph, pl = pivots(H, Lo, n)
    state = np.zeros(nb, np.int8)
    sig = {e: [] for e in ENTRIES}
    piv = []                                   # alternating [type, bar, price]; type +1 high, -1 low
    last = {1: np.nan, -1: np.nan}
    st, brk = 0, -1
    tr = {1: (O, H, Lo, C), -1: (-O, -Lo, -H, -C)}   # sell side = buy logic on mirrored prices

    def add(tp, p, px):
        if piv and piv[-1][0] == tp:
            if (px > piv[-1][2]) if tp == 1 else (px < piv[-1][2]):
                piv[-1] = [tp, p, px]
        else:
            piv.append([tp, p, px])
        last[tp] = piv[-1][2] if piv[-1][0] == tp else last[tp]

    def one23(c):
        for w in (piv[-3:], piv[-4:-1]):
            if len(w) < 3 or w[2][1] <= brk:
                continue
            a, b, z = w
            if a[0] == -1 and z[2] > a[2] and c > b[2]:
                return 1
            if a[0] == 1 and z[2] < a[2] and c < b[2]:
                return -1
        return 0

    pb = None
    for i in range(nb):
        p = i - n
        if p >= n:
            if ph[p]:
                add(1, p, H[p])
            if pl[p]:
                add(-1, p, Lo[p])
        new = False
        if st == 1 and C[i] < last[-1]:
            st, brk = 0, i
        elif st == -1 and C[i] > last[1]:
            st, brk = 0, i
        if st == 0:
            st = one23(C[i])
            new = st != 0
        state[i] = st
        if st == 0 or not np.isfinite(A[i]):
            pb = None
            continue
        o, h, lo, c = tr[st]
        if new or pb is None or pb["d"] != st:
            pb = {"d": st, "hi": h[i], "hb": i, "lo": np.inf, "lb": -1, "used": set(), "b1": -1, "neck": -np.inf,
                  "rb": -1, "ri": -1}
            continue
        if h[i] > pb["hi"]:                                    # new high -> a new pullback can start
            pb.update(hi=h[i], hb=i, lo=np.inf, lb=-1, used=set(), b1=-1, neck=-np.inf, rb=-1, ri=-1)
            continue
        if lo[i] < pb["lo"]:
            pb["lo"], pb["lb"] = lo[i], i
        valid = pb["lb"] >= 0 and (pb["lb"] - pb["hb"] - 1) > 3
        body_prev = max(o[i - 1], c[i - 1])
        b1 = pb["b1"]
        if b1 >= 0 and min(o[i], c[i]) < lo[b1]:               # a body closed below the first bottom -> it moves
            pb.update(b1=i, neck=-np.inf, rb=-1, ri=-1)
        elif b1 < 0 and valid:
            b1 = pb["lb"]
            pb.update(b1=b1, neck=h[b1 + 1:i].max() if i > b1 + 1 else -np.inf, rb=-1, ri=-1)
        elif b1 >= 0 and i - b1 > 5 and pb["neck"] >= lo[b1] + 0.5 * A[b1]:
            if lo[i] <= lo[b1] + 0.25 * A[i]:
                pb["rb"] = i
            if lo[i] <= lo[b1]:
                pb["ri"] = i
        stop = pb["lo"] - 0.1 * A[i]
        up_close = c[i] > body_prev
        cand = []
        if valid:
            if up_close:
                cand.append("E1")
                if lo[i] < lo[i - 1]:
                    cand.append("E1+")
            if lo[i] < lo[i - 1] and c[i] > h[i - 1] and c[i] > o[i]:
                cand.append("E2")
        for e, r in (("E3", pb["rb"]), ("E3+", pb["ri"])):
            if r >= 0 and r < i <= r + 5 and up_close:
                cand.append(e)
        for e in cand:
            if e not in pb["used"]:
                pb["used"].add(e)
                sig[e].append((i, st, stop * st))              # back to the real price
        if pb["b1"] >= 0 and i > pb["b1"]:
            pb["neck"] = max(pb["neck"], h[i])
    return state, sig


def run_market(sym):
    m = R.R28.Mkt(sym)
    rows = []
    for tf in TFS:
        B = make_bars(m, tf)
        state, sig = scan(B)
        nb, cut = B["nb"], B["cut"]
        off = {d: np.flatnonzero(state != d) for d in (1, -1)}
        for e in ENTRIES:
            for x in EXITS:
                free = -1
                for k, d, S in sig[e]:
                    if k + 1 >= nb:
                        continue
                    j = int(cut[k + 1])
                    if j <= free:
                        continue
                    sp = m.sp[j]
                    dist = (m.o[j] + sp - S) if d > 0 else (S - m.o[j])
                    if dist <= 3 * sp:
                        continue
                    if x == "RIDE":
                        q = int(np.searchsorted(off[d], k, "right"))
                        eb = int(off[d][q]) + 1 if q < len(off[d]) else nb
                    else:
                        eb = k + 1 + CAP
                    eod = eb >= nb
                    end = m.n - 1 if eod else int(cut[eb])
                    R1, xm = R.sim(m, j, end, d, dist, TGT[x], 1.0, eod)
                    dist15 = dist + (0.5 * sp if d > 0 else 0.0)
                    R15, _ = R.sim(m, j, end, d, dist15, TGT[x], 1.5, eod)
                    free = xm
                    rows.append((sym, tf, e, x, B["t"][k], k, d, R1, R15, min(eb, nb - 1) - (k + 1),
                                 dist / B["atr"][k], m.t[j], m.t[xm]))
    print(f"  {sym}: {len(rows)} trades", flush=True)
    return rows


def rand_task(args):
    sym, tf, x, trades, draws, seed = args
    m = R.R28.Mkt(sym)
    B = make_bars(m, tf)
    rng = np.random.default_rng(seed)
    bt = B["t"]
    lo = np.searchsorted(bt, bt - np.timedelta64(60, "D"))
    hi = np.searchsorted(bt, bt + np.timedelta64(60, "D"), "right") - 1
    res = np.full((draws, len(trades)), np.nan)
    for i, (k, d, hb, ratio) in enumerate(trades):
        a, b = max(int(lo[k]), 20), min(int(hi[k]), B["nb"] - 2)
        if b <= a:
            continue
        for r in range(draws):
            k2 = int(rng.integers(a, b + 1))
            if k2 == k or not np.isfinite(B["atr"][k2]):
                continue
            j = int(B["cut"][k2 + 1])
            eb = k2 + 1 + max(hb, 1)
            eod = eb >= B["nb"]
            end = m.n - 1 if eod else int(B["cut"][eb])
            res[r, i] = R.sim(m, j, end, d, ratio * B["atr"][k2], TGT[x], 1.0, eod)[0]
    return sym, res


def examples():
    m = R.R28.Mkt("GOLD")
    B = make_bars(m, "1h")
    state, sig = scan(B)
    out = ["Recent GOLD 1-hour signals (bar times New York; XM server time = NY + 7 h). Entry = next bar's open.",
           "Check a few on your chart: trend, pullback, trigger candle and stop should match your rules.", ""]
    for e in ENTRIES:
        out.append(f"== {e}: {ENAME[e]}")
        for k, d, S in sig[e][-8:]:
            out.append(f"   signal candle {pd.Timestamp(B['t'][k]):%Y-%m-%d %H:%M} NY  {'BUY ' if d > 0 else 'SELL'}"
                       f"  close {B['C'][k]:.2f}  stop {S:.2f}")
    (OUT / "examples.txt").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            rows = [r for part in p.map(run_market, R.MARKETS) for r in part]
        df = pd.DataFrame(rows, columns=["sym", "tf", "entry", "exit", "t", "k", "d", "R1", "R15", "hb", "ratio",
                                         "tin", "tout"])
        df.to_pickle(f)
    df["per"] = df.t.map(R.per_of)
    df = df[df.per.notna()]
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    say("Round 100: the user's trend / pullback rules - today's XM costs, $ = R x $33 a trade (x 0.30 for $500 x 2%)")
    say("B = 2017-22, C = 2023-24, E = 2025-26; '$/wk' = all markets of the group at once. Entries: "
        + "; ".join(f"{k} {v}" for k, v in ENAME.items()))
    say()
    keys = ["tf", "entry", "exit"]
    surv = []
    for grp in R.GROUPS:
        say(f"=================== {grp}")
        G = df[df.grp == grp]
        allp = 0
        for key, g in G.groupby(keys, sort=False):
            r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
            r15 = {p: R.st_(g[g.per == p].R15)[1] for p in R.PER}
            allp += all(r[p][1] > 0 for p in R.PER)
            ok = (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0
                  and r["EXAM"][1] > 0 and all(r15[p] > 0 for p in R.PER))
            say(f"{key[0]:3} {key[1]:3} {key[2]:4} | {R.fmt(g, 'BUILD')} | {R.fmt(g, 'CHECK')} | {R.fmt(g, 'EXAM')}"
                f" | 1.5x {r15['BUILD']:+.3f} {r15['CHECK']:+.3f} {r15['EXAM']:+.3f} {'GATE' if ok else ''}")
            if ok:
                surv.append((grp, *key))
        say(f"-- positive in all three periods: {allp} of {G.groupby(keys).ngroups}")
        say()
    say("=================== per entry type, all bar sizes / exits / markets pooled (average R, $ a trade)")
    for e in ENTRIES:
        S = df[df.entry == e]
        say(f"  {e:3} " + "  ".join(f"{p[:1]} {S[S.per == p].R1.mean():+.3f}R (${S[S.per == p].R1.mean() * R.DOL:+.2f})"
                                    for p in R.PER) + f"  win {100 * (S.R1 > 0).mean():.0f}%")
    say("=================== per market, all tries pooled")
    for sym in R.MARKETS:
        S = df[df.sym == sym]
        say(f"  {sym:7} " + "  ".join(f"{p[:1]} {S[S.per == p].R1.mean():+.3f}R (${S[S.per == p].R1.mean() * R.DOL:+.2f})"
                                     for p in R.PER))
    say()
    say(f"=================== gate survivors: {len(surv)}")
    for grp, tf, e, x in surv:
        g = df[(df.grp == grp) & (df.tf == tf) & (df.entry == e) & (df.exit == x)]
        draws = int(min(200, max(40, 600_000 // max(len(g), 1))))
        args = [(sym, tf, x, list(zip(gs.k, gs.d, gs.hb, gs.ratio)), draws, 100 + i)
                for i, sym in enumerate(R.GROUPS[grp]) if len(gs := g[g.sym == sym])]
        with Pool(4) as p:
            parts = dict(p.map(rand_task, args))
        beats = []
        for pset in (("BUILD",), ("CHECK", "EXAM")):
            act, rnd = [], []
            for sym, res in parts.items():
                gs = g[g.sym == sym]
                msk = gs.per.isin(pset).to_numpy()
                act.append(gs.R1.to_numpy()[msk])
                rnd.append(res[:, msk])
            act, rnd = np.concatenate(act), np.concatenate(rnd, axis=1)
            rm = np.nanmean(rnd, axis=1)
            beats.append((act.mean() > rm).mean() * 100)
            say(f"  {grp} {tf} {e} {x} {'+'.join(pset):11}: actual {act.mean():+.3f}R vs random {np.nanmean(rm):+.3f}R,"
                f" beats {beats[-1]:.0f}% of {draws}")
        say(f"  -> {'beats random' if min(beats) >= 90 else 'FAILS the random control'}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    examples() if "examples" in sys.argv else main()
