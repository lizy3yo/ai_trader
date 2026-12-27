"""Round 122: 4h 200 EMA trend filter + 20/50 (and other) EMA crossover entries on 5m to 4h charts. Plan: results/ROUND122_PLAN.md
    python tools/round122.py [resume]  -> results/round122/results.txt (+ <SYM>.pkl, not for git)
    python tools/round122.py check     -> engine, signals and trend against plain slow versions
"""
from __future__ import annotations

import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round121 as T  # noqa: E402
U, Q, F, R = T.U, T.Q, T.F, T.R

OUT = R.ROOT / "results/round122"
D = R.DOL
U.TFS.update({"5m": 5, "4h": 240})
STACK, BOTH = (8, 13, 21), (8, 13, 20, 21, 50)
SETS = [(20, 50), (13, 50), (21, 50), (10, 50), (20, 34), (20, 89), (21, 89), (34, 89), (8, 21), (9, 21), (10, 20), (5, 20), (50, 100), (50, 200), STACK, BOTH]
CD, TFS, TR, ST, EX = T.CD, ("5m", "15m", "30m", "1h", "4h"), ("NONE", "P200", "P200X"), ("ATR2", "LOW1"), ("1R", "2R", "3R", "5R", "HOLD", "FLIP")
DIM = (len(SETS), len(CD), len(TFS), len(TR), len(ST), len(EX))
WAIT, NP = 5, 6000
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def st(v):
    return " / ".join(f"{x:+.2f}" for x in v)


class Path5(U.Path15):
    """The same minute path in 5-minute blocks, so a trade can start on any 5-minute bar."""

    def __init__(self, m, mult):
        key = (m.t + np.timedelta64(7, "h")).astype("datetime64[m]").astype("int64") // 5
        self.cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        self.end = np.r_[self.cut[1:], m.n]
        sp = m.sp * mult
        self.o, self.sp, self.m = m.o, sp, m
        self.mn = {1: (-m.l, m.h), -1: (m.h + sp, -(m.l + sp))}
        first = np.zeros(m.n, bool)
        first[self.cut] = True
        self.blk = {d: (np.maximum.reduceat(a, self.cut), np.maximum.reduceat(f, self.cut), np.maximum.reduceat(np.where(first, -np.inf, f), self.cut)) for d, (a, f) in self.mn.items()}

    def minute(self, arr, b, lvl, skip):
        i = self.cut[b][:, None] + np.arange(5)
        ok = (i < self.end[b][:, None]) & (arr[np.minimum(i, len(arr) - 1)] >= lvl[:, None])
        ok[skip, 0] = False
        return self.cut[b] + ok.argmax(1)


def lined(E, s, d):
    return np.all([U.state(E, q) == d for q in T.ALIGN[s]], axis=0)


def crosses(A):
    return A & np.r_[False, ~A[:-1]]


