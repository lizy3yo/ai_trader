"""Round 119: the user's way of trading - 4h EMA trend + LH/LL structure + pullback, EMA crossover entry on 15m / 30m / 1h. Plan: results/ROUND119_PLAN.md
    python tools/round119.py          -> results/round119/results.txt (+ <SYM>.npz trade lists, not for git)
    python tools/round119.py resume   -> the same from the saved trades (needs the .npz files of a full run)
    python tools/round119.py check    -> compares the fast trade engine with the plain one and looks for future data
"""
from __future__ import annotations

import itertools
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round112 as A  # noqa: E402

OUT = R.ROOT / "results/round119"
EMAS = (5, 8, 9, 10, 13, 20, 21, 34, 50, 89, 100, 144, 200)
ENT = list(itertools.combinations(EMAS, 2)) + [(8, 13, 21)]
TFS = {"15m": 15, "30m": 30, "1h": 60}
CTX, EXITS = ("none", "LS", "LP"), ("2R", "RIDE")
CAP = np.timedelta64(30, "D")
PERS = list(R.PER)
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def nm(e):
    return "/".join(map(str, e))


def bars(m, mins, need):
    """17:00 New York grid. cut = first minute, end = first minute after the bar."""
    key = (m.t + np.timedelta64(7, "h")).astype("datetime64[m]").astype("int64") // mins
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    end = np.r_[cut[1:], m.n]
    H, Lo, C = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[end - 1]
    k = (end - cut) >= need
    cut, end, H, Lo, C = cut[k], end[k], H[k], Lo[k], C[k]
    pc = np.r_[np.nan, C[:-1]]
    return dict(cut=cut, end=end, H=H, L=Lo, C=C, nb=len(C), atr=pd.Series(np.fmax(H, pc) - np.fmin(Lo, pc)).rolling(14).mean().to_numpy(),
                E={n: A.ema(C, n) for n in EMAS})


def state(E, e):
    """+1 up, -1 down, 0 neither (stack only)."""
    v = [E[n] for n in e]
    return np.where(np.all([a > b for a, b in zip(v, v[1:])], axis=0), 1, np.where(np.all([a < b for a, b in zip(v, v[1:])], axis=0), -1, 0))


def structure(H, Lo, N=2):
    """Per bar: +1 = last two confirmed swing highs and lows both rising, -1 = both falling, else 0. A swing is known N bars later."""
    n = len(H)

    def last2(x):
        p = np.zeros(n, bool)
        w = np.lib.stride_tricks.sliding_window_view(x, 2 * N + 1)
        mid = w[:, N]
        p[N:n - N] = (mid > w[:, :N].max(1)) & (mid >= w[:, N + 1:].max(1))
        i = np.flatnonzero(p)
        c = np.searchsorted(i + N, np.arange(n), "right")               # swings confirmed by bar k
        a, b = np.full(n, np.nan), np.full(n, np.nan)
        ok = c >= 2
        a[ok], b[ok] = x[i[c[ok] - 1]], x[i[c[ok] - 2]]
        return a, b
    h1, h2 = last2(H)
    l1, l2 = last2(-Lo)
    l1, l2 = -l1, -l2
    return np.where((h1 > h2) & (l1 > l2), 1, np.where((h1 < h2) & (l1 < l2), -1, 0))


