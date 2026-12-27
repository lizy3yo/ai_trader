"""Round 124: the three by-hand setups with tighter stops (2 ATR, lowest wick / body), fixed targets and 5m / 15m / 1h charts. Plan: results/ROUND124_PLAN.md
    python tools/round124.py        -> checks, then results/round124/results.txt (+ trades.pkl, not for git)
    python tools/round124.py entry  -> part 2, stops under the entry candle itself -> results_entry.txt
"""
from __future__ import annotations

import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "results/round120")]
import human as Hm  # noqa: E402
import round115 as F  # noqa: E402
import round120 as Q  # noqa: E402
R = Hm.R

OUT, D = ROOT / "results/round124", R.DOL
MK = ("GOLD", "BTCUSD", "ETHUSD")
TFS = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}
SETUPS = [("BREAK", "SAME", t) for t in TFS] + [("BREAK", "BIG", t) for t in ("5m", "15m")] + [("KELT", "SAME", t) for t in TFS] + [("KELT", "BIG", t) for t in ("5m", "15m", "1h")]
FL = ("NONE", "P200")
ENTRY = "entry" in sys.argv
ST = ("ATR3", "ATR2", "WICK1", "WICK1-0.5", "WICK1-1", "BODY1", "BODY1-0.5", "BODY1-1") if ENTRY else ("ATR3", "ATR2", "WICK3", "WICK10", "WICK20", "BODY3", "BODY10", "BODY20")
EX, TG = ("1:1", "1:1.5", "1:2", "1:3", "1:5", "ORIG"), (1, 1.5, 2, 3, 5)
NR, L = 800, []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def st(v):
    return " / ".join(f"{x:+.0f}" for x in v)


def bars(m, mins):
    s = pd.DatetimeIndex(m.t) + pd.Timedelta(hours=7)
    b = s.floor(f"{mins}min")
    cut = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    end = np.r_[cut[1:], m.n]
    H, Lo, C = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[end - 1]
    pc = np.r_[C[0], C[:-1]]
    B = dict(cut=cut, end=end, O=m.o[cut], H=H, L=Lo, C=C, tr=np.maximum(H - Lo, np.maximum(abs(H - pc), abs(Lo - pc))), n=len(cut))
    te = np.minimum(end, m.n - 1)
    B["act"] = Hm.manila(m.t[te]) >= 6
    B["hr"] = (pd.DatetimeIndex(m.t[te]) + pd.Timedelta(hours=7)).hour.to_numpy()
    B["A"] = {k: Hm.ew(B["tr"], alpha=1 / k) for k in (14, 24)}
    return B


def scan(m, j, px, stop, tps, end, mult):
    """One look through the minutes for a buy: every target and the timed exit `end` (orig) at once -> [(R, exit minute)]. tps[-1] is None when the original exit is `end`."""
    n = m.n - 1
    dist, tp = px - stop, [np.inf if v is None else v for v in tps]
    hit, a, w, s = [None] * len(tp), j, 1440, None
    lim = [n] * (len(tp) - 1) + [max(end, j + 1)]
    while a < n:
        b = min(n, a + w)
        lo, hi = m.l[a:b] <= stop, m.h[a:b]
        s = a + int(lo.argmax()) if lo.any() else None
        top = np.maximum.accumulate(np.r_[-np.inf, hi[1:]] if a == j else hi)
        for g, v in enumerate(tp):
            if hit[g] is None and top[-1] >= v:
                hit[g] = a + int(np.searchsorted(top, v))
        if s is not None or all(h is not None or b >= q for h, q in zip(hit, lim)):
            break
        a, w = b, w * 2
    out = []
    for v, h, q in zip(tp, hit, lim):
        if h is not None and h < q and (s is None or h < s):
            x, f = h, max(v, m.o[h])
        elif s is not None and s < q:
            x, f = s, stop if s == j else min(stop, m.o[s])
        else:
            x = min(q, n)
            f = m.o[x]
        out.append(((f - px + m.swap(j, x, 1, px)) / dist, x))
    return out


