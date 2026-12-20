"""Round 93: AMD (accumulation, manipulation, distribution) / ICT Power of 3 (plan: results/ROUND93_PLAN.md)

    python tools/round93.py          -> results/round93/results.txt
    python tools/round93.py random   -> random-timing control for the gate survivors (appends to results.txt)
"""
from __future__ import annotations

import os
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round28 as R28  # noqa: E402  (XM minute data at today's spreads, New York clock, 17:00 trading days)

OUT = ROOT / "results/round93"
NS = 1_000_000_000
MIN = 60 * NS
MARKETS = R28.MARKETS
GROUPS = {"GOLD": ["GOLD"], "FX": list(R28.FX), "CRYPTO": ["BTCUSD", "ETHUSD"]}
MODES = {"today": 1.0, "x1.5": 1.5, "gross": 0.0}
ENTRIES = ("S1 Asian sweep", "S2 sweep, tight Asia", "S3 sweep, with trend",
           "P1 PO3 limit", "P2 PO3 reclaim", "P3 PO3 reclaim, no trend")
BASE = {"S1 Asian sweep": "S", "S2 sweep, tight Asia": "S", "S3 sweep, with trend": "S",
        "P1 PO3 limit": "P1", "P2 PO3 reclaim": "P3", "P3 PO3 reclaim, no trend": "P3"}