class Path15:
    """Minute path condensed to 15-minute blocks, for a fast exact 'which comes first' search."""

    def __init__(self, m, mult):
        key = (m.t + np.timedelta64(7, "h")).astype("datetime64[m]").astype("int64") // 15
        self.cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        self.end = np.r_[self.cut[1:], m.n]
        sp = m.sp * mult
        self.o, self.sp, self.m = m.o, sp, m
        self.mn = {1: (-m.l, m.h), -1: (m.h + sp, -(m.l + sp))}          # (adverse, favourable), hit when >= level
        first = np.zeros(m.n, bool)
        first[self.cut] = True
        self.blk = {d: (np.maximum.reduceat(a, self.cut), np.maximum.reduceat(f, self.cut), np.maximum.reduceat(np.where(first, -np.inf, f), self.cut)) for d, (a, f) in self.mn.items()}

    def minute(self, arr, b, lvl, skip):
        """First minute in block b with arr >= lvl (skip = ignore the block's first minute)."""
        i = self.cut[b][:, None] + np.arange(15)
        ok = (i < self.end[b][:, None]) & (arr[np.minimum(i, len(arr) - 1)] >= lvl[:, None])
        ok[skip, 0] = False
        return self.cut[b] + ok.argmax(1)

    def run(self, d, j, px, dist, ends):
        """j = entry minutes (block starts). ends = list of block indexes where a rider must leave. -> stop minute, target minute (2R), both n if never within 30 days / the last end."""
        n, N = self.m.n, len(j)
        aB, fB, fB1 = self.blk[d]
        aM, fM = self.mn[d]
        ls, lt = -d * (px - d * dist), d * (px + d * 2 * dist)
        b0 = np.searchsorted(self.cut, j)
        cap = np.searchsorted(self.m.t[self.cut], self.m.t[j] + CAP)
        last = np.minimum(np.max(ends, axis=0) if len(ends) else cap, cap)
        sb, tb = np.full(N, -1), np.full(N, -1)
        t0 = fB1[b0] >= lt
        tb[t0] = b0[t0]
        act, off, W = np.arange(N), 0, 16
        while len(act):
            i = b0[act][:, None] + np.arange(off, off + W)
            good = i < cap[act][:, None]
            i = np.minimum(i, len(self.cut) - 1)
            hs = good & (aB[i] >= ls[act][:, None])
            ht = good & (fB[i] >= lt[act][:, None])
            if off == 0:
                ht[:, 0] = False
            a, t = hs.any(1), ht.any(1)
            sb[act[a]] = b0[act[a]] + off + hs[a].argmax(1)
            new = t & (tb[act] < 0)
            tb[act[new]] = b0[act[new]] + off + ht[new].argmax(1)
            off += W
            act = act[~a & (b0[act] + off < cap[act]) & ((tb[act] < 0) | (b0[act] + off < last[act]))]
            W = min(W * 2, 128)
        sm, tm = np.full(N, n), np.full(N, n)
        q = np.flatnonzero(sb >= 0)
        sm[q] = self.minute(aM, sb[q], ls[q], np.zeros(len(q), bool))
        q = np.flatnonzero(tb >= 0)
        tm[q] = self.minute(fM, tb[q], lt[q], tb[q] == b0[q])
        return sm, tm, cap

    def value(self, d, j, px, dist, x, how):
        """how: 0 stop, 1 target, 2 leave at the open of minute x -> R after swaps."""
        n = self.m.n
        x = np.minimum(x, n - 1)
        o = self.o[x] + (self.sp[x] if d < 0 else 0.0)
        st, tp = px - d * dist, px + d * 2 * dist
        s = np.where(x == j, st, np.minimum(st, o) if d > 0 else np.maximum(st, o))
        g = np.maximum(tp, o) if d > 0 else np.minimum(tp, o)
        f = np.where(how == 0, s, np.where(how == 1, g, o))
        nights = self.m.cum[self.m.rk[x]] - self.m.cum[self.m.rk[j]]
        return ((f - px) * d + nights * (self.m.lng if d > 0 else self.m.sht) * px / self.m.ref) / dist


def outcome(P, d, j, px, dist, endb, ride):
    """-> R, exit minute. endb = block index where the 4h trend flips (rider only)."""
    sm, tm, cap = P.run(d, j, px, dist, [endb] if ride else [])
    return settle(P, d, j, px, dist, sm, tm, cap, endb, ride)