def task(sym):
    t0 = time.time()
    m = R.R28.Mkt(sym)
    BB = {t: bars(m, v) for t, v in TFS.items()}
    gold, B4 = sym == "GOLD", BB["4h"]
    up4 = B4["C"] > Hm.ew(B4["C"], span=200)
    tstart = np.array([np.datetime64(a) for a, _ in R.PER.values()])
    rng, rows, rand, bad, tot = np.random.default_rng(124), [], {}, 0, 0
    for si, (kind, mode, tf) in enumerate(SETUPS):
        B = BB[tf]
        G = B if mode == "SAME" else BB["1h" if kind == "BREAK" else "4h"]           # chart of the level
        C, nb, end = B["C"], B["n"], B["end"]
        if kind == "BREAK":
            lv, em, ka = pd.Series(G["H"]).rolling(360).max().to_numpy(), Hm.ew(G["C"], span=400), 14
        else:
            em, ka = Hm.ew(G["C"], span=24), 24
            lv = em + 2 * G["A"][24]
        if mode == "SAME":
            if kind == "BREAK":
                lv = np.r_[np.nan, lv[:-1]]
            k = np.arange(nb)
        else:
            k = np.searchsorted(G["end"], end, "right") - 1                          # last closed candle of the big chart
        lv, eb, ok = np.where(k >= 0, lv[k], np.nan), np.where(k >= 0, em[k], np.nan), k >= (2000 if kind == "BREAK" and G is BB["1h"] else 400 if kind == "BREAK" else 300)
        if mode == "SAME" and tf in ("5m", "15m"):
            ok &= np.arange(nb) >= 2000
        above = C > lv
        sig = ok & above & (C > eb) if kind == "BREAK" and mode == "SAME" else ok & above & (C > eb) & ~np.r_[True, above[:-1]]
        good = B["act"].copy()
        if gold:
            good &= (B["hr"] >= 9) & (B["hr"] < 23)
        good &= np.arange(nb) < nb - 2
        A = B["A"][ka]
        lows = {f"WICK{q}": pd.Series(B["L"]).rolling(q).min().to_numpy() for q in (1, 3, 10, 20)} | {f"BODY{q}": pd.Series(np.minimum(B["O"], C)).rolling(q).min().to_numpy() for q in (1, 3, 10, 20)}
        k4 = np.searchsorted(B4["end"], end, "right") - 1
        trend = (k4 >= 200) & up4[np.maximum(k4, 0)]
        nxe = np.r_[G["end"], m.n - 1][np.minimum(np.r_[F.next_true((G["C"] < em) & G["act"]), G["n"]], G["n"])]   # end of the first awake big candle under its EMA
        i = np.flatnonzero(sig)
        e = i.copy()
        if tf == "4h" and not gold:                                                  # as in the by-hand set: act at the next awake close
            e = F.next_true(good)[i]
            keep = (e < nb) & (C[np.minimum(e, nb - 1)] >= eb[np.minimum(e, nb - 1)])
        else:
            keep = good[i]
        i, e = i[keep], e[keep]
        per = np.searchsorted(tstart, m.t[end[np.minimum(e, nb - 2)]], "right") - 1
        cand = [(0, a, b, p) for a, b, p in zip(i, e, per) if p >= 0]
        pool = np.flatnonzero(ok & good & (C > eb))
        pp = np.searchsorted(tstart, m.t[end[pool]], "right") - 1
        cand += [(1, a, a, p) for p in range(3) for a in np.sort(rng.choice(pool[pp == p], min(NR, int((pp == p).sum())), replace=False))]
        res = np.empty((len(cand), len(ST), len(EX), 3))                             # R, exit minute, R at 1.5x spread
        for q, (rnd, a, b, _) in enumerate(cand):
            j = int(end[b])
            oe = int(nxe[k[b] + 1]) if kind == "KELT" else m.n - 1
            for u, sn in enumerate(ST):
                for mi, mult in enumerate((1.0,) if rnd else (1.0, 1.5)):
                    px = m.o[j] + m.sp[j] * mult
                    dist = int(sn[3]) * A[a] if sn[:3] == "ATR" else max(px - lows[sn.split('-')[0]][b] + float((sn + '-0').split('-')[1]) * A[a], (0.1 if ENTRY else 0.5) * A[a])
                    tps = [px + g * dist for g in TG] + [px + 5 * (A[a] if mode == "SAME" else G["A"][14][k[a]]) if kind == "BREAK" else None]
                    v = scan(m, j, px, px - dist, tps, oe, mult)
                    if mi == 0:
                        res[q, u, :, :2] = v
                    else:
                        res[q, u, :, 2] = [z[0] for z in v]
                    if rng.random() < 0.001:                                         # the plain engine on a random sample
                        g = int(rng.integers(6))
                        r, x = F.sim(m, j, px, 1, px - dist, oe if g == 5 else m.n - 1, (tps[g] - px) / dist if tps[g] else None, mult, False)
                        tot, bad = tot + 1, bad + (abs(r - v[g][0]) > 1e-6 * max(1, abs(r)) or x != v[g][1])
        cand = np.array(cand)
        real, T = np.flatnonzero(cand[:, 0] == 0), trend[cand[:, 2]]
        js, gap = end[cand[:, 2]], 180 if gold else 0
        for fi in range(2):
            q = real[T[real]] if fi else real
            for u in range(len(ST)):
                for x in range(len(EX)):
                    busy, tk = -1, []
                    for c in q:
                        if js[c] > busy:
                            tk.append(c)
                            busy = res[c, u, x, 1] + gap
                    if tk:
                        rows.append(pd.DataFrame(dict(sym=sym, s=si, f=fi, u=u, x=x, tin=m.t[js[tk]], tout=m.t[res[tk, u, x, 1].astype(int)], R=res[tk, u, x, 0], R15=res[tk, u, x, 2], per=cand[tk, 3])))
            for p in range(3):
                c = (cand[:, 0] == 1) & (cand[:, 3] == p) & (T if fi else True)
                rand[sym, si, fi, p] = res[c, :, :, 0].mean(0), res[c, :, :, 0].var(0), int(c.sum())
    print(f"  {sym} {time.time() - t0:.0f}s", flush=True)
    return pd.concat(rows, ignore_index=True), rand, f"{sym}: fast engine vs plain engine {tot} trades, different {bad}"


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(3) as p:
        old = p.map_async(Hm.job, [(s, 1, ()) for s in MK], chunksize=1)
        got = p.map(task, MK, chunksize=1)
        old = {a[0]: d for a, d in old.get()}
    T, RD = pd.concat([g[0] for g in got], ignore_index=True), {k: v for g in got for k, v in g[1].items()}
    T.to_pickle(OUT / "trades.pkl")
    say("Round 124: by-hand setups with tighter stops, fixed targets, faster charts. $33 a trade, buys only, awake hours, today's XM costs. 2017-22 / 2023-24 / 2025-26")
    base = {s: (SETUPS.index(("BREAK", "SAME", "1h") if s == "GOLD" else ("KELT", "SAME", "4h")), 0, 0, 5) for s in MK}
    K = {k: g for k, g in T.groupby(["sym", "s", "f", "u", "x"])}
    for s, g in zip(MK, got):
        a, b = K[(s, *base[s])], old[s]
        say(f"  check {g[2]} | original rule: {len(a)} trades here, {len(b)} in round 120, same entry and result {int((a.tin.isin(b.tin).to_numpy() & np.isin(a.R.round(4), b.R.round(4))).sum())}")
    MO = np.array([72, 24, 23])
    pm = lambda g: np.array([g.R[g.per == p].sum() * D / MO[p] for p in range(3)])  # noqa: E731
    dd = lambda g: -float((c := (g.sort_values("tout").R * D).cumsum().to_numpy()).__sub__(np.maximum.accumulate(np.r_[0, c])[1:]).min())  # noqa: E731
    run = lambda g: Q.hand(g)[1].split("%, ")[1].split(" losses")[0]  # noqa: E731
    wm = lambda g: float((g.R * D).groupby(pd.DatetimeIndex(g.tout).to_period("M")).sum().min())  # noqa: E731
    say("=================== 1. the original three setups with other stops and targets, $ a month (all three together)")
    say("  " + "stop".ljust(8) + " | ".join(e.center(38) for e in EX))
    for u, sn in enumerate(ST):
        c = []
        for x in range(6):
            g = pd.concat([K[(s, base[s][0], 0, u, x)] for s in MK])
            z = Q.hand(g)[1]
            c.append(f"{st(pm(g))} win {100 * (g.R > 0).mean():.0f}% drop {z.split('drop ')[1].split(', $ a')[0]}".ljust(38))
        say("  " + sn.ljust(8) + " | ".join(c))
    say("  original exits, per $100 of worst drop: " + " | ".join(f"{sn} ${100 * (pm(g) @ MO / 119) / dd(g):.1f}, {run(g)} losses in a row, worst month ${wm(g):,.0f}" for u, sn in enumerate(ST) for g in [pd.concat([K[(s, base[s][0], 0, u, 5)] for s in MK])]))
    for s in MK:
        say(f"  {s}: " + " | ".join(f"{sn} " + ", ".join(f"{EX[x]} {st(pm(K[(s, base[s][0], 0, u, x)]))}" for x in (0, 2, 3, 5)) for u, sn in enumerate(ST)))
    fin = []
    for grp, ss in (("GOLD", ("GOLD",)), ("CRYPTO", ("BTCUSD", "ETHUSD"))):
        S = {}
        for si in range(len(SETUPS)):
            for fi in range(2):
                rd = {(s, p): RD[s, si, fi, p] for s in ss for p in range(3)}
                for u in range(8):
                    for x in range(6):
                        gs = [K[k] for s in ss if (k := (s, si, fi, u, x)) in K]
                        if not gs:
                            continue
                        g = pd.concat(gs)
                        r, r15, pr = g.R.to_numpy(), g.R15.to_numpy(), g.per.to_numpy()
                        n = np.bincount(pr, minlength=3)
                        if n.min() < 5:
                            continue
                        cnt = {(s, p): int(((g.sym == s) & (g.per == p)).sum()) for s in ss for p in range(3)}
                        rm = np.array([sum(cnt[s, p] * rd[s, p][0][u, x] for s in ss) / n[p] for p in range(3)])
                        rs = np.array([np.sqrt(sum(cnt[s, p] * rd[s, p][1][u, x] + cnt[s, p] ** 2 * rd[s, p][1][u, x] / max(rd[s, p][2], 1) for s in ss)) / n[p] for p in range(3)])
                        mu, m15 = np.bincount(pr, r, 3) / n, np.bincount(pr, r15, 3) / n
                        b = r[pr == 0]
                        S[si, fi, u, x] = dict(n=n, mu=mu, m15=m15, t=b.mean() / b.std(ddof=1) * len(b) ** .5, z=(mu - rm) / rs, rm=rm, win=(r > 0).mean(), g=g)
        ok = {k: v["mu"].min() > 0 for k, v in S.items()}
        gate = [k for k, v in S.items() if ok[k] and v["n"][0] >= 60 and v["t"] >= 2 and v["m15"].min() > 0]
        say(f"=================== 2. {grp}: {len(S):,} settings, positive in all periods {sum(ok.values())}, gate {len(gate)}")
        avg = lambda f: st(sum(v["mu"] * v["n"] for k, v in S.items() if f(k)) / sum(v["n"] for k, v in S.items() if f(k)) * D * 10)  # noqa: E731
        say("  $ per 10 trades, average: chart " + " | ".join(f"{' '.join(q)} {avg(lambda k: k[0] == i)}" for i, q in enumerate(SETUPS)))
        say("  stop " + " | ".join(f"{q} {avg(lambda k: k[2] == i)}" for i, q in enumerate(ST)) + "  ||  exit " + " | ".join(f"{q} {avg(lambda k: k[3] == i)}" for i, q in enumerate(EX)) + "  ||  filter " + " | ".join(f"{q} {avg(lambda k: k[1] == i)}" for i, q in enumerate(FL)))
        ch = [SETUPS.index(q) for q in SETUPS]
        orig = pm(pd.concat([K[(s, *base[s])] for s in ss]))
        res = []
        for k in gate:
            v = S[k]
            nb = [(k[0], 1 - k[1], *k[2:])] + [(*k[:2], u, k[3]) for u in range(8) if u != k[2] and (ST[u][:3] == ST[k[2]][:3] or ST[u][4:] == ST[k[2]][4:] and k[2] > 1)] + [(*k[:3], x) for x in (k[3] - 1, k[3] + 1) if 0 <= x < 6]
            nb += [(i, *k[1:]) for i in ch if SETUPS[i][:2] == SETUPS[k[0]][:2] and abs(i - k[0]) == 1]
            nb = [ok[q] for q in nb if q in S]
            h = Q.hand(v["g"])
            res.append((k, v, np.mean(nb), h, v["z"].min() >= 1.2816))
        say(f"  gate {len(gate)} -> beats 90% of random {sum(q[4] for q in res)} -> good neighbours {sum(q[4] and q[2] >= .6 for q in res)} -> by hand {sum(q[4] and q[2] >= .6 and q[3][0] for q in res)} | original here $ a month {st(orig)}")
        for k, v, nb, h, b in sorted(res, key=lambda q: (not (q[4] and q[2] >= .6), not q[3][0], -q[1]["t"]))[:14]:
            say(f"    {'PASS' if b and nb >= .6 else 'no  '} {' '.join(SETUPS[k[0]])} {FL[k[1]]} stop {ST[k[2]]} exit {EX[k[3]]} | n {'/'.join(map(str, v['n']))} t {v['t']:.1f} | random z {' / '.join(f'{q:+.1f}' for q in v['z'])} | neighbours {100 * nb:.0f}% | {h[1]} | beats original in all periods {bool(np.all(pm(v['g']) > orig))}")
        for tf in ("5m", "15m", "1h"):                                                 # best on each fast chart, seen after
            c = [k for k, v in S.items() if SETUPS[k[0]][2] == tf and v["n"][0] >= 60]
            for k in sorted(c, key=lambda k: -S[k]["mu"].min())[:2]:
                say(f"    best {tf} (seen after): {' '.join(SETUPS[k[0]])} {FL[k[1]]} stop {ST[k[2]]} exit {EX[k[3]]} | t {S[k]['t']:.1f} | random z {' / '.join(f'{q:+.1f}' for q in S[k]['z'])} | {Q.hand(S[k]['g'])[1]}")
    say(f"({time.time() - t0:.0f}s)")
    (OUT / ("results_entry.txt" if ENTRY else "results.txt")).write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