class Mkt:
    def __init__(self, sym):
        self.W = W = U.World(sym)
        self.m = m = W.m
        self.P = {1.0: Path5(m, 1.0), 1.5: Path5(m, 1.5)}
        B = W.B4
        self.up = np.sign(B["C"] - B["E"][200])
        self.nb = B["nb"]
        rng = np.random.default_rng(1220)
        self.tf = {}
        for tf in TFS:
            b = W.low(tf)
            O, k4, n = m.o[b["cut"]], b["k4"], np.arange(b["nb"])
            last = np.minimum(b["end"], m.n - 1)
            per = np.full(b["nb"], -1)
            for p, (lo, hi) in enumerate(R.PER.values()):
                per[(m.t[last] >= np.datetime64(lo)) & (m.t[last] < np.datetime64(hi))] = p
            for d in (1, -1):
                cn = {**Q.candle(b, O, d), "NONE": np.ones(b["nb"], bool)}
                bad = {"P200": self.up != d}
                bad["P200X"] = bad["P200"] | (W.st[(20, 50)] != d)
                on = {"NONE": b["ok"], **{t: b["ok"] & ~v[k4] for t, v in bad.items()}}
                sig, flip = {}, {}
                for s in SETS:
                    A = lined(b["E"], s, d)
                    x = np.flatnonzero(crosses(A) & b["ok"])
                    ns = np.maximum.accumulate(np.where(A, -1, n))
                    for c in CD:
                        y = np.r_[F.next_true(cn[c]), b["nb"]][x]
                        g = (y - x <= WAIT) & (y < b["nb"] - 1)
                        g[g] &= ns[y[g]] < x[g]
                        sig[s, c] = np.unique(y[g][b["ok"][y[g]]])
                    z = crosses(lined(b["E"], s, -d))                       # next crossover the other way
                    nx = np.r_[F.next_true(z), b["nb"]]
                    flip[s] = np.r_[b["end"], m.n - 1][nx[np.minimum(n + 1, b["nb"])]]
                pool = {}
                for t in TR:
                    for p in range(3):
                        i = np.flatnonzero(on[t] & (per == p) & (n < b["nb"] - 1))
                        pool[t, p] = np.sort(rng.choice(i, min(NP, len(i)), replace=False)) if len(i) else i
                el = np.unique(np.concatenate(list(sig.values()) + list(pool.values())))
                pos = np.full(b["nb"], -1)
                pos[el] = np.arange(len(el))
                j, a = b["end"][el], b["atr"][el]
                cap = np.minimum(np.searchsorted(m.t, m.t[j] + U.CAP), m.n - 1)
                lim = {"NONE": cap}
                for t, v in bad.items():
                    nx = np.r_[F.next_true(v), B["nb"]]
                    lim[t] = np.minimum(cap, np.r_[B["end"], m.n - 1][nx[np.minimum(k4[el] + 1, B["nb"])]])
                self.tf[tf, d] = dict(b=b, O=O, sig=sig, flip=flip, pool=pool, on=on, el=el, pos=pos, j=j, per=per[el], lim=lim, **self.fill(b, d, el, j, a, lim))

    def fill(self, b, d, el, j, a, lim):
        m, out = self.m, {}
        for mult, P in self.P.items():
            Z, X = np.empty((len(el), 2, 3, 5), np.float32), np.empty((len(el), 2, 3, 5), np.int32)
            px, sms = m.o[j] + (m.sp[j] * mult if d > 0 else 0.0), []
            ds = (2 * a, np.maximum((px - (b["L"][el] - a)) if d > 0 else ((b["H"][el] + a) - px), 0.5 * a))
            for si, dist in enumerate(ds):
                sm, tm = T.race(P, d, j, px, dist, lim["NONE"])
                for q, t in enumerate(TR):
                    for g in range(5):
                        Z[:, si, q, g], X[:, si, q, g] = T.value(P, d, j, px, dist, sm, tm[g] if g < 4 else sm, lim[t], T.TG[g] if g < 4 else None)
                sms.append(sm)
            out[mult] = (Z, X, px, ds, sms)
        return dict(res=out)

    def flipped(self, tf, d, s, p, q, si, mult):
        """R and exit minute at positions p for the FLIP exit."""
        Y = self.tf[tf, d]
        _, _, px, ds, sm = Y["res"][mult]
        lim = np.minimum(Y["lim"][TR[q]][p], Y["flip"][s][Y["el"][p]])
        return T.value(self.P[mult], d, Y["j"][p], px[p], ds[si][p], sm[si][p], sm[si][p], np.maximum(lim, Y["j"][p] + 1), None)