def settle(P, d, j, px, dist, sm, tm, cap, endb, ride):
    capm = np.r_[P.cut, P.m.n][np.minimum(np.minimum(cap, endb) if ride else cap, len(P.cut))]
    if ride:
        stop = sm < capm
        x, how = np.where(stop, sm, capm), np.where(stop, 0, 2)
    else:
        tgt = (tm < sm) & (tm < capm)
        stop = ~tgt & (sm < capm)
        x, how = np.where(tgt, tm, np.where(stop, sm, capm)), np.where(tgt, 1, np.where(stop, 0, 2))
    return P.value(d, j, px, dist, x, how), np.minimum(x, P.m.n - 1)


class World:
    def __init__(self, sym):
        self.m = m = R.R28.Mkt(sym)
        self.P = {1.0: Path15(m, 1.0), 1.5: Path15(m, 1.5)}
        self.B4 = B = bars(m, 240, 120)
        self.ls = structure(B["H"], B["L"])
        self.st, self.flip, self.pull = {}, {}, {}
        for e in ENT:
            s = self.st[e] = state(B["E"], e)
            for d in (1, -1):
                off = np.where(s != d, np.arange(B["nb"]), B["nb"])
                f = np.r_[np.minimum.accumulate(off[::-1])[::-1], B["nb"]]              # first bar >= k where the trend is not d
                self.flip[e, d] = np.searchsorted(self.P[1.0].cut, np.r_[B["end"], m.n][f])     # block where that bar has closed
                t = (B["L"] <= B["E"][e[0]]) if d > 0 else (B["H"] >= B["E"][e[0]])
                self.pull[e, d] = t | np.r_[False, t[:-1]] | np.r_[False, False, t[:-2]]
        self.LB = {}

    def low(self, tf):
        if tf not in self.LB:
            mins = TFS[tf]
            b = bars(self.m, mins, mins // 3)
            b["k4"] = np.searchsorted(self.B4["end"], b["end"], "right") - 1            # last 4h bar closed by then
            b["hh"] = pd.Series(b["H"]).rolling(10).max().to_numpy()
            b["ll"] = pd.Series(b["L"]).rolling(10).min().to_numpy()
            b["ok"] = (np.arange(b["nb"]) >= 260) & (b["k4"] >= 260) & np.isfinite(b["atr"]) & (b["atr"] > 0) & (b["end"] < self.m.n - 1)
            self.LB[tf] = b
        return self.LB[tf]

    def orders(self, b, i, d, mult):
        """Entry minute, price and stop distance for signals on lower bars i."""
        j = b["end"][i]
        px = self.m.o[j] + (self.m.sp[j] * mult if d > 0 else 0.0)
        a = b["atr"][i]
        far = (px - (b["ll"][i] - 0.1 * a)) if d > 0 else ((b["hh"][i] + 0.1 * a) - px)
        return j, px, np.clip(far, a, 5 * a)


def trends(e):
    return [("E1", (20, 50)), ("E2", (8, 13, 21))] + ([("E3", e)] if len(e) == 2 else [])


def one_at_a_time(j, x):
    """Greedy: next trade is the first entry after the previous exit."""
    nx = np.searchsorted(j, x, "right").tolist()
    keep, p, n = [], 0, len(j)
    while p < n:
        keep.append(p)
        p = nx[p]
    return np.array(keep, dtype=int)


def task(sym):
    t0 = time.time()
    W = World(sym)
    m, K, cols = W.m, [], {k: [] for k in ("key", "j", "x", "R", "R15", "d", "ratio")}
    for tf in TFS:
        b = W.low(tf)
        for ei, e in enumerate(ENT):
            s = state(b["E"], e)
            parts = {}
            for d in (1, -1):
                i = np.flatnonzero((s == d) & np.r_[False, s[:-1] != d] & b["ok"])
                k4 = b["k4"][i]
                tr = trends(e)
                on = {t: W.st[te][k4] == d for t, te in tr}
                q = np.any(list(on.values()), axis=0)
                i, k4 = i[q], k4[q]
                if not len(i):
                    continue
                fl = {t: W.flip[te, d][k4] for t, te in tr}
                res = {}
                for mult, P in W.P.items():
                    j, px, dist = W.orders(b, i, d, mult)
                    live = [np.where(on[t][q], fl[t], 0) for t, _ in tr]
                    sm, tm, cap = P.run(d, j, px, dist, live)
                    res[mult, "2R"] = settle(P, d, j, px, dist, sm, tm, cap, None, False)
                    for t, _ in tr:
                        res[mult, t] = settle(P, d, j, px, dist, sm, tm, cap, fl[t], True)
                    if mult == 1.0:
                        ratio = dist / b["atr"][i]
                for t, te in tr:
                    for c in CTX:
                        g = on[t][q] & (True if c == "none" else W.ls[k4] == d) & (W.pull[te, d][k4] if c == "LP" else True)
                        for ex in EXITS:
                            r, x = res[1.0, "2R" if ex == "2R" else t]
                            r15 = res[1.5, "2R" if ex == "2R" else t][0]
                            parts.setdefault((t, c, ex), []).append((j[g], x[g], r[g], r15[g], np.full(g.sum(), d), ratio[g]))
            for (t, c, ex), ps in parts.items():
                a = [np.concatenate(z) for z in zip(*ps)]
                o = np.argsort(a[0], kind="stable")
                a = [z[o] for z in a]
                keep = one_at_a_time(a[0], a[1])
                if len(keep):
                    for n, z in zip(("j", "x", "R", "R15", "d", "ratio"), a):
                        cols[n].append(z[keep])
                    cols["key"].append(np.full(len(keep), len(K)))
                    K.append((tf, ei, t, c, ex))
    c = {n: np.concatenate(z) for n, z in cols.items()}
    tin, tout = m.t[c["j"]], m.t[c["x"]]
    per = np.full(len(tin), -1)
    for p, (a, z) in enumerate(R.PER.values()):
        per[(tin >= np.datetime64(a)) & (tin < np.datetime64(z))] = p
    np.savez(OUT / f"{sym}.npz", key=c["key"].astype(np.int32), tin=tin, tout=tout, R=c["R"], R15=c["R15"], d=c["d"].astype(np.int8), ratio=c["ratio"].astype(np.float32), per=per.astype(np.int8), K=np.array(K, dtype=object))
    ok = per >= 0
    ix = c["key"][ok] * 3 + per[ok]
    f = lambda w: np.bincount(ix, w, minlength=len(K) * 3).reshape(-1, 3)  # noqa: E731
    r = c["R"][ok]
    print(f"  {sym}: {len(r):,} trades, {time.time() - t0:.0f}s", flush=True)
    return sym, K, np.bincount(ix, minlength=len(K) * 3).reshape(-1, 3), f(r), f(r * r), f(c["R15"][ok]), f((r > 0).astype(float))


def trades(sym, keys):
    z = np.load(OUT / f"{sym}.npz", allow_pickle=True)
    K = [tuple(k) for k in z["K"]]
    want = {K.index(k): k for k in keys if k in set(K)}
    key = z["key"]
    q = np.isin(key, list(want)) & (z["per"] >= 0)
    d = pd.DataFrame({n: z[n][q] for n in ("key", "tin", "tout", "R", "R15", "d", "ratio", "per")})
    d["set"] = d.key.map(want)
    d["sym"] = sym
    return d


def rand_task(a):
    """Every trade moved to a random lower bar while the same 4h EMA trend holds: same side, stop in ATR, exit. 20 runs -> sums per (setting, run, period)."""
    sym, keys = a
    T = trades(sym, keys)
    W = World(sym)
    rng = np.random.default_rng(119)
    P, m, out = W.P[1.0], W.m, []
    lim = [(np.datetime64(a), np.datetime64(b)) for a, b in R.PER.values()]
    for key, g in T.groupby("set"):
        tf, ei, t, c, ex = key
        te = dict(trends(ENT[ei]))[t]
        b = W.low(tf)
        tb = m.t[np.minimum(b["end"], m.n - 1)]
        for (d, per), y in g.groupby(["d", "per"]):
            ok = np.flatnonzero(b["ok"] & (W.st[te][b["k4"]] == d) & (tb >= lim[per][0]) & (tb < lim[per][1]))
            if not len(ok):
                continue
            i = rng.choice(ok, (20, len(y)))
            fi = i.ravel()
            j = b["end"][fi]
            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
            dist = np.tile(y.ratio.to_numpy(float), 20) * b["atr"][fi]
            r, _ = outcome(P, d, j, px, dist, W.flip[te, d][b["k4"][fi]], ex == "RIDE")
            for run, v in enumerate(r.reshape(20, -1).sum(1)):
                out.append((key, run, per, v, len(y)))
    return out


def check(sym):
    """Fast engine vs the plain minute engine (round 99) on random signals, and no future data in the 4h state."""
    W = World(sym)
    m, rng, L_ = W.m, np.random.default_rng(3), []
    bad = n = 0
    for tf in TFS:
        b = W.low(tf)
        for d in (1, -1):
            for mult in (1.0, 1.5):
                i = np.sort(rng.choice(np.flatnonzero(b["ok"] & (W.st[20, 50][b["k4"]] == d)), 60, replace=False))
                j, px, dist = W.orders(b, i, d, mult)
                P = W.P[mult]
                fl = W.flip[(20, 50), d][b["k4"][i]]
                for ride in (False, True):
                    r, x = outcome(P, d, j, px, dist, fl, ride)
                    for q in range(len(i)):
                        cap = np.searchsorted(m.t[P.cut], m.t[j[q]] + CAP)
                        eb = min(cap, fl[q]) if ride else cap
                        end = int(P.cut[eb]) if eb < len(P.cut) else m.n
                        if end >= m.n:
                            continue
                        r0, x0 = R.sim(m, int(j[q]), end, d, dist[q], None if ride else 2.0, mult, False)
                        n += 1
                        bad += abs(r0 - r[q]) > 1e-6 or x0 != x[q]
    # future data: cut the minutes, rebuild, the state seen by old bars must not change
    ch = tot = 0
    c = W.B4["end"][W.B4["nb"] // 2]
    H, Lo, C = (W.B4[k][: W.B4["nb"] // 2 + 1] for k in "HLC")
    ch += int((structure(H, Lo) != W.ls[: len(H)]).sum())
    tot += len(H)
    for e in ((20, 50), (8, 13, 21)):
        ch += int((state({k: A.ema(C, k) for k in EMAS}, e) != W.st[e][: len(H)]).sum())
        tot += len(H)
    b = W.low("15m")
    late = int((W.B4["end"][b["k4"][b["ok"]]] > b["end"][b["ok"]]).sum())
    return f"{sym}: fast vs plain engine: {bad} of {n} differ | 4h states that change when later bars are removed: {ch} of {tot} | lower bars using an unfinished 4h bar: {late}"


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    if "check" in sys.argv:
        with Pool(3) as p:
            s = "\n".join(p.map(check, ["GOLD", "EURUSD", "BTCUSD"]))
        print(s, f"\n{time.time() - t0:.0f}s")
        (OUT / "check.txt").write_text(s, encoding="utf-8")
        return
    if "resume" in sys.argv:                                              # trades already simulated: only redo the report and the later checks
        res = pickle.load(open(OUT / "stats.pkl", "rb"))
    else:
        with Pool(6) as p:
            res = p.map(task, R.MARKETS, chunksize=1)
        pickle.dump(res, open(OUT / "stats.pkl", "wb"))
    report(res)
    say(f"({time.time() - t0:.0f}s)")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


def report(res):
    D = R.DOL
    G = {}
    for sym, K, n, s, ss, s15, w in res:
        grp = next(g for g, v in R.GROUPS.items() if sym in v)
        for i, k in enumerate(K):
            z = G.setdefault((grp,) + tuple(k), np.zeros((5, 3)))
            z += np.array([n[i], s[i], ss[i], s15[i], w[i]])
    rows = []
    for k, (n, s, ss, s15, w) in G.items():
        with np.errstate(all="ignore"):
            mu = s / n
            t = mu / np.sqrt(np.maximum(ss / n - mu ** 2, 1e-12) / np.maximum(n - 1, 1))
        rows.append(k + tuple(n) + tuple(mu) + tuple(t) + tuple(s15 / np.maximum(n, 1)) + (w.sum() / max(n.sum(), 1),))
    T = pd.DataFrame(rows, columns=["grp", "tf", "ei", "tr", "ctx", "ex"] + [f"{a}{p}" for a in ("n", "m", "t", "s") for p in range(3)] + ["win"])
    T["pos"] = (T[["m0", "m1", "m2"]] > 0).all(axis=1)
    T["gate"] = (T.n0 >= 100) & (T.t0 >= 2) & T.pos & (T[["s0", "s1", "s2"]] > 0).all(axis=1)
    T["nb"] = T.groupby(["grp", "tf", "tr", "ctx", "ex"]).pos.transform("mean")

    def ln(r):
        return (f"{r.grp:6} 4h {r.tr} {r.ctx:4} | {r.tf} {nm(ENT[r.ei]):8} {r.ex:4} | " + " / ".join(f"n{int(r[f'n{p}']):5d} ${r[f'm{p}'] * D:+6.2f} t{r[f't{p}']:+5.1f}" for p in range(3))
                + " | 1.5x " + " / ".join(f"${r[f's{p}'] * D:+.2f}" for p in range(3)) + f" | win {100 * r.win:.0f}%")
    say("Round 119: 4h trend + structure, EMA crossover entry on a lower timeframe. $ = R x $33 a trade, today's XM costs. 2017-22 / 2023-24 / 2025-26")
    say("E1 = 20/50 on 4h, E2 = 8/13/21 stack on 4h, E3 = the entry's own pair on 4h. LS = lower high + lower low (or HH + HL), LP = LS + pullback to the 4h fast EMA")
    say("=================== MAIN QUESTION: the user's own setup")
    i20, i8 = ENT.index((20, 50)), ENT.index((8, 13, 21))
    for grp in R.GROUPS:
        for tr, ei in (("E1", i20), ("E2", i8)):
            for _, r in T[(T.grp == grp) & (T.tr == tr) & (T.ei == ei) & (T.ctx != "none")].sort_values(["ctx", "tf", "ex"]).iterrows():
                say("  " + ln(r) + ("  GATE" if r.gate else ""))
    say(f"=================== all {len(T):,} tries: {int(T.gate.sum())} pass the first gate, {int(T.pos.sum())} positive in all periods")
    for (g, tf), x in T.groupby(["grp", "tf"], sort=False):
        w = [np.average(x[f"m{p}"].fillna(0), weights=x[f"n{p}"]) * D for p in range(3)]
        say(f"  {g:6} {tf:3}: all trades $" + " / ".join(f"{v:+.2f}" for v in w) + f" | positive in all periods {int(x.pos.sum())} of {len(x)} | gate {int(x.gate.sum())}")
    say("=================== does each piece help? ($ a trade, all settings)")
    for g in R.GROUPS:
        for col, lab in (("ctx", "structure"), ("tr", "4h trend"), ("ex", "exit")):
            say(f"  {g:6} {lab:9}: " + " | ".join(f"{v} " + " / ".join(f"{np.average(x[f'm{p}'].fillna(0), weights=x[f'n{p}']) * D:+.2f}" for p in range(3)) for v, x in T[T.grp == g].groupby(col, sort=False)))
        y = T[T.grp == g].groupby("ei").apply(lambda x: pd.Series([np.average(x[f"m{p}"].fillna(0), weights=x[f"n{p}"]) * D for p in range(3)]), include_groups=False)
        best = y.min(axis=1).sort_values(ascending=False).index[:5]
        say(f"  {g:6} best entry EMAs by worst period: " + " | ".join(f"{nm(ENT[e])} " + " / ".join(f"{v:+.2f}" for v in y.loc[e]) for e in best) + f" | 20/50: " + " / ".join(f"{v:+.2f}" for v in y.loc[i20]) + " | 8/13/21: " + " / ".join(f"{v:+.2f}" for v in y.loc[i8]))
    S = T[T.gate].copy()
    say("=================== gate passes against random entries in the same 4h trend (20 runs) and their neighbours")
    if not len(S):
        say("  none reached this step")
        return
    keys = {}
    for r in S.itertuples():
        for s in R.GROUPS[r.grp]:
            keys.setdefault(s, []).append((r.tf, r.ei, r.tr, r.ctx, r.ex))
    with Pool(6) as p:
        rr = p.map(rand_task, list(keys.items()), chunksize=1)
    Z = pd.concat([pd.DataFrame(q, columns=["set", "run", "per", "s", "n"]).assign(set=lambda d: d.set.map(str), grp=next(g for g, v in R.GROUPS.items() if s in v)) for s, q in zip(keys, rr)])
    Z = Z.groupby(["grp", "set", "run", "per"])[["s", "n"]].sum()
    Z["m"] = Z.s / Z.n
    beat, rnd = [], []
    for r in S.itertuples():
        u = Z.m.loc[(r.grp, str((r.tf, r.ei, r.tr, r.ctx, r.ex)))].unstack()
        beat.append([100 * (u[p] < getattr(r, f"m{p}")).mean() for p in range(3)])
        rnd.append([u[p].mean() for p in range(3)])
    S["beat"], S["rnd"] = beat, rnd
    S["okR"], S["okN"] = [min(b) >= 90 for b in beat], S.nb >= 0.6
    for g, x in S.groupby("grp"):
        say(f"  {g}: {len(x)} gate passes, {int(x.okR.sum())} beat random, {int(x.okN.sum())} have good neighbours, {int((x.okR & x.okN).sum())} both")
    F = S[S.okR & S.okN]
    for _, r in S.assign(z=S.okR.astype(int) + S.okN).sort_values(["z", "t0"], ascending=False).head(25).iterrows():
        say("  " + ln(r) + " | random $" + " / ".join(f"{v * D:+.2f}" for v in r.rnd) + " beats " + " / ".join(f"{v:.0f}%" for v in r.beat) + f" | neighbours {100 * r.nb:.0f}%" + (" PASS" if r.okR and r.okN else ""))
    say("=================== against the bots we have ($ a week at the bots' own worst drop)")
    if not len(F):
        say("  none reached this step")
        return
    import round91 as V
    import round99b as K
    import round105 as Q
    with Pool(2) as p:
        kel = K.frame([r for part in p.map(Q.kelt, K.COINS) for r in part])
    gold = K.frame(Q.goldbot())
    play = K.frame([("GOLD", pd.Timestamp(t[0]), t[4], t[5], pd.Timestamp(t[0]), pd.Timestamp(t[1])) for t in V.gold_bot()])
    base = {"CRYPTO": kel, "GOLD": pd.concat([gold, play]), "FX": pd.concat([kel, gold])}
    for _, r in F.iterrows():
        k = (r.tf, r.ei, r.tr, r.ctx, r.ex)
        g = pd.concat([trades(s, [k]) for s in R.GROUPS[r.grp]])
        w = K.frame([(q.sym, q.tin, q.d, q.R, q.tin, q.tout) for q in g.itertuples()])
        b = base[r.grp]
        a, c, t = ({p: K.curve(y, p) for p in R.PER} for y in (b, w, pd.concat([b, w])))
        eq = lambda q: [q[p][0] * a[p][1] / q[p][1] if q[p][1] < 0 else np.nan for p in R.PER]  # noqa: E731
        say("  " + f"{r.grp} 4h {r.tr} {r.ctx} | {r.tf} {nm(ENT[r.ei])} {r.ex}: bots " + " / ".join(f"${a[p][0]:+.1f}" for p in R.PER) + " | alone " + " / ".join(f"${v:+.1f}" for v in eq(c)) + " | together "
            + " / ".join(f"${v:+.1f}" for v in eq(t)) + f" | adds money: {all(v > a[p][0] for v, p in zip(eq(t), R.PER))}")


if __name__ == "__main__":
    main()