EXITS = ("X1 natural target", "X2 2R target", "X3 out 12:00", "X4 out 16:00")
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
USD = 33.0
# positions = minutes since 17:00 New York
ASIA = (120, 420)        # 19:00-23:59
LON = (480, 720)         # 01:00-04:59
MID = 420                # 00:00
PO3W = (420, 900)        # 00:00-07:59
NOON, CLOSE = 1140, 1380  # 12:00, 16:00
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------ signals, one pass over the trading days
def find_signals(m):
    tns = m.t.astype("int64")
    pos = (((tns // MIN) % 1440) - 1020) % 1440
    nD = len(m.cut)
    DC = m.c[m.ends - 1]
    sma = pd.Series(DC).rolling(20).mean().shift(1).to_numpy()
    prevC = np.r_[np.nan, DC[:-1]]
    up, dn = prevC > sma, prevC < sma
    prevH, prevL = np.r_[np.nan, m.DH[:-1]], np.r_[np.nan, m.DL[:-1]]
    asia_r = np.full(nD, np.nan)
    rows = {"S": [], "P1": [], "P3": []}
    rev = []

    def closes(w):                      # True where a 5-minute bar closes (last minute of its 5-minute bucket)
        b = pos[w] // 5
        return np.r_[b[1:] != b[:-1], True]

    def reclaim(w, lo_dip, lo_back, hi_dip, hi_back, want_l, want_s):
        rl, rh = np.minimum.accumulate(m.l[w]), np.maximum.accumulate(m.h[w])
        n_ = len(w)
        tl = int(np.argmax(rl < lo_dip)) if (rl < lo_dip).any() else n_
        th = int(np.argmax(rh > hi_dip)) if (rh > hi_dip).any() else n_
        cl, c, ix = closes(w), m.c[w], np.arange(n_)
        best = None
        if want_l and tl < n_:
            cand = np.flatnonzero(cl & (ix >= tl) & (ix < th) & (c > lo_back))
            if len(cand):
                best = (int(cand[0]), 1, rl[cand[0]])
        if want_s and th < n_:
            cand = np.flatnonzero(cl & (ix >= th) & (ix < tl) & (c < hi_back))
            if len(cand) and (best is None or cand[0] < best[0]):
                best = (int(cand[0]), -1, rh[cand[0]])
        return best, tl, th

    def entry_ok(i, e):
        j = i + 1
        return j if (j < e and tns[j] - tns[i] <= 5 * MIN and pos[j] < CLOSE) else None

    for k in range(nD):
        a, e = m.cut[k], m.ends[k]
        A = m.atr[k]
        if not (np.isfinite(A) and A > 0):
            continue
        p = pos[a:e]
        before16 = np.flatnonzero(p < CLOSE)
        before12 = np.flatnonzero(p < NOON)
        if len(before16) == 0:
            continue
        j16, j12 = a + before16[-1], a + (before12[-1] if len(before12) else before16[-1])
        # ---- session AMD: Asian range, London sweep and close back inside
        ia = np.flatnonzero((p >= ASIA[0]) & (p < ASIA[1]))
        w = a + np.flatnonzero((p >= LON[0]) & (p < LON[1]))
        if len(ia) >= 150 and len(w) >= 60:
            ahi, alo = m.h[a + ia].max(), m.l[a + ia].min()
            R = ahi - alo
            if R > 0:
                asia_r[k] = R / A
                best, tl, th = reclaim(w, alo, alo, ahi, ahi, True, True)
                if best is not None:
                    kk, d, ext = best
                    j = entry_ok(w[kk], e)
                    if j is not None:
                        pxb = m.o[j]
                        px = pxb + (m.sp[j] if d > 0 else 0.0)
                        stop = ext - d * 0.05 * A
                        dist = max(d * (px - stop), 0.1 * A)
                        rows["S"].append((k, j, d, pxb, dist, ahi if d > 0 else alo, j12, j16,
                                          up[k] if d > 0 else dn[k]))
                # section C: after the first sweep, other side first or a 1-range extension first (before 16:00)?
                if min(tl, th) < len(w):
                    lowfirst = tl < th
                    s0 = w[min(tl, th)]
                    if s0 < j16:
                        hh, ll = m.h[s0:j16 + 1], m.l[s0:j16 + 1]
                        if lowfirst:
                            r1, x1 = hh >= ahi, ll <= alo - R
                        else:
                            r1, x1 = ll <= alo, hh >= ahi + R
                        fr = int(np.argmax(r1)) if r1.any() else 10 ** 9
                        fx = int(np.argmax(x1)) if x1.any() else 10 ** 9
                        rev.append((k, 0 if fr < fx else (1 if fx < fr else 2)))
        # ---- Power of 3 around the midnight open
        im = np.flatnonzero(p >= MID)
        if len(im) == 0 or p[im[0]] > MID + 5:
            continue
        mo = m.o[a + im[0]]
        w = a + np.flatnonzero((p >= PO3W[0]) & (p < PO3W[1]))
        if len(w) < 60:
            continue
        # P1: limit order 0.2 ATR beyond the open, in the trend's direction, stop 0.5 ATR
        if up[k] or dn[k]:
            d = 1 if up[k] else -1
            lv = mo - d * 0.2 * A
            hit = (m.l[w] + m.sp[w] <= lv) if d > 0 else (m.h[w] >= lv)
            if hit.any():
                i = w[int(np.argmax(hit))]
                if pos[i] < CLOSE:
                    px = min(lv, m.o[i] + m.sp[i]) if d > 0 else max(lv, m.o[i])
                    pxb = px - (m.sp[i] if d > 0 else 0.0)
                    rows["P1"].append((k, i, d, pxb, 0.5 * A, prevH[k] if d > 0 else prevL[k], j12, j16, True))
        # P3 (P2 = trend side only): 0.2 ATR fake beyond the open, then a 5-minute close back across it
        best, _, _ = reclaim(w, mo - 0.2 * A, mo, mo + 0.2 * A, mo, True, True)
        if best is not None:
            kk, d, ext = best
            j = entry_ok(w[kk], e)
            if j is not None:
                pxb = m.o[j]
                px = pxb + (m.sp[j] if d > 0 else 0.0)
                stop = ext - d * 0.05 * A
                dist = max(d * (px - stop), 0.1 * A)
                rows["P3"].append((k, j, d, pxb, dist, prevH[k] if d > 0 else prevL[k], j12, j16,
                                   up[k] if d > 0 else dn[k]))
    med = pd.Series(asia_r).rolling(60, min_periods=30).median().shift(1).to_numpy()
    T = {}
    for b, rr in rows.items():
        arr = np.array(rr, dtype=float) if rr else np.zeros((0, 9))
        T[b] = dict(k=arr[:, 0].astype(int), j=arr[:, 1].astype(np.int64), d=arr[:, 2].astype(int), pxb=arr[:, 3],
                    dist=arr[:, 4], tlev=arr[:, 5], j12=arr[:, 6].astype(np.int64), j16=arr[:, 7].astype(np.int64),
                    trend=arr[:, 8].astype(bool))
        kk = T[b]["k"]
        T[b]["tight"] = asia_r[kk] < med[kk] if b == "S" else np.zeros(len(kk), bool)
        T[b]["atr"] = m.atr[kk]
    return T, rev


# ------------------------------------------------------------------ exits (vectorised over trades)
def sim(m, j, d, pxb, dist, tlev, jend, mult):
    sp = m.sp * mult
    px = pxb + np.where(d > 0, sp[j], 0.0)
    has_t = np.isfinite(tlev) & (d * (tlev - px) > 0)
    tp = np.where(has_t, tlev, np.where(d > 0, np.inf, -np.inf))
    stop = px - d * dist
    hold = jend - j
    out = np.zeros(len(j))
    rows = np.arange(len(j))
    for ch in np.array_split(rows, max(1, len(j) // 800)):      # chunks keep memory small
        if len(ch) == 0:
            continue
        W = int(hold[ch].max()) + 1
        ar = np.arange(W)
        idx = np.minimum(j[ch][:, None] + ar, m.n - 1)
        live = ar[None, :] <= hold[ch][:, None]
        h, lo, o, s = m.h[idx], m.l[idx], m.o[idx], sp[idx]
        lng = (d[ch] > 0)[:, None]
        adv = np.where(lng, lo <= stop[ch][:, None], h + s >= stop[ch][:, None]) & live
        fav = np.where(lng, h >= tp[ch][:, None], lo + s <= tp[ch][:, None]) & live
        fav[:, 0] = False                                           # targets from the minute after entry
        fa = np.where(adv.any(1), adv.argmax(1), W)
        ff = np.where(fav.any(1), fav.argmax(1), W)
        win = ff < fa
        loss = (fa <= ff) & (fa < W)
        kx = np.where(win, ff, np.where(loss, fa, hold[ch]))
        r = np.arange(len(ch))
        oo, ss = o[r, kx], s[r, kx]
        dd = d[ch]
        xe = jend[ch]
        tfill = m.c[xe] + np.where(dd > 0, 0.0, sp[xe])
        fill = np.where(win, np.where(dd > 0, np.maximum(tp[ch], oo), np.minimum(tp[ch], oo + ss)),
                        np.where(loss, np.where(dd > 0, np.minimum(stop[ch], oo), np.maximum(stop[ch], oo + ss)), tfill))
        x = j[ch] + kx
        nights = m.cum[m.rk[x]] - m.cum[m.rk[j[ch]]]
        sw = nights * np.where(dd > 0, m.lng, m.sht) * px[ch] / m.ref
        out[ch] = ((fill - px[ch]) * dd + sw) / dist[ch]
    return out


def run_exits(m, S, mult):
    res = {}
    for xe in EXITS:
        if xe == "X1 natural target":
            tl = S["tlev"]
        elif xe == "X2 2R target":
            px = S["pxb"] + np.where(S["d"] > 0, m.sp[S["j"]] * mult, 0.0)
            tl = px + S["d"] * 2 * S["dist"]
        else:
            tl = np.full(len(S["j"]), np.nan)
        jend = S["j12"] if xe == "X3 out 12:00" else S["j16"]
        res[xe] = sim(m, S["j"], S["d"], S["pxb"], S["dist"], tl, jend, mult)
    return res


def period_key(t):
    pk = np.select([t < np.datetime64(PER["BUILD"][1]), t < np.datetime64(PER["CHECK"][1])], [0, 1], 2)
    return np.where(t < np.datetime64(PER["BUILD"][0]), -1, pk)


def task(sym):
    m = R28.Mkt(sym)
    T, rev = find_signals(m)
    for b, S in T.items():
        S["pk"] = period_key(m.t[S["j"]]) if len(S["j"]) else np.zeros(0, int)
        S["R"] = {md: run_exits(m, S, mu) for md, mu in MODES.items()} if len(S["j"]) else \
            {md: {xe: np.zeros(0) for xe in EXITS} for md in MODES}
    revk = np.array(rev, dtype=int).reshape(-1, 2)
    rev_pk = period_key(m.D[revk[:, 0]].astype("datetime64[ns]")) if len(revk) else np.zeros(0, int)
    return sym, T, (rev_pk, revk[:, 1])


# ------------------------------------------------------------------ helpers for the report
def select(T, en):
    S = T[BASE[en]]
    if en == "S2 sweep, tight Asia":
        return S["tight"]
    if en in ("S3 sweep, with trend", "P2 PO3 reclaim"):
        return S["trend"]
    return np.ones(len(S["j"]), bool)


def pooled(ALL, syms, en, xe, md, ps):
    out = []
    for s in syms:
        S = ALL[s][BASE[en]]
        sel = select(ALL[s], en) & np.isin(S["pk"], ps)
        out.append(S["R"][md][xe][sel])
    return np.concatenate(out) if out else np.zeros(0)


def stat(R):
    n = len(R)
    if n < 2:
        return dict(n=n, mean=np.nan, t=np.nan, win=np.nan)
    mu = R.mean()
    return dict(n=n, mean=mu, t=mu / (R.std(ddof=1) / np.sqrt(n)), win=(R > 0).mean())


def busdays(ps):
    return sum(np.busday_count(PER[P][0], min(PER[P][1], "2026-11-26")) for P in np.array(list(PER))[list(ps)])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(5) as pool:
        parts = pool.map(task, MARKETS)
    ALL = {s: T for s, T, _ in parts}
    REV = {s: r for s, _, r in parts}
    pickle.dump(ALL, open(OUT / "trades.pkl", "wb"))
    pickle.dump(REV, open(OUT / "rev.pkl", "wb"))
    report(ALL, REV)


def report(ALL, REV):
    units = {"ALL 10": list(MARKETS), **GROUPS}
    say("Round 93 - AMD (accumulation, manipulation, distribution) / Power of 3 (plan: results/ROUND93_PLAN.md)")
    say("Gold, 7 FX majors, BTC, ETH, 2017-2026, today's XM costs. $ at $33 a trade ($1,650 at 2%).")
    say("")
    say("A. Each entry x exit, 2017-26: trades a year (all markets in the unit) | win% | avg R with costs | no costs |")
    say("   $ a trade | $ a weekday for the whole unit")
    nd = busdays((0, 1, 2))
    for un, syms in units.items():
        say(f"  {un}:")
        for en in ENTRIES:
            for xe in EXITS:
                R = pooled(ALL, syms, en, xe, "today", (0, 1, 2))
                G = pooled(ALL, syms, en, xe, "gross", (0, 1, 2))
                a, g = stat(R), stat(G)
                per_day = a["n"] / nd
                say(f"    {en:24s} {xe:18s} {a['n'] / (nd / 261):6.0f}/yr win {100 * a['win']:4.1f}% "
                    f"{a['mean']:+.3f}R (no costs {g['mean']:+.3f}R) ${a['mean'] * USD:+6.2f} a trade, "
                    f"${a['mean'] * USD * per_day:+7.2f} a day")
    say("")
    say("B. Per group, avg R BUILD / CHECK / EXAM with costs | no-cost BUILD | 1.5x spread BUILD")
    for un, syms in units.items():
        say(f"  {un}:")
        for en in ENTRIES:
            parts = []
            for xe in EXITS:
                r = [stat(pooled(ALL, syms, en, xe, "today", (k,)))["mean"] for k in range(3)]
                g = stat(pooled(ALL, syms, en, xe, "gross", (0,)))["mean"]
                x = stat(pooled(ALL, syms, en, xe, "x1.5", (0,)))["mean"]
                parts.append(f"{xe[:2]} {r[0]:+.2f}/{r[1]:+.2f}/{r[2]:+.2f} g{g:+.2f} x{x:+.2f}")
            say(f"    {en:24s} " + " | ".join(parts))
    say("")
    say("C. Does the 'manipulation' reverse? After the first sweep of the Asian range in London: other side reached first /")
    say("   1 Asian range further the sweep's way first / neither by 16:00 (a random walk gives about 50 / 50)")
    for un, syms in {**{s: [s] for s in MARKETS}, **units}.items():
        o = np.concatenate([REV[s][1] for s in syms])
        pk = np.concatenate([REV[s][0] for s in syms])
        txt = []
        for lab, ps in (("BUILD", (0,)), ("CHECK+EXAM", (1, 2))):
            sel = np.isin(pk, ps)
            oo = o[sel]
            n = len(oo)
            txt.append(f"{lab} {n:5d} days: reverse {100 * (oo == 0).mean():4.1f}% extend {100 * (oo == 1).mean():4.1f}% "
                       f"neither {100 * (oo == 2).mean():4.1f}%" if n else f"{lab} none")
        say(f"  {un:8s} " + " | ".join(txt))
    say("")
    say("D. Gate (per market and per group): BUILD t>=2 & n>=300 & >0 -> CHECK >0 -> EXAM >0 -> 1.5x spread >0 in all three")
    gu = {**{s: [s] for s in MARKETS}, **GROUPS}
    stage = [0] * 5
    surv = []
    best = []
    for un, syms in gu.items():
        for en in ENTRIES:
            for xe in EXITS:
                stage[0] += 1
                b = stat(pooled(ALL, syms, en, xe, "today", (0,)))
                best.append((b["mean"], un, en, xe, b["n"], b["t"]))
                if not (b["n"] >= 300 and b["mean"] > 0 and b["t"] >= 2):
                    continue
                stage[1] += 1
                c = stat(pooled(ALL, syms, en, xe, "today", (1,)))
                if not c["mean"] > 0:
                    say(f"  build pass, check fail: {un} {en} {xe} build {b['mean']:+.3f}R t{b['t']:.1f} n{b['n']} | check {c['mean']:+.3f}R")
                    continue
                stage[2] += 1
                e = stat(pooled(ALL, syms, en, xe, "today", (2,)))
                if not e["mean"] > 0:
                    say(f"  check pass, exam fail: {un} {en} {xe} {b['mean']:+.3f} / {c['mean']:+.3f} / {e['mean']:+.3f}R")
                    continue
                stage[3] += 1
                xs = [stat(pooled(ALL, syms, en, xe, "x1.5", (k,)))["mean"] for k in range(3)]
                if min(xs) <= 0:
                    say(f"  exam pass, 1.5x fail: {un} {en} {xe} {b['mean']:+.3f} / {c['mean']:+.3f} / {e['mean']:+.3f}R; 1.5x "
                        + " / ".join(f"{v:+.3f}" for v in xs))
                    continue
                stage[4] += 1
                surv.append((un, syms, en, xe))
                say(f"  ALL COST GATES PASS: {un} {en} {xe} {b['mean']:+.3f} / {c['mean']:+.3f} / {e['mean']:+.3f}R "
                    f"(n {b['n']} BUILD, t {b['t']:.1f})")
    say(f"  tried {stage[0]}, BUILD {stage[1]}, CHECK {stage[2]}, EXAM {stage[3]}, 1.5x spread {stage[4]}")
    best.sort(key=lambda z: -np.nan_to_num(z[0], nan=-9))
    say("  best 8 by BUILD avg R (any n): " + "; ".join(f"{u} {en} {xe} {mu:+.3f}R n{n} t{t:.1f}"
                                                         for mu, u, en, xe, n, t in best[:8]))
    pickle.dump(surv, open(OUT / "survivors.pkl", "wb"))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


# ------------------------------------------------------------------ random timing control (survivors only)
def rand_task(args):
    sym, en, xe = args
    m = R28.Mkt(sym)
    ALL = pickle.load(open(OUT / "trades.pkl", "rb"))
    S = ALL[sym][BASE[en]]
    sel = select(ALL[sym], en)
    rng = np.random.default_rng(93)
    res = {}
    for era, ps in (("BUILD", (0,)), ("CHECK+EXAM", (1, 2))):
        ii = np.flatnonzero(sel & np.isin(S["pk"], ps))
        j, d = S["j"][ii], S["d"][ii]
        jend = (S["j12"] if xe == "X3 out 12:00" else S["j16"])[ii]
        hold = jend - j
        da = S["dist"][ii] / S["atr"][ii]
        px0 = S["pxb"][ii] + np.where(d > 0, m.sp[j], 0.0)
        ta = d * (S["tlev"][ii] - px0) / S["atr"][ii]
        real = S["R"]["today"][xe][ii]
        draws = []
        for _ in range(200):
            off = rng.integers(1, 61, size=len(j)) * np.where(rng.random(len(j)) < 0.5, 1, -1)
            tt = m.t[j] + off.astype("timedelta64[D]")
            j2 = np.clip(np.searchsorted(m.t, tt), 1, m.n - 1)
            je = j2 + hold
            good = (je < m.n) & (np.abs(m.t[j2] - tt) <= np.timedelta64(2, "m"))
            je = np.minimum(je, m.n - 1)
            good &= (m.t[je] - m.t[j2]) <= (hold + 120).astype("timedelta64[m]")
            a2 = m.atr[m.di[j2]]
            good &= np.isfinite(a2) & (a2 > 0)
            if good.sum() < 10:
                continue
            g = np.flatnonzero(good)
            pxb = m.o[j2[g]]
            px = pxb + np.where(d[g] > 0, m.sp[j2[g]], 0.0)
            dist = da[g] * a2[g]
            if xe == "X1 natural target":
                tl = np.where(np.isfinite(ta[g]) & (ta[g] > 0), px + d[g] * ta[g] * a2[g], np.nan)
            elif xe == "X2 2R target":
                tl = px + d[g] * 2 * dist
            else:
                tl = np.full(len(g), np.nan)
            draws.append(sim(m, j2[g], d[g], pxb, dist, tl, je[g], 1.0).mean())
        res[era] = (real.sum(), len(real), np.array(draws))
    return sym, res


def random_check():
    surv = pickle.load(open(OUT / "survivors.pkl", "rb"))
    say("")
    say("E. Random timing control for the section-D survivors (200 draws; same side, stop / target in daily ATR, clock time,")
    say("   holding time, day +-60)")
    if not surv:
        say("  no survivors - nothing to check")
    for un, syms, en, xe in surv:
        with Pool(5) as p:
            parts = p.map(rand_task, [(s, en, xe) for s in syms])
        txt = []
        for era in ("BUILD", "CHECK+EXAM"):
            rs = sum(r[era][0] for _, r in parts)
            rn = sum(r[era][1] for _, r in parts)
            k = min(len(r[era][2]) for _, r in parts)
            # pooled random mean per draw, weighted by each market's trade count
            dm = np.array([sum(r[era][2][i] * r[era][1] for _, r in parts) / rn for i in range(k)])
            txt.append(f"{era}: real {rs / rn:+.3f}R vs random {dm.mean():+.3f}R, beats {100 * np.mean(rs / rn > dm):.0f}%")
        say(f"  {un} {en} {xe} | " + " | ".join(txt))
    with open(OUT / "results.txt", "a", encoding="utf-8") as f:
        f.write(chr(10) + chr(10).join(L))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "random":
        random_check()
    else:
        main()