def task(a):
    sym, want = a
    t0 = time.time()
    M = Mkt(sym)
    t1 = time.time()
    nc = int(np.prod(DIM))
    n, sd = np.zeros((nc, 6), np.int32), np.zeros((nc, 6))
    s2, s15, w = (np.zeros((nc, 3)) for _ in range(3))
    kept = {}
    for ti, tf in enumerate(TFS):
        Y = {d: M.tf[tf, d] for d in (1, -1)}
        for li, s in enumerate(SETS):
            for ci, c in enumerate(CD):
                for ri, tr in enumerate(TR):
                    if want is not None and not any(np.unravel_index(k, DIM)[:4] == (li, ci, ti, ri) for k in want):
                        continue
                    pp = {d: Y[d]["pos"][y[Y[d]["on"][tr][y]]] for d in (1, -1) for y in [Y[d]["sig"][s, c]]}
                    if not len(pp[1]) + len(pp[-1]):
                        continue
                    jj = np.concatenate([Y[d]["j"][pp[d]] for d in (1, -1)])
                    o = np.argsort(jj, kind="stable")
                    jj, dd = jj[o], np.r_[np.zeros(len(pp[1]), int), np.ones(len(pp[-1]), int)][o]
                    pr = np.concatenate([Y[d]["per"][pp[d]] for d in (1, -1)])[o]
                    for si in range(2):
                        for xi in range(6):
                            cid = int(np.ravel_multi_index((li, ci, ti, ri, si, xi), DIM))
                            if want is not None and cid not in want:
                                continue
                            if xi < 5:
                                r, x, r15 = (np.concatenate([Y[d]["res"][mu][k][pp[d], si, ri, xi] for d in (1, -1)])[o] for mu, k in ((1.0, 0), (1.0, 1), (1.5, 0)))
                            else:
                                f = {mu: [M.flipped(tf, d, s, pp[d], ri, si, mu) for d in (1, -1)] for mu in (1.0, 1.5)}
                                r, x = (np.concatenate([q[k] for q in f[1.0]])[o] for k in (0, 1))
                                r15 = np.concatenate([q[0] for q in f[1.5]])[o]
                            k = U.one_at_a_time(jj, x)
                            k = k[pr[k] >= 0]
                            if not len(k):
                                continue
                            v, pk = r[k].astype(float), pr[k]
                            n[cid], sd[cid] = np.bincount(pk * 2 + dd[k], minlength=6), np.bincount(pk * 2 + dd[k], v, 6)
                            s2[cid], s15[cid], w[cid] = np.bincount(pk, v * v, 3), np.bincount(pk, r15[k], 3), np.bincount(pk, v > 0, 3)
                            if want is not None:
                                kept[cid] = (M.m.t[jj[k]], M.m.t[x[k]], v, 1 - 2 * dd[k], pk)
    if want is not None:
        return sym, kept
    # random entries: R by chart, side, trend, period -> (bars, stop, exit); FLIP by crossover set
    pool = {}
    for (tf, d), Y in M.tf.items():
        for (t, p), i in Y["pool"].items():
            q, k = Y["pos"][i], TR.index(t)
            f = {s: np.stack([np.stack([M.flipped(tf, d, s, q, k, si, mu)[0] for si in range(2)], 1) for mu in (1.0, 1.5)], -1).astype(np.float32) for s in SETS}
            pool[tf, d, t, p] = np.stack([Y["res"][mu][0][q][:, :, k] for mu in (1.0, 1.5)], -1), f
    pickle.dump(dict(n=n, sd=sd, s2=s2, s15=s15, w=w, pool=pool), open(OUT / f"{sym}.pkl", "wb"), protocol=4)
    print(f"  {sym}: {n.sum():,} trades, setup {t1 - t0:.0f}s, all {time.time() - t0:.0f}s", flush=True)


