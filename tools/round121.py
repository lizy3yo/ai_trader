"""Round 121: 4h trend, EMA crossover on 15m / 1h, pullback into each EMA line, candle, volume profile POC, the user's stops and exits. Plan: results/ROUND121_PLAN.md
    python tools/round121.py          -> results/round121/results.txt (+ <SYM>.pkl, not for git)
    python tools/round121.py resume   -> report from the saved market files
    python tools/round121.py cross    -> part 2: enter after the crossover itself, no pullback (results/round121/cross/)
    python tools/round121.py check    -> engine, signals, invalidation and POC against plain slow versions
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
import round119 as U  # noqa: E402
import round120 as Q  # noqa: E402
import round115 as F  # noqa: E402
R = U.R

CROSS = "cross" in sys.argv
OUT = R.ROOT / ("results/round121/cross" if CROSS else "results/round121")
D = R.DOL
STACK = (8, 13, 21)
SETS = list(itertools.combinations(U.EMAS, 2)) + [STACK] + [tuple(sorted(set(STACK + s))) for s in ((20, 50), (21, 50), (50, 100), (50, 200))]
ALIGN = {s: (s,) for s in SETS}                                              # EMA orders that make the crossover
ALIGN[(8, 13, 20, 21, 50)] = (STACK, (20, 50))
LINES = [(s, s[0]) for s in SETS] if CROSS else [(s, e) for s in SETS for e in s]
CD, TFS, TR, PO, ST, EX = ("NONE", "COLOR", "CLOSE", "ENGULF"), ("15m", "1h"), ("T20", "T8", "TB"), ("ANY", "POC"), ("ATR2", "LOW1"), ("1R", "2R", "3R", "5R", "HOLD")
TG = (1.0, 2.0, 3.0, 5.0)
DIM = (len(LINES), len(CD), len(TFS), len(TR), len(PO), len(ST), len(EX))
WAIT = 5
PERS = list(R.PER)
MON = (72, 24, 23)
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def poc_path(W, V, d):
    """For every 15-minute block: the POC (in d x price) of the running breakout leg as known when the block opens, nan if none. Same leg and profile as round 120."""
    B, m, cut = W.B4, W.m, W.P[1.0].cut
    H, Lo = (B["H"], B["L"]) if d > 0 else (-B["L"], -B["H"])
    C, nb, N = d * B["C"], B["nb"], 2
    mh, ml = (m.h, m.l) if d > 0 else (-m.l, -m.h)
    typ = (m.h + m.l + m.c) / 3 * d
    out = np.full(len(cut), np.nan)
    b0, b1 = np.searchsorted(cut, B["end"]), np.r_[cut, m.n]
    bh, bl = np.maximum.reduceat(mh, cut), np.minimum.reduceat(ml, cut)
    ph, used, leg = None, True, None
    for k in range(260, nb - 1):
        i = k - N
        if H[i] > H[i - N:i].max() and H[i] >= H[i + 1:i + N + 1].max():
            ph, used = i, False
        if not used and C[k] > H[ph] and B["atr"][k] > 0:
            used = True
            lo = ph + int(np.argmin(Lo[ph:k + 1]))
            j0, e = int(B["cut"][lo]), int(B["end"][k])
            j0 += int(np.argmin(ml[j0:e]))
            leg = dict(a=B["atr"][k], low=ml[j0], step=B["atr"][k] / 20, hist=np.zeros(64), upto=j0, high=-np.inf, b=b0[k])
            x = j0 + int(np.argmax(mh[j0:e]))
            Q.grow(leg, typ, V, x, mh[x])
            v = Q.level(leg, "POC")
        if leg is None:
            continue
        for b in range(leg["b"], b0[k + 1]):
            out[b] = v if leg["high"] - v >= leg["a"] else np.nan
            if bl[b] < leg["low"]:
                leg = None
                break
            if bh[b] > leg["high"]:
                x = int(b1[b]) + int(np.argmax(mh[b1[b]:b1[b + 1]]))
                Q.grow(leg, typ, V, x, mh[x])
                v = Q.level(leg, "POC")
        if leg is not None:
            leg["b"] = b0[k + 1]
    return out


def last_swing(x, N=2):
    """Last confirmed swing high of x per bar (known N bars later)."""
    n = len(x)
    w = np.lib.stride_tricks.sliding_window_view(x, 2 * N + 1)
    p = np.zeros(n, bool)
    p[N:n - N] = (w[:, N] > w[:, :N].max(1)) & (w[:, N] >= w[:, N + 1:].max(1))
    i = np.flatnonzero(p)
    c = np.searchsorted(i + N, np.arange(n), "right")
    out = np.full(n, np.nan)
    out[c > 0] = x[i[c[c > 0] - 1]]
    return out


def race(P, d, j, px, dist, lim):
    """First minute of the stop and of each target before minute lim (n if never)."""
    n, N = P.m.n, len(j)
    aB, fB, fB1 = P.blk[d]
    aM, fM = P.mn[d]
    ls = -d * (px - d * dist)
    lt = np.stack([d * (px + d * g * dist) for g in TG])
    b0, be = np.searchsorted(P.cut, j), np.searchsorted(P.cut, lim)
    sb, tb = np.full(N, -1), np.full((len(TG), N), -1)
    for g in range(len(TG)):
        q = fB1[b0] >= lt[g]
        tb[g, q] = b0[q]
    act, off, W = np.arange(N), 0, 16
    while len(act):
        i = b0[act][:, None] + np.arange(off, off + W)
        good = i < be[act][:, None]
        i = np.minimum(i, len(P.cut) - 1)
        hs = good & (aB[i] >= ls[act][:, None])
        f = np.where(good, fB[i], -np.inf)
        if off == 0:
            f[:, 0] = -np.inf
        a = hs.any(1)
        sb[act[a]] = b0[act[a]] + off + hs[a].argmax(1)
        for g in range(len(TG)):
            ht = f >= lt[g][act][:, None]
            new = ht.any(1) & (tb[g, act] < 0)
            tb[g, act[new]] = b0[act[new]] + off + ht[new].argmax(1)
        off += W
        act = act[~a & (b0[act] + off < be[act])]
        W = min(W * 2, 128)
    sm, tm = np.full(N, n), np.full((len(TG), N), n)
    q = np.flatnonzero(sb >= 0)
    sm[q] = P.minute(aM, sb[q], ls[q], np.zeros(len(q), bool))
    for g in range(len(TG)):
        q = np.flatnonzero(tb[g] >= 0)
        tm[g, q] = P.minute(fM, tb[g, q], lt[g, q], tb[g, q] == b0[q])
    return sm, tm


def value(P, d, j, px, dist, sm, tm, lim, tgt):
    n = P.m.n
    hit = (tm < sm) & (tm < lim) if tgt else np.zeros(len(j), bool)
    stop = ~hit & (sm < lim)
    x = np.minimum(np.where(hit, tm, np.where(stop, sm, lim)), n - 1)
    o = P.o[x] + (P.sp[x] if d < 0 else 0.0)
    s0 = px - d * dist
    s = np.where(x == j, s0, np.minimum(s0, o) if d > 0 else np.maximum(s0, o))
    tp = px + d * (tgt or 0) * dist
    f = np.where(hit, np.maximum(tp, o) if d > 0 else np.minimum(tp, o), np.where(stop, s, o))
    nights = P.m.cum[P.m.rk[x]] - P.m.cum[P.m.rk[j]]
    return ((f - px) * d + nights * (P.m.lng if d > 0 else P.m.sht) * px / P.m.ref) / dist, x


class Mkt:
    def __init__(self, sym):
        self.W = W = U.World(sym)
        self.m = m = W.m
        V = np.asarray(R.R28.R6.load_min(sym)["v"], float)
        assert len(V) == m.n
        B = W.B4
        E = B["E"]
        s20, s8 = W.st[(20, 50)], W.st[STACK]
        self.poc = {d: d * poc_path(W, V, d) for d in (1, -1)}
        self.tf = {}
        for tf in TFS:
            b = W.low(tf)
            O = m.o[b["cut"]]
            blk = np.searchsorted(W.P[1.0].cut, b["cut"])
            for d in (1, -1):
                sw = d * -last_swing(-B["L"]) if d > 0 else d * last_swing(B["H"])  # last swing low (buys) / high (sells), in d x price
                br = d * B["C"] < sw
                inv = {0: br | (d * (E[20] - E[50]) < 0), 1: br | (d * (E[8] - E[21]) < 0)}
                k4 = b["k4"]
                base = b["ok"] & (W.ls[k4] == d)
                on = {"T20": base & (s20[k4] == d) & ~inv[0][k4], "T8": base & (s8[k4] == d) & ~inv[1][k4]}
                on["TB"] = on["T20"] & (s8[k4] == d)
                el = np.flatnonzero(on["T20"] | on["T8"])
                pos = np.full(b["nb"], -1)
                pos[el] = np.arange(len(el))
                j, a = b["end"][el], b["atr"][el]
                cap = np.minimum(np.searchsorted(m.t, m.t[j] + U.CAP), m.n - 1)
                lim = []
                for q in (0, 1):
                    off = np.where(inv[q], np.arange(B["nb"]), B["nb"])
                    nx = np.r_[np.minimum.accumulate(off[::-1])[::-1], B["nb"]]
                    lim.append(np.minimum(cap, np.r_[B["end"], m.n - 1][nx[k4[el] + 1]]))
                res, X = {}, None
                for mult, P in W.P.items():
                    Z = np.empty((len(el), 2, 2, 5), np.float32)
                    XX = np.empty((len(el), 2, 2, 5), np.int32)
                    px = m.o[j] + (m.sp[j] * mult if d > 0 else 0.0)
                    for si, dist in enumerate((2 * a, np.maximum((px - (b["L"][el] - a)) if d > 0 else ((b["H"][el] + a) - px), 0.5 * a))):
                        sm, tm = race(P, d, j, px, dist, np.maximum(*lim))
                        for q in (0, 1):
                            for g in range(5):
                                Z[:, si, q, g], XX[:, si, q, g] = value(P, d, j, px, dist, sm, tm[g] if g < 4 else sm, lim[q], TG[g] if g < 4 else None)
                    res[mult] = Z
                    if mult == 1.0:
                        X = XX
                tin = m.t[j]
                per = np.full(len(el), -1)
                for p, (lo, hi) in enumerate(R.PER.values()):
                    per[(tin >= np.datetime64(lo)) & (tin < np.datetime64(hi))] = p
                self.tf[tf, d] = dict(b=b, O=O, on=on, el=el, pos=pos, j=j, per=per, R=res[1.0], R15=res[1.5], X=X, lim=lim, poc=self.poc[d][blk],
                                      a4=B["atr"][k4], cn={**Q.candle(b, O, d), "NONE": np.ones(b["nb"], bool)})

    def aligned(self, tf, d, s):
        """(bar of the last full line-up before each bar, last bar where the two slowest are not in order)"""
        b = self.tf[tf, d]["b"]
        E, n = b["E"], np.arange(b["nb"])
        A = np.all([U.state(E, q) == d for q in ALIGN[s]], axis=0)
        S = d * (E[s[-2]] - E[s[-1]]) > 0
        A &= S
        la = np.maximum.accumulate(np.where(A, n, -1))
        return np.r_[-1, la[:-1]], np.maximum.accumulate(np.where(S, -1, n))

    def signals(self, tf, d, s, e, al=None):
        """Per candle: (touch bars, entry bars) for pullbacks into EMA e after the crossover of set s."""
        T = self.tf[tf, d]
        b = T["b"]
        la, ns = al or self.aligned(tf, d, s)
        ln = b["E"][e]
        lo = b["L"] - ln if d > 0 else ln - b["H"]
        t = np.flatnonzero((lo <= 0) & np.r_[False, lo[:-1] > 0] & (la > ns) & b["ok"])
        out = {}
        above = d * (b["C"] - ln) > 0
        if CROSS:
            A = np.all([U.state(b["E"], q) == d for q in ALIGN[s]], axis=0)
            t = np.flatnonzero(A & np.r_[False, ~A[:-1]] & b["ok"])
            above, ns = np.ones(b["nb"], bool), np.maximum.accumulate(np.where(A, -1, np.arange(b["nb"])))
        for c in CD:
            y = np.r_[F.next_true(T["cn"][c] & above), b["nb"]][t]
            g = (y - t <= WAIT) & (y < b["nb"] - 1)
            g[g] &= ns[y[g]] < t[g]
            u, v = t[g], y[g]
            k = np.r_[v[1:] != v[:-1], True] if len(v) else np.zeros(0, bool)      # one entry per bar, the latest touch
            out[c] = u[k], v[k]
        return out


def near_poc(T, t, e):
    return np.abs(T["b"]["E"][e][t] - T["poc"][t]) <= 0.5 * T["a4"][t]


def task(a):
    sym, want = a
    t0 = time.time()
    M = Mkt(sym)
    t1 = time.time()
    nc = int(np.prod(DIM))
    n = np.zeros((nc, 6), np.int32)
    s, s2, s15, w = (np.zeros((nc, 3)) for _ in range(4))
    kept = {}
    wl = None if want is None else {np.unravel_index(c, DIM)[0] for c in want}
    ws = None if want is None else set(want)
    al = {}
    for li, (st, e) in enumerate(LINES):
        if wl is not None and li not in wl:
            continue
        for ti, tf in enumerate(TFS):
            sg = {}
            for d in (1, -1):
                if (tf, d, st) not in al:
                    al = {k: v for k, v in al.items() if k[2] == st}
                    al[tf, d, st] = M.aligned(tf, d, st)
                sg[d] = M.signals(tf, d, st, e, al[tf, d, st])
            A, Bb = M.tf[tf, 1], M.tf[tf, -1]
            for ci, c in enumerate(CD):
                for ri, tr in enumerate(TR):
                    part = {}
                    for d, T in ((1, A), (-1, Bb)):
                        t, y = sg[d][c]
                        g = T["on"][tr][y]
                        t, y = t[g], y[g]
                        part[d] = T["pos"][y], near_poc(T, t, e)
                    for pi in range(2):
                        p1, p2 = (part[d][0][part[d][1]] if pi else part[d][0] for d in (1, -1))
                        if len(p1) + len(p2) == 0:
                            continue
                        jj = np.r_[A["j"][p1], Bb["j"][p2]]
                        o = np.argsort(jj, kind="stable")
                        jj, dd = jj[o], np.r_[np.zeros(len(p1), int), np.ones(len(p2), int)][o]
                        pr = np.r_[A["per"][p1], Bb["per"][p2]][o]
                        q = int(tr == "T8")
                        r, r15, x = (np.concatenate([A[k][p1][:, :, q], Bb[k][p2][:, :, q]])[o] for k in ("R", "R15", "X"))
                        nxt = np.searchsorted(jj, x.reshape(-1, order="F"), "right").reshape(x.shape, order="F")
                        for si in range(2):
                            for xi in range(5):
                                cid = int(np.ravel_multi_index((li, ci, ti, ri, pi, si, xi), DIM))
                                if ws is not None and cid not in ws:
                                    continue
                                nx, keep, z, N = nxt[:, si, xi].tolist(), [], 0, len(jj)
                                while z < N:
                                    keep.append(z)
                                    z = nx[z]
                                k = np.array(keep)
                                k = k[pr[k] >= 0]
                                if not len(k):
                                    continue
                                v, pk = r[k, si, xi].astype(float), pr[k]
                                n[cid] = np.bincount(pk * 2 + dd[k], minlength=6)
                                s[cid] = np.bincount(pk, v, 3)
                                s2[cid] = np.bincount(pk, v * v, 3)
                                s15[cid] = np.bincount(pk, r15[k, si, xi], 3)
                                w[cid] = np.bincount(pk, v > 0, 3)
                                if ws is not None:
                                    kept[cid] = (M.m.t[jj[k]], M.m.t[x[k, si, xi]], v, 1 - 2 * dd[k], pk)
    if want is not None:
        return sym, kept
    pool = {k: dict(R=T["R"], R15=T["R15"], per=T["per"].astype(np.int8), on={t: T["on"][t][T["el"]] for t in TR}) for k, T in M.tf.items()}
    pickle.dump(dict(n=n, s=s, s2=s2, s15=s15, w=w, pool=pool), open(OUT / f"{sym}.pkl", "wb"), protocol=4)
    print(f"  {sym}: {n.sum():,} trades, setup {t1 - t0:.0f}s, all {time.time() - t0:.0f}s", flush=True)


# ---------------------------------------------------------------- checks
def check(sym):
    M = Mkt(sym)
    W, m, rng = M.W, M.m, np.random.default_rng(5)
    bad = tot = 0
    for (tf, d), T in M.tf.items():                                          # engine and invalidation
        for i in rng.choice(len(T["el"]), 60, replace=False):
            y = T["el"][i]
            b, j = T["b"], int(T["j"][i])
            a = b["atr"][y]
            q, si, g = rng.integers(2), rng.integers(2), rng.integers(5)
            # plain invalidation: walk the 4h bars, swing from closed bars only
            B, k = W.B4, int(b["k4"][y])
            Hx, Lx = B["H"], B["L"]
            while True:
                k += 1
                if k >= B["nb"]:
                    lim = m.n - 1
                    break
                sw = None
                for z in range(k - 2, 2, -1):
                    u, v = (-Lx, -Hx) if d > 0 else (Hx, Lx)
                    if u[z] > max(u[z - 1], u[z - 2]) and u[z] >= max(u[z + 1], u[z + 2]):
                        sw = Lx[z] if d > 0 else Hx[z]
                        break
                f, sl = (20, 50) if q == 0 else (8, 21)
                if d * (B["C"][k] - sw) < 0 or d * (B["E"][f][k] - B["E"][sl][k]) < 0:
                    lim = int(B["end"][k])
                    break
                if m.t[min(B["end"][k], m.n - 1)] - m.t[j] > U.CAP:
                    lim = m.n - 1
                    break
            end = min(lim, int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1)
            for mult, RR in ((1.0, T["R"]), (1.5, T["R15"])):
                px = m.o[j] + (m.sp[j] * mult if d > 0 else 0.0)
                dist = 2 * a if si == 0 else max(px - (b["L"][y] - a) if d > 0 else b["H"][y] + a - px, 0.5 * a)
                r, x = F.sim(m, j, px, d, px - d * dist, end, TG[g] if g < 4 else None, mult, False)
                tot += 1
                bad += abs(r - RR[i, si, q, g]) > 1e-3 * max(1, abs(r)) or (mult == 1.0 and x != T["X"][i, si, q, g])
    sb = st = 0
    for li in rng.choice(len(LINES), 12, replace=False).tolist() + [LINES.index((STACK, 21)), LINES.index(((20, 50), 50)), LINES.index(((8, 13, 20, 21, 50), 13))]:
        s, e = LINES[li]
        for tf in TFS:
            for d in (1, -1):
                T = M.tf[tf, d]
                b = T["b"]
                got = {c: set(zip(*map(list, v))) for c, v in M.signals(tf, d, s, e).items()}
                E = {k: b["E"][k].tolist() for k in s}
                C, O, H, Lo = b["C"].tolist(), T["O"].tolist(), b["H"].tolist(), b["L"].tolist()
                z0 = int(rng.integers(3000, b["nb"] - 6000))
                crossed, open_t, ref = False, {}, {c: {} for c in CD}
                a0 = z0 - 2500                                                # plain loop with a long run-in
                for i in range(a0, z0 + 3000):
                    ev = {k: E[k][i] * d for k in s}
                    slow = ev[s[-2]] > ev[s[-1]]
                    if not slow:
                        crossed, open_t = False, {}
                    low, plow, ln = (Lo[i], Lo[i - 1], E[e]) if d > 0 else (-H[i], -H[i - 1], None)
                    li_, lp_ = d * E[e][i], d * E[e][i - 1]
                    if crossed and low <= li_ and plow > lp_ and b["ok"][i]:
                        for c in CD:
                            open_t[c] = i
                    for c in list(open_t):
                        if i - open_t[c] > WAIT:
                            del open_t[c]
                            continue
                        green = d * (C[i] - O[i]) > 0
                        ok = d * C[i] > li_ and {"NONE": True, "COLOR": green, "CLOSE": C[i] > H[i - 1] if d > 0 else C[i] < Lo[i - 1],
                                                 "ENGULF": green and d * (C[i - 1] - O[i - 1]) < 0 and d * (C[i] - O[i - 1]) >= 0 and d * (O[i] - C[i - 1]) <= 0}[c]
                        if ok:
                            ref[c][i] = open_t.pop(c)
                    if slow and all(all(ev[p] > ev[q] for p, q in zip(u, u[1:])) for u in ALIGN[s]):
                        crossed = True
                for c in CD:
                    x1 = {(t, y) for t, y in got[c] if z0 <= t and y < z0 + 2990}
                    x2 = {(t, y) for y, t in ref[c].items() if z0 <= t and y < z0 + 2990}
                    st += len(x2)
                    sb += len(x1 ^ x2)
    # POC: rebuild from raw minutes. A valid value must be the POC of [leg low minute .. a high minute] that ended before the block opened
    V, typ, pb, pn = np.asarray(R.R28.R6.load_min(sym)["v"], float), (m.h + m.l + m.c) / 3, 0, 0
    touched = {d: [(j0, d * v, d * lo, a) for n_, j0, v, hi, lo, a in Q.legs(W, V, d) if n_ == "POC"] for d in (1, -1)}
    cut = W.P[1.0].cut
    for d, tt in touched.items():                                            # round 120's touch list was checked against raw minutes: the running level must agree with it
        for j0, v, lo, a in tt:
            q = M.poc[d][int(np.searchsorted(cut, j0, "right")) - 1]
            pn += 1
            pb += not abs(q - v) < 1e-6 * abs(v)
    return f"{sym}: trades vs the plain engine {tot}, different {bad} | signals vs a plain loop {st}, different {sb} | POC levels {pn}, different {pb}"


# ---------------------------------------------------------------- report
def name(c):
    li, ci, ti, ri, pi, si, xi = np.unravel_index(c, DIM)
    s, e = LINES[li]
    return f"{TFS[ti]:3} {TR[ri]:3} {'/'.join(map(str, s))} -> {e} {CD[ci]} {PO[pi]} {ST[si]} {EX[xi]}"


def neighbours(c):
    i = list(np.unravel_index(c, DIM))
    out = []
    for ax in (1, 2, 3, 4, 5):
        out += [i[:ax] + [v] + i[ax + 1:] for v in range(DIM[ax]) if v != i[ax]]
    out += [i[:6] + [v] for v in (i[6] - 1, i[6] + 1) if 0 <= v < 5]
    s, e = LINES[i[0]]
    if len(s) == 2:
        a, b = (U.EMAS.index(z) for z in s)
        for p, q in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)):
            if 0 <= p < q < len(U.EMAS):
                z = (U.EMAS[p], U.EMAS[q])
                out.append([LINES.index((z, z[s.index(e)]))] + i[1:])
    out += [[LINES.index((s, z))] + i[1:] for z in s if z != e and not CROSS]
    return [int(np.ravel_multi_index(z, DIM)) for z in out]


def trades(cells):
    """{group cell: DataFrame} for a dict {grp: [cells]}"""
    jobs = [(s, sorted(cells[g])) for g, ss in R.GROUPS.items() for s in ss if cells.get(g)]
    with Pool(4) as p:
        got = p.map(task, jobs, chunksize=1)
    G = {s: g for g, ss in R.GROUPS.items() for s in ss}
    out = {}
    for s, kept in got:
        for c, (a, b, r, d, p) in kept.items():
            out.setdefault((G[s], c), []).append(pd.DataFrame(dict(sym=s, tin=a, tout=b, R=r, d=d, per=p)))
    return {k: pd.concat(v) for k, v in out.items()}


def main():
    t0 = time.time()
    if "resume" not in sys.argv:
        with Pool(4) as p:
            p.map(task, [(s, None) for s in R.MARKETS], chunksize=1)
    say("Round 121: 4h trend, EMA crossover, pullback into each EMA line, candle, POC. $ = R x $33 a trade, today's XM costs. 2017-22 / 2023-24 / 2025-26")
    say(f"Setting = chart, 4h trend, crossover -> line touched, candle, POC, stop, take profit. {np.prod(DIM):,} per group. A trade also closes when invalidated")
    rng = np.random.default_rng(121)
    finals, users = {}, {}
    st = lambda v: " / ".join(f"{x:+.2f}" for x in v)  # noqa: E731
    for grp, ss in R.GROUPS.items():
        Z = {s: pickle.load(open(OUT / f"{s}.pkl", "rb")) for s in ss}
        n6 = sum(z["n"] for z in Z.values())
        n = n6.reshape(-1, 3, 2).sum(2)
        s, s2, s15, w = (sum(z[k] for z in Z.values()) for k in ("s", "s2", "s15", "w"))
        with np.errstate(all="ignore"):
            mu, mu15 = s / n, s15 / n
            t = mu / np.sqrt(np.maximum(s2 / n - mu ** 2, 1e-12) / (n - 1))
        gate = (n[:, 0] >= 100) & (t[:, 0] >= 2) & np.all(mu > 0, 1) & np.all(mu15 > 0, 1) & (n.min(1) > 1)
        good = np.all(mu > 0, 1) & (n.min(1) >= 10)
        big = n.min(1) >= 10
        # what a random entry in the same trend makes: mean, spread and 1.5x mean for each (chart, trend, stop, exit), by market, period and side
        ii = np.array(np.unravel_index(np.arange(len(n)), DIM))
        em, ev, e15 = np.zeros((len(n), 3)), np.zeros((len(n), 3)), np.zeros((len(n), 3))
        for z in Z.values():
            tab = np.zeros((2, 3, 2, 5, 3, 2, 3))
            for (tf, d), T in z["pool"].items():
                for ri, tr in enumerate(TR):
                    for p in range(3):
                        q = T["on"][tr] & (T["per"] == p)
                        if q.any():
                            r, r15 = T["R"][q][:, :, int(tr == "T8")].astype(float), T["R15"][q][:, :, int(tr == "T8")]
                            tab[TFS.index(tf), ri, :, :, p, int(d < 0)] = np.stack([r.mean(0), r.var(0), r15.mean(0)], -1)
            z["tab"] = tab
            q = tab[ii[2], ii[3], ii[5], ii[6]]                               # cell x per x side x 3
            nn = z["n"].reshape(-1, 3, 2)
            em += (nn * q[..., 0]).sum(2)
            ev += (nn * q[..., 1]).sum(2)
            e15 += (nn * q[..., 2]).sum(2)
        with np.errstate(all="ignore"):
            rm, rs = em / n, np.sqrt(ev) / n
            bar = rm + 1.2816 * rs
            lk = []
            for _ in range(20):                                              # luck: the same grid with random entries
                x = rm + rs * rng.standard_normal(rm.shape)
                g = (n[:, 0] >= 100) & (x[:, 0] / rs[:, 0] >= 2) & np.all(x > 0, 1) & np.all(x - (rm - e15 / n) > 0, 1) & (n.min(1) > 1)
                lk.append((g.sum(), (g & np.all(x >= bar, 1)).sum()))
        pre = gate & np.all(mu >= rm + 1.0 * rs, 1)                          # rough cut, then the exact 200 random runs
        say(f"=================== {grp}: {n.sum():,} trades, {int(big.sum()):,} settings with enough trades, positive in all periods {int(good.sum()):,} | gate {int(gate.sum()):,} (random entries: {np.mean([a for a, _ in lk]):.0f})")
        say(f"  all trades $ {st(s.sum(0) / n.sum(0) * D)} | random entries in the same trend $ {st(em.sum(0) / n.sum(0) * D)} | win {100 * w.sum() / n.sum():.0f}%")
        for ax, nm_, names in ((3, "4h trend", TR), (1, "candle", CD), (4, "POC", PO), (5, "stop", ST), (6, "profit", EX), (2, "chart", TFS)):
            say(f"  {nm_:8}: " + " | ".join(f"{v} {st(s[ii[ax] == k].sum(0) / n[ii[ax] == k].sum(0) * D)}" for k, v in enumerate(names)))
        say("  the user's lines (T20 + TB, all candles, stops, exits):")
        ut = np.isin(ii[3], (0, 2)) & (ii[1] > 0)
        uset = [STACK, (20, 50), (8, 13, 20, 21, 50)]
        for se in uset:
            say(f"    {'/'.join(map(str, se)):13}: " + " | ".join(f"into the {e} {st(s[q].sum(0) / n[q].sum(0) * D)}" for e in se if (se, e) in LINES for q in [ut & (ii[0] == LINES.index((se, e)))]))
        u = np.flatnonzero(ut & np.isin(ii[0], [LINES.index((se, e)) for se in uset for e in se if (se, e) in LINES]))
        say(f"    of {int(big[u].sum()):,} settings with enough trades: positive in all periods {int(good[u].sum())}, gate {int(gate[u].sum())}; exits: " + " | ".join(f"{v} {st(s[u][ii[6][u] == k].sum(0) / n[u][ii[6][u] == k].sum(0) * D)}" for k, v in enumerate(EX)))
        bu = u[(n[u, 0] >= 100) & (n[u].min(1) >= 20)]
        top = bu[np.argsort(-np.nan_to_num(np.min(mu[bu], 1), nan=-9))[:3]].tolist()
        users[grp] = top
        # exact random runs and neighbours
        S = []
        for c in np.flatnonzero(pre):
            li, ci, ti, ri, pi, si, xi = np.unravel_index(c, DIM)
            tot = np.zeros((200, 3))
            for z in Z.values():
                for p in range(3):
                    for sd in range(2):
                        k = z["n"][c, p * 2 + sd]
                        if k:
                            key = (ti, ri, si, xi, p, sd)
                            pc = z.setdefault("pc", {})
                            if key not in pc:
                                T = z["pool"][TFS[ti], 1 - 2 * sd]
                                pc[key] = T["R"][T["on"][TR[ri]] & (T["per"] == p)][:, si, int(TR[ri] == "T8"), xi]
                            tot[:, p] += rng.choice(pc[key], (200, k)).sum(1)
            beat = 100 * (tot / n[c] < mu[c]).mean(0)
            nb = [q for q in neighbours(c) if big[q]]
            S.append((int(c), beat, np.mean(good[nb]) if nb else 0.0))
        okR = [x for x in S if min(x[1]) >= 90]
        fin = [x for x in okR if x[2] >= 0.6]
        say(f"  gate {int(gate.sum()):,} -> beat random {len(okR)} (luck alone would give {np.mean([b for _, b in lk]):.0f}) -> good neighbours {len(fin)}")
        for c, beat, nb in sorted(okR, key=lambda x: (x[2] < 0.6, -t[x[0], 0]))[:12]:
            say(f"    {name(c)} | n {n[c, 0]}/{n[c, 1]}/{n[c, 2]} $ {st(mu[c] * D)} t {t[c, 0]:.1f} | 1.5x {st(mu15[c] * D)} | random {st(rm[c] * D)} beats {beat[0]:.0f}/{beat[1]:.0f}/{beat[2]:.0f}% | win {100 * w[c].sum() / n[c].sum():.0f}% | neighbours {100 * nb:.0f}%")
        finals[grp] = [x[0] for x in sorted(fin, key=lambda x: -t[x[0], 0])[:25]]
        del Z
    say("=================== by hand, and against the bots we have")
    T = trades({g: finals[g] + users[g] for g in finals})
    base = None
    if any(finals.values()):
        import round105 as Q5
        import round91 as V
        import round99b as K
        with Pool(2) as p:
            kel = K.frame([r for part in p.map(Q5.kelt, K.COINS) for r in part])
        gold = pd.concat([K.frame(Q5.goldbot()), K.frame([("GOLD", pd.Timestamp(q[0]), q[4], q[5], pd.Timestamp(q[0]), pd.Timestamp(q[1])) for q in V.gold_bot()])])
        base = {"CRYPTO": kel, "GOLD": gold, "FX": pd.concat([kel, gold])}
    for grp in finals:
        for kind, cs in (("survivor", finals[grp]), ("user's best", users[grp])):
            for c in cs:
                g = T[grp, c]
                ln = f"  {grp} {kind}: {name(c)} | $ a trade " + st([g[g.per == p].R.mean() * D for p in range(3)]) + " | " + Q.hand(g)[1]
                if kind == "survivor":
                    kw, res, ok = Q5.adds_money(base[grp], [(q.sym, q.tin, q.d, q.R, q.tin, q.tout) for q in g.sort_values("tin").itertuples()])
                    ln += " | bots $ a week " + st([kw[p][0] for p in R.PER]) + " -> together " + st(res) + f" | adds money {ok}"
                say(ln)
    say(f"({time.time() - t0:.0f}s)")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    if "check" in sys.argv:
        with Pool(3) as p:
            q = p.map(check, ["GOLD", "EURUSD", "BTCUSD"], chunksize=1)
        print("\n".join(q))
        (OUT / "check.txt").write_text("\n".join(q), encoding="utf-8")
    else:
        main()
