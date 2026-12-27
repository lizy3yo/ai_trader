"""Round 123: the 20/50 EMA zone as support - red body pulls back into the zone, engulfing candle enters. Plan: results/ROUND123_PLAN.md
    python tools/round123.py [resume]  -> results/round123/results.txt (+ <SYM>.pkl, not for git)
    python tools/round123.py check     -> trades, signals and exits against plain slow versions, and the two drawn trades
Runs on the grid engine of round 122 with its own signals and exit.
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
import round122 as X  # noqa: E402
T, U, Q, F, R = X.T, X.U, X.Q, X.F, X.R

OUT = R.ROOT / "results/round123"
OUT.mkdir(parents=True, exist_ok=True)
D, TFS, TR = X.D, X.TFS, X.TR
SETS = [(20, 50), (13, 50), (21, 50), (10, 50), (20, 34), (20, 89), (21, 89), (34, 89), (8, 21), (9, 21), (10, 20), (5, 20), (50, 100), (50, 200)]
CDS = list(itertools.product(("BODY", "WICK"), ("ENG+CL", "ENG", "CL"), ("ALL", "FIRST")))
CD, ST, EX = tuple(" ".join(c) for c in CDS), ("ATR2", "LOW1"), ("1R", "2R", "3R", "5R", "HOLD", "BREAK")
DIM = (len(SETS), len(CD), len(TFS), len(TR), len(ST), len(EX))
NEAR = {s: [v for v in vs if v in SETS] for s, vs in X.NEAR.items() if s in SETS}
GAP = 0.05
L = X.L
say, st = X.say, X.st


def signals(b, O, s, d):
    """Signal bars per rule. All in d x price, so sells are buys of the mirror."""
    f, w, o, c = d * b["E"][s[0]], d * b["E"][s[1]], d * O, d * b["C"]
    h, lo = (b["H"], b["L"]) if d > 0 else (-b["L"], -b["H"])
    n = np.arange(b["nb"])
    bot, up = np.minimum(o, c), f > w
    cross = X.crosses(up) & b["ok"]
    x = np.maximum.accumulate(np.where(cross, n, -1))                       # last crossover
    dead = np.maximum.accumulate(np.where(~up | (bot < w), n, -1))          # last bar that ends a setup
    away = np.maximum.accumulate(np.where(bot > f, n, -1))                  # last whole body above the fast line
    p = lambda v: np.r_[v[0], v[:-1]]  # noqa: E731
    fresh = (x >= 0) & (dead <= x) & (n - 1 > x) & (p(p(away)) >= x)        # the cross bar itself may still have a body beyond the slow line
    red, green = p(c) < p(o), c > o
    eng = green & red & (c >= p(o)) & (o <= p(c) + GAP * b["atr"])
    cl = green & red & (c > p(h))
    out = {}
    for ci, (touch, kind, which) in enumerate(CDS):
        t = p(bot if touch == "BODY" else lo) <= p(f)
        y = np.flatnonzero(fresh & t & {"ENG+CL": eng & cl, "ENG": eng, "CL": cl}[kind] & b["ok"] & (n < b["nb"] - 1))
        if which == "FIRST" and len(y):
            y = y[np.r_[True, x[y][1:] != x[y][:-1]]]
        out[ci] = y
    return out


class Mkt(X.Mkt):
    def __init__(self, sym):
        self.W = W = U.World(sym)
        self.m = m = W.m
        self.P = {1.0: X.Path5(m, 1.0), 1.5: X.Path5(m, 1.5)}
        B = W.B4
        self.up, self.nb, self.tf = np.sign(B["C"] - B["E"][200]), B["nb"], {}
        rng = np.random.default_rng(1230)
        for tf in TFS:
            b = W.low(tf)
            O, k4, n = m.o[b["cut"]], b["k4"], np.arange(b["nb"])
            last = np.minimum(b["end"], m.n - 1)
            per = np.full(b["nb"], -1)
            for p, (lo, hi) in enumerate(R.PER.values()):
                per[(m.t[last] >= np.datetime64(lo)) & (m.t[last] < np.datetime64(hi))] = p
            for d in (1, -1):
                bad = {"P200": self.up != d}
                bad["P200X"] = bad["P200"] | (W.st[(20, 50)] != d)
                on = {"NONE": b["ok"], **{t: b["ok"] & ~v[k4] for t, v in bad.items()}}
                sig, flip = {}, {}
                for s in SETS:
                    for ci, y in signals(b, O, s, d).items():
                        sig[s, CD[ci]] = y
                    z = X.crosses(d * (b["C"] - b["E"][s[1]]) < 0)          # a close beyond the slow line
                    nx = np.r_[F.next_true(z), b["nb"]]
                    flip[s] = np.r_[b["end"], m.n - 1][nx[np.minimum(n + 1, b["nb"])]]
                pool = {}
                for t in TR:
                    for p in range(3):
                        i = np.flatnonzero(on[t] & (per == p) & (n < b["nb"] - 1))
                        pool[t, p] = np.sort(rng.choice(i, min(X.NP, len(i)), replace=False)) if len(i) else i
                el = np.unique(np.concatenate(list(sig.values()) + list(pool.values()))).astype(int)
                pos = np.full(b["nb"], -1)
                pos[el] = np.arange(len(el))
                j, a = b["end"][el], b["atr"][el]
                cap = np.minimum(np.searchsorted(m.t, m.t[j] + U.CAP), m.n - 1)
                lim = {"NONE": cap}
                for t, v in bad.items():
                    nx = np.r_[F.next_true(v), B["nb"]]
                    lim[t] = np.minimum(cap, np.r_[B["end"], m.n - 1][nx[np.minimum(k4[el] + 1, B["nb"])]])
                self.tf[tf, d] = dict(b=b, O=O, sig=sig, flip=flip, pool=pool, on=on, el=el, pos=pos, j=j, per=per[el], lim=lim, **self.fill(b, d, el, j, a, lim))


X.SETS, X.CD, X.DIM, X.EX, X.NEAR, X.OUT, X.Mkt = SETS, CD, DIM, EX, NEAR, OUT, Mkt     # round 122's task / trades / name run on this grid


def neighbours(c):
    i = [int(v) for v in np.unravel_index(c, DIM)]
    out = [i[:ax] + [v] + i[ax + 1:] for ax in (3, 4) for v in range(DIM[ax]) if v != i[ax]]
    out += [i[:1] + [v] + i[2:] for v, q in enumerate(CDS) if sum(a != b for a, b in zip(q, CDS[i[1]])) == 1]
    out += [i[:2] + [v] + i[3:] for v in (i[2] - 1, i[2] + 1) if 0 <= v < len(TFS)]
    out += [i[:5] + [v] for v in (i[5] - 1, i[5] + 1) if 0 <= v < 6]
    out += [[SETS.index(s)] + i[1:] for s in NEAR[SETS[i[0]]]]
    return [int(np.ravel_multi_index(z, DIM)) for z in out]


def check(sym):
    M = Mkt(sym)
    m, rng, B = M.m, np.random.default_rng(6), M.W.B4
    bad = tot = sb = sn = 0
    for (tf, d), Y in M.tf.items():
        b, O = Y["b"], Y["O"]
        C, H, Lo, a = b["C"], b["H"], b["L"], b["atr"]
        for _ in range(60):                                                # trades, each exit, from real signals
            s, ci = SETS[rng.integers(len(SETS))], rng.integers(len(CD))
            q, si, xi = rng.integers(3), rng.integers(2), rng.integers(6)
            y = Y["sig"][s, CD[ci]]
            y = y[Y["on"][TR[q]][y]]
            if not len(y):
                continue
            y = int(rng.choice(y))
            i, j = Y["pos"][y], int(b["end"][y])
            end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1)
            if q:
                for k in range(int(b["k4"][y]) + 1, B["nb"]):
                    if B["end"][k] >= end:
                        break
                    if (B["C"][k] - B["E"][200][k]) * d <= 0 or (q == 2 and (B["E"][20][k] - B["E"][50][k]) * d <= 0):
                        end = int(B["end"][k])
                        break
            if xi == 5:
                for z in range(y + 1, b["nb"]):
                    if b["end"][z] >= end:
                        break
                    if d * (C[z] - b["E"][s[1]][z]) < 0:
                        end = int(b["end"][z])
                        break
            for mult in (1.0, 1.5):
                px = m.o[j] + (m.sp[j] * mult if d > 0 else 0.0)
                dist = 2 * a[y] if si == 0 else max(px - (Lo[y] - a[y]) if d > 0 else H[y] + a[y] - px, 0.5 * a[y])
                r, x = F.sim(m, j, px, d, px - d * dist, end, T.TG[xi] if xi < 4 else None, mult, False)
                got = M.flipped(tf, d, s, np.array([i]), q, si, mult) if xi == 5 else (Y["res"][mult][0][i:i + 1, si, q, xi], Y["res"][mult][1][i:i + 1, si, q, xi])
                tot += 1
                bad += abs(got[0][0] - r) > 1e-3 * max(1, abs(r)) or got[1][0] != x
        for s in SETS:                                                     # signals, a plain walk through the bars
            fa, sl = b["E"][s[0]], b["E"][s[1]]
            z0 = int(rng.integers(500, max(b["nb"] - 5000, 501)))
            z1 = min(z0 + 4500, b["nb"] - 1)
            ref, live, clear, clear_before, seen = {c: set() for c in CD}, None, False, False, set()
            for i in range(z0, z1):
                up, was = d * (fa[i] - sl[i]) > 0, d * (fa[i - 1] - sl[i - 1]) > 0
                body = min(d * O[i], d * C[i])
                if up and not was and b["ok"][i]:
                    live, clear, clear_before, seen = i, body > d * fa[i], False, set()
                    continue
                if live is None:
                    continue
                if not up or body < d * sl[i]:
                    live = None
                    continue
                k = i - 1
                if k > live and clear_before and d * (C[k] - O[k]) < 0 and d * (C[i] - O[i]) > 0 and b["ok"][i]:
                    hi_k, lo_k = (H[k], Lo[k]) if d > 0 else (-Lo[k], -H[k])
                    e = d * C[i] >= d * O[k] and d * O[i] <= d * C[k] + GAP * a[i]
                    cl = d * C[i] > hi_k
                    for touch, kind, which in CDS:
                        if (min(d * O[k], d * C[k]) if touch == "BODY" else lo_k) <= d * fa[k] and {"ENG+CL": e and cl, "ENG": e, "CL": cl}[kind]:
                            nm = f"{touch} {kind} {which}"
                            if which == "ALL" or nm not in seen:
                                ref[nm].add((live, i))
                            seen.add(nm)
                clear_before = clear
                clear = clear or body > d * fa[i]
            for c in CD:
                got = {int(v) for v in Y["sig"][s, c]}
                r = {i for x, i in ref[c]}
                lo_ = min([x for x, _ in ref[c]], default=z1)
                sn += len(r)
                sb += len({v for v in got if lo_ <= v < z1} ^ r)
    out = f"{sym}: trades vs the plain engine {tot}, different {bad} | signals vs a plain walk {sn}, different {sb}"
    if sym == "GOLD":
        Y = M.tf["1h", 1]
        t = set(m.t[Y["b"]["end"][Y["sig"][(20, 50), "BODY ENG+CL ALL"]]].astype("datetime64[m]").astype(str))
        out += f" | agreed trade 2026-02-20 00:00 in the list: {'2026-02-20T00:00' in t} | wrong trade 2026-02-18 23:00 in the list: {'2026-02-18T23:00' in t}"
    return out


def main():
    t0 = time.time()
    if "resume" not in sys.argv:
        with Pool(4) as p:
            p.map(X.task, [(s, None) for s in R.MARKETS], chunksize=1)
    say("Round 123: EMA zone as support - red body in the zone, engulfing candle, 4h 200 EMA trend. $ = R x $33 a trade, today's XM costs. 2017-22 / 2023-24 / 2025-26")
    say(f"Setting = chart, 4h trend, lines, touch + candle + which pullback, stop, exit. {np.prod(DIM):,} per group. HOLD = until a 4h close on the other side of the 200, BREAK = until a candle closes beyond the slow line")
    rng, finals, users = np.random.default_rng(123), {}, {}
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
        for ax, nm_, names in ((3, "4h trend", TR), (2, "chart", TFS), (1, "candle", CD), (0, "lines", ["/".join(map(str, s)) for s in SETS]), (4, "stop", ST), (5, "exit", EX)):
            say(f"  {nm_:8}: " + " | ".join(f"{v} {A(ii[ax] == k)}" for k, v in enumerate(names)))
        u = (ii[0] == 0) & (ii[1] == 0) & (ii[4] == 1)
        say("  THE USER'S RULE, 20/50 zone, red body in it, engulfing + close above, stop candle low - 1 ATR, average of all exits:")
        for ri, tr in enumerate(TR):
            say(f"    {tr:5}: " + " | ".join(f"{tf} {A(u & (ii[3] == ri) & (ii[2] == k))}" for k, tf in enumerate(TFS)))
        for k, tf in enumerate(TFS):
            say(f"    P200 {tf:3}: " + " | ".join(f"{x} {A(u & (ii[3] == 1) & (ii[2] == k) & (ii[5] == q))}" for q, x in enumerate(EX)))
        for k, tf in enumerate(TFS):
            for q, x in enumerate(EX):
                c = int(np.ravel_multi_index((0, 0, k, 1, 1, q), DIM))
                if n[c].min():
                    say(f"      {tf:3} {x:5} n {n[c, 0]}/{n[c, 1]}/{n[c, 2]} $ {st(mu[c] * D)} t {t[c, 0]:.1f} win {100 * w[c].sum() / n[c].sum():.0f}% | random {st(rm[c] * D)}")
        for k, v in enumerate(CD):
            say(f"    20/50 P200 1h LOW1 {v:18}: {A((ii[0] == 0) & (ii[1] == k) & (ii[2] == 3) & (ii[3] == 1) & (ii[4] == 1))}")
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
            say(f"    {X.name(c)} | n {n[c, 0]}/{n[c, 1]}/{n[c, 2]} $ {st(mu[c] * D)} t {t[c, 0]:.1f} | 1.5x {st(mu15[c] * D)} | random {st(rm[c] * D)} beats {beat[0]:.0f}/{beat[1]:.0f}/{beat[2]:.0f}% | win {100 * w[c].sum() / n[c].sum():.0f}% | neighbours {100 * nb:.0f}%")
        finals[grp] = [x[0] for x in sorted(fin, key=lambda x: -t[x[0], 0])[:20]]
        k = np.flatnonzero((ii[0] == 0) & (ii[3] == 1) & (n[:, 0] >= 60) & (n.min(1) >= 15))
        users[grp] = k[np.argsort(-np.nan_to_num(np.min(mu[k], 1), nan=-9))[:3]].tolist()
        for c in users[grp]:
            say(f"    20/50 best (seen after): {X.name(c)} | t {t[c, 0]:.1f} | random {st(rm[c] * D)}")
        del Z
    say("=================== by hand, and against the bots we have")
    G = X.trades({g: finals[g] + users[g] for g in finals})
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
                ln = f"  {grp} {kind}: {X.name(c)} | $ a trade " + st([v[g.per == p].mean() for p in range(3)]) + f" | total ${v.sum():,.0f}, without best 5 ${v.sum() - v.nlargest(5).sum():,.0f} | " + Q.hand(g)[1]
                if kind == "survivor":
                    kw, res, ok = Q5.adds_money(base[grp], [(q.sym, q.tin, q.d, q.R, q.tin, q.tout) for q in g.sort_values("tin").itertuples()])
                    ln += " | bots $ a week " + st([kw[p][0] for p in R.PER]) + " -> together " + st(res) + f" | adds money {ok}"
                say(ln)
    say(f"({time.time() - t0:.0f}s)")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")

if __name__ == "__main__" and "check" not in sys.argv:
    main()
elif __name__ == "__main__":
    with Pool(3) as p:
        q = p.map(check, ["GOLD", "EURUSD", "BTCUSD"], chunksize=1)
    print("\n".join(q))
    (OUT / "check.txt").write_text("\n".join(q), encoding="utf-8")