def check(sym):
    M = Mkt(sym)
    W, m, rng = M.W, M.m, np.random.default_rng(5)
    B = W.B4
    e, al = B["C"][0], 2 / 201
    E200 = []
    for c in B["C"]:                                                        # plain EMA 200
        e = e + al * (c - e)
        E200.append(e)
    tb = int((np.sign(B["C"] - np.array(E200))[260:] != M.up[260:]).sum())
    bad = tot = sb = sn = 0
    for (tf, d), Y in M.tf.items():
        b, O = Y["b"], Y["O"]
        for i in rng.choice(len(Y["el"]), 50, replace=False):
            y, j = Y["el"][i], int(Y["j"][i])
            q, si, xi, s = rng.integers(3), rng.integers(2), rng.integers(6), SETS[rng.integers(len(SETS))]
            end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1)
            if q:
                for k in range(int(b["k4"][y]) + 1, B["nb"]):
                    if B["end"][k] >= end:
                        break
                    if (B["C"][k] - E200[k]) * d <= 0 or (q == 2 and (B["E"][20][k] - B["E"][50][k]) * d <= 0):
                        end = int(B["end"][k])
                        break
            if xi == 5:
                f = lambda z: all(all(-d * (b["E"][u][z] - b["E"][v][z]) > 0 for u, v in zip(g, g[1:])) for g in T.ALIGN[s])  # noqa: E731
                for z in range(y + 1, b["nb"]):
                    if b["end"][z] >= end:
                        break
                    if f(z) and not f(z - 1):
                        end = int(b["end"][z])
                        break
            for mult in (1.0, 1.5):
                px, a = m.o[j] + (m.sp[j] * mult if d > 0 else 0.0), b["atr"][y]
                dist = 2 * a if si == 0 else max(px - (b["L"][y] - a) if d > 0 else b["H"][y] + a - px, 0.5 * a)
                r, x = F.sim(m, j, px, d, px - d * dist, end, T.TG[xi] if xi < 4 else None, mult, False)
                got = M.flipped(tf, d, s, np.array([i]), q, si, mult) if xi == 5 else (Y["res"][mult][0][i:i + 1, si, q, xi], Y["res"][mult][1][i:i + 1, si, q, xi])
                tot += 1
                bad += abs(got[0][0] - r) > 1e-3 * max(1, abs(r)) or got[1][0] != x
        for s in ((20, 50), STACK, BOTH, SETS[rng.integers(1, 14)]):          # signals, plain loop
            E = {k: (d * b["E"][k]).tolist() for k in s}
            z0 = int(rng.integers(500, b["nb"] - 4500))
            f = lambda z: all(all(E[u][z] > E[v][z] for u, v in zip(g, g[1:])) for g in T.ALIGN[s])  # noqa: E731
            for c in CD:
                ref, t = set(), None
                for i in range(z0, z0 + 4000):
                    now = f(i)
                    t = (i if not f(i - 1) else t) if now else None
                    if t is None or i - t > WAIT:
                        continue
                    C, H, Lo = b["C"], b["H"], b["L"]
                    g, red = d * (C[i] - O[i]) > 0, d * (C[i - 1] - O[i - 1]) < 0
                    if {"NONE": True, "COLOR": g, "CLOSE": C[i] > H[i - 1] if d > 0 else C[i] < Lo[i - 1], "ENGULF": g and red and d * (C[i] - O[i - 1]) >= 0 and d * (O[i] - C[i - 1]) <= 0}[c]:
                        if t > z0 + 10 and b["ok"][t] and b["ok"][i]:
                            ref.add(i)
                        t = None
                got = {int(v) for v in Y["sig"][s, c] if z0 + 20 <= v < z0 + 4000}
                ref = {v for v in ref if v >= z0 + 20}
                sn += len(ref)
                sb += len(got ^ ref)
    return f"{sym}: trades vs the plain engine {tot}, different {bad} | signals vs a plain loop {sn}, different {sb} | 4h bars on the wrong side of the 200 EMA {tb}"


def name(c):
    li, ci, ti, ri, si, xi = np.unravel_index(c, DIM)
    return f"{TFS[ti]:3} {TR[ri]:5} {'/'.join(map(str, SETS[li]))} {CD[ci]} {ST[si]} {EX[xi]}"


NEAR = {(20, 50): [(13, 50), (21, 50), (20, 34), (20, 89), BOTH], (13, 50): [(10, 50), (20, 50)], (21, 50): [(20, 50), (21, 89)], (10, 50): [(13, 50)], (20, 34): [(20, 50)], (20, 89): [(20, 50), (21, 89)],
        (21, 89): [(20, 89), (34, 89), (21, 50)], (34, 89): [(21, 89), (50, 100)], (8, 21): [(9, 21), STACK, (10, 20)], (9, 21): [(8, 21), (10, 20), STACK], (10, 20): [(9, 21), (8, 21)], (5, 20): [(8, 21), (10, 20)],
        (50, 100): [(50, 200), (34, 89)], (50, 200): [(50, 100)], STACK: [(8, 21), (9, 21), BOTH], BOTH: [STACK, (20, 50)]}


def neighbours(c):
    i = [int(v) for v in np.unravel_index(c, DIM)]
    out = [i[:ax] + [v] + i[ax + 1:] for ax in (1, 3, 4) for v in range(DIM[ax]) if v != i[ax]]
    out += [i[:2] + [v] + i[3:] for v in (i[2] - 1, i[2] + 1) if 0 <= v < len(TFS)]
    out += [i[:5] + [v] for v in (i[5] - 1, i[5] + 1) if 0 <= v < 6]
    out += [[SETS.index(s)] + i[1:] for s in NEAR[SETS[i[0]]]]
    return [int(np.ravel_multi_index(z, DIM)) for z in out]


def trades(cells):
    jobs = [(s, set(cells[g])) for g, ss in R.GROUPS.items() for s in ss if cells.get(g)]
    with Pool(4) as p:
        got = p.map(task, jobs, chunksize=1)
    G, out = {s: g for g, ss in R.GROUPS.items() for s in ss}, {}
    for s, kept in got:
        for c, (a, b, r, d, p) in kept.items():
            out.setdefault((G[s], c), []).append(pd.DataFrame(dict(sym=s, tin=a, tout=b, R=r, d=d, per=p)))
    return {k: pd.concat(v) for k, v in out.items()}


def main():
    t0 = time.time()
    if "resume" not in sys.argv:
        with Pool(4) as p:
            p.map(task, [(s, None) for s in R.MARKETS], chunksize=1)
    say("Round 122: 4h 200 EMA trend filter + EMA crossover entries. $ = R x $33 a trade, today's XM costs. 2017-22 / 2023-24 / 2025-26")
    say(f"Setting = chart, 4h trend, crossover, candle, stop, exit. {np.prod(DIM):,} per group. HOLD = until a 4h close on the other side of the 200, FLIP = until the EMAs cross back")
    rng, finals, users = np.random.default_rng(122), {}, {}
    ii = np.array(np.unravel_index(np.arange(int(np.prod(DIM))), DIM))
    for grp, ss in R.GROUPS.items():
        Z = {s: pickle.load(open(OUT / f"{s}.pkl", "rb")) for s in ss}
        n6, s6 = sum(z["n"] for z in Z.values()), sum(z["sd"] for z in Z.values())
        n, s = n6.reshape(-1, 3, 2).sum(2), s6.reshape(-1, 3, 2).sum(2)
        s2, s15, w = (sum(z[k] for z in Z.values()) for k in ("s2", "s15", "w"))
        em, ev, e15 = (np.zeros((len(n), 3)) for _ in range(3))
        for z in Z.values():
            tab = np.zeros((len(SETS), 5, 3, 2, 6, 3, 2, 3))
            for (tf, d, t, p), (a, f) in z["pool"].items():
                if len(a):
                    k = (slice(None), TFS.index(tf), TR.index(t))
                    a = a.astype(float)
                    tab[k + (slice(None), slice(0, 5), p, int(d < 0))] = np.stack([a[..., 0].mean(0), a[..., 0].var(0), a[..., 1].mean(0)], -1)[None]
                    for q, v in f.items():
                        v = v.astype(float)
                        tab[SETS.index(q), k[1], k[2], :, 5, p, int(d < 0)] = np.stack([v[..., 0].mean(0), v[..., 0].var(0), v[..., 1].mean(0)], -1)
            q, nn = tab[ii[0], ii[2], ii[3], ii[4], ii[5]], z["n"].reshape(-1, 3, 2)
            em, ev, e15 = em + (nn * q[..., 0]).sum(2), ev + (nn * q[..., 1]).sum(2), e15 + (nn * q[..., 2]).sum(2)
        with np.errstate(all="ignore"):
            mu, mu15, rm, rs = s / n, s15 / n, em / n, np.sqrt(ev) / n
            t = mu / np.sqrt(np.maximum(s2 / n - mu ** 2, 1e-12) / (n - 1))
            big = n.min(1) >= 10
            good = np.all(mu > 0, 1) & big
            gate = (n[:, 0] >= 100) & (t[:, 0] >= 2) & good & np.all(mu15 > 0, 1)
            lk = []
            for _ in range(20):
                x = rm + rs * rng.standard_normal(rm.shape)
                g = (n[:, 0] >= 100) & (x[:, 0] / rs[:, 0] >= 2) & np.all(x > 0, 1) & np.all(x - (rm - e15 / n) > 0, 1) & big
                lk.append((g.sum(), (g & np.all(x >= rm + 1.2816 * rs, 1)).sum()))
        A = lambda q: st(s[q].sum(0) / n[q].sum(0) * D)  # noqa: E731
        say(f"=================== {grp}: {n.sum():,} trades, positive in all periods {int(good.sum()):,} of {int(big.sum()):,} | gate {int(gate.sum())} (random entries: {np.mean([a for a, _ in lk]):.0f})")
        say(f"  all trades $ {A(big)} | random entries in the same trend $ {st(em[big].sum(0) / n[big].sum(0) * D)}")
        for ax, nm_, names in ((3, "4h trend", TR), (2, "chart", TFS), (1, "candle", CD), (4, "stop", ST), (5, "exit", EX)):
            say(f"  {nm_:8}: " + " | ".join(f"{v} {A(ii[ax] == k)}" for k, v in enumerate(names)))
        u = (ii[0] == 0) & (ii[1] == 0)
        say("  THE USER'S RULE, 20/50 crossover, no candle, average of both stops and all exits:")
        for ri, tr in enumerate(TR):
            say(f"    {tr:5}: " + " | ".join(f"{tf} {A(u & (ii[3] == ri) & (ii[2] == k))}" for k, tf in enumerate(TFS)))
        for k, tf in enumerate(TFS):
            say(f"    P200 {tf:3}: " + " | ".join(f"{x} {A(u & (ii[3] == 1) & (ii[2] == k) & (ii[5] == q))}" for q, x in enumerate(EX)))
        q = u & (ii[3] == 1)
        bs = s6[q].sum(0).reshape(3, 2) / n6[q].sum(0).reshape(3, 2) * D
        say(f"    P200 buys {st(bs[:, 0])} | sells {st(bs[:, 1])} | win {100 * w[q].sum() / n[q].sum():.0f}% | positive in all periods {int(good[q].sum())} of {int(big[q].sum())}, gate {int(gate[q].sum())}")
        S = []
        for c in np.flatnonzero(gate & np.all(mu >= rm + rs, 1)):
            li, ci, ti, ri, si, xi = np.unravel_index(c, DIM)
            tot = np.zeros((200, 3))
            for z in Z.values():
                for p in range(3):
                    for k in range(2):
                        c_n = z["n"][c, p * 2 + k]
                        if c_n:
                            a, f = z["pool"][TFS[ti], 1 - 2 * k, TR[ri], p]
                            tot[:, p] += rng.choice(a[:, si, xi, 0] if xi < 5 else f[SETS[li]][:, si, 0], (200, c_n)).sum(1)
            nb = [q for q in neighbours(c) if big[q]]
            S.append((int(c), 100 * (tot / n[c] < mu[c]).mean(0), np.mean(good[nb]) if nb else 0.0))
        okR = [x for x in S if min(x[1]) >= 90]
        fin = [x for x in okR if x[2] >= 0.6]
        say(f"  gate {int(gate.sum())} -> beat random {len(okR)} (luck alone would give {np.mean([b for _, b in lk]):.0f}) -> good neighbours {len(fin)}")
        for c, beat, nb in sorted(okR, key=lambda x: (x[2] < 0.6, -t[x[0], 0]))[:12]:
            say(f"    {name(c)} | n {n[c, 0]}/{n[c, 1]}/{n[c, 2]} $ {st(mu[c] * D)} t {t[c, 0]:.1f} | 1.5x {st(mu15[c] * D)} | random {st(rm[c] * D)} beats {beat[0]:.0f}/{beat[1]:.0f}/{beat[2]:.0f}% | win {100 * w[c].sum() / n[c].sum():.0f}% | neighbours {100 * nb:.0f}%")
        finals[grp] = [x[0] for x in sorted(fin, key=lambda x: -t[x[0], 0])[:20]]
        k = np.flatnonzero((ii[0] == 0) & (ii[3] == 1) & (n[:, 0] >= 60) & (n.min(1) >= 15))
        users[grp] = k[np.argsort(-np.nan_to_num(np.min(mu[k], 1), nan=-9))[:3]].tolist()
        for c in users[grp]:
            say(f"    20/50 best (seen after): {name(c)} | t {t[c, 0]:.1f} | random {st(rm[c] * D)}")
        del Z
    say("=================== by hand, and against the bots we have")
    G = trades({g: finals[g] + users[g] for g in finals})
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
        for kind, cs in (("survivor", finals[grp]), ("20/50 best", users[grp])):
            for c in cs:
                g = G[grp, c]
                v = g.R * D
                ln = f"  {grp} {kind}: {name(c)} | $ a trade " + st([v[g.per == p].mean() for p in range(3)]) + f" | total ${v.sum():,.0f}, without best 5 ${v.sum() - v.nlargest(5).sum():,.0f} | " + Q.hand(g)[1]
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
