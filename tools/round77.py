"""Round 77: MAX TEST on gold - buy the pullback to catch the big move (46,080 versions chosen on 2017-22, finalists tried once).

Plan (written before any result): results/ROUND77_PLAN.md
    python tools/round77.py check                 -> engine check against round 74 (gold 2h 3 ATR shallow R2 long)
    python tools/round77.py                       -> results/round77/results.txt (today's XM costs)
    R27_MODE=gross python tools/round77.py        -> results/round77/results_gross.txt (before costs, counts only)
"""
from __future__ import annotations

import copy
import itertools
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round74 as R74  # noqa: E402

R71, R47, R32, R31, R30, R29, R28 = R74.R71, R74.R47, R74.R32, R74.R31, R74.R30, R74.R29, R74.R28
MODE = os.environ["R27_MODE"]
OUT = ROOT / "results/round77"
PER = R28.PER
TFS = (1, 3, 5, 15, 30, 60, 120, 240)
IMPS = (2.0, 3.0, 4.0, 6.0)
ZONES = {"14-38": (0.146, 0.382), "24-50": (0.236, 0.5), "38-62": (0.382, 0.618), "50-79": (0.5, 0.786), "24-79": (0.236, 0.786)}
TURNS = (1, 2, 3, 5)
SIDES = (1, -1)
CTXS = ("NONE", "RIBBON", "HTF")
SESS = ("ALL", "ACTIVE")
EXITS = ("R2", "MM", "T8", "T21", "T55", "SWING")
MAXBARS = 240
NMO = 119                                   # 2017-01 .. 2026-11
MIN = np.timedelta64(1, "m")
DOLLARS = 33.0
PM = {"BUILD": (0, 72), "CHECK": (72, 96), "EXAM": (96, 119)}


# ------------------------------------------------------------------ detector and bars
def waves(hi, lo, cl, atr, ok, imp, rmin, rmax, nturn):
    """Round 74 wave / pullback / turn detector (long side on lists) with an NTURN-bar turn."""
    out = []
    L0, H1, state, PL, pli = lo[0], hi[0], 0, 0.0, 0
    for i in range(1, len(cl)):
        h, l, c = hi[i], lo[i], cl[i]
        if state == 0:
            if l < L0:
                L0, H1 = l, h
            elif h > H1:
                H1 = h
            a = atr[i]
            if a > 0 and H1 - L0 >= imp * a and H1 - l >= rmin * (H1 - L0):
                state, PL, pli = 1, l, i
            continue
        if h > H1:
            H1, state = h, 0
            continue
        if l < PL:
            PL, pli = l, i
        W = H1 - L0
        depth = (H1 - PL) / W
        if depth > rmax:
            L0, H1, state = PL, max(hi[pli:i + 1]), 0
            continue
        if depth >= rmin and i >= nturn and c > max(hi[i - nturn:i]) and c < H1 and ok[i]:
            out.append((i, PL, W))
            L0, H1, state = PL, h, 0
    return out


def contexts(m):
    last4, bh4, bl4, bc4, tc4 = R47.bars_min(m, 240)
    f8, f13, f21 = R71.ema(bc4, 8), R71.ema(bc4, 13), R71.ema(bc4, 21)
    return tc4, (f8 > f13) & (f13 > f21), (f8 < f13) & (f13 < f21)


def prep_tf(m, tf, C):
    last, bh, bl, bc, tc = R47.bars_min(m, tf)
    nb = len(bc)
    a = R32.atr_bars(bh, bl, bc, 14)
    hr = pd.DatetimeIndex(tc - MIN).hour.to_numpy()
    ok = ~((hr >= 16) & (hr <= 18))
    ok[:300] = False
    E = {n: R71.ema(bc, n) for n in (8, 13, 21, 34, 55)}
    up = (E[8] > E[13]) & (E[13] > E[21]) & (E[21] > E[34]) & (E[34] > E[55])
    dn = (E[8] < E[13]) & (E[13] < E[21]) & (E[21] < E[34]) & (E[34] < E[55])
    tc4, up4, dn4 = C
    k4 = np.searchsorted(tc4, tc, side="right") - 1
    k4c = np.maximum(k4, 0)
    return {"last": last, "tc": tc, "a": a, "nb": nb, "ok": ok, "bh": bh, "bl": bl, "bc": bc,
            "act": (hr >= 3) & (hr <= 11), "rib": {1: up, -1: dn},
            "htf": {1: (k4 >= 0) & up4[k4c], -1: (k4 >= 0) & dn4[k4c]},
            "brk": {(n, d): R71.next_true(((bc - E[n]) * d) < 0) for n in (8, 21, 55) for d in SIDES}}


def lists_for(P, d):
    if d > 0:
        return P["bh"].tolist(), P["bl"].tolist(), P["bc"].tolist(), P["a"].tolist(), P["ok"].tolist()
    return (-P["bl"]).tolist(), (-P["bh"]).tolist(), (-P["bc"]).tolist(), P["a"].tolist(), P["ok"].tolist()


def signals(LS, d, imp, zone, nturn):
    H, L, C, A, K = LS
    rmin, rmax = ZONES[zone]
    s = waves(H, L, C, A, K, imp, rmin, rmax, nturn)
    return s if d > 0 else [(k, -pl, w) for k, pl, w in s]


# ------------------------------------------------------------------ trades
def trail(m, j, d, stop, steps, end):
    a = j
    for mf, ns in steps:
        if mf >= end:
            break
        if mf > a:
            s = R30.first_stop(m, a, mf - 1, d, stop)
            if s is not None:
                return s, R30.stop_fill(m, s, d, stop)
            a = mf
        if (ns - stop) * d > 0:
            stop = ns
    s = R30.first_stop(m, a, end - 1, d, stop)
    if s is not None:
        return s, R30.stop_fill(m, s, d, stop)
    return end, m.o[end] + (m.sp[end] if d < 0 else 0.0)


def sim_set(m, P, sigs, d, exits=EXITS):
    """Every signal simulated for every exit, ignoring overlap (the one-position rule is applied per version later)."""
    last, a, nb = P["last"], P["a"], P["nb"]
    n = len(sigs)
    K = np.array([s[0] for s in sigs], dtype=np.int64)
    res = {ex: (np.full(n, -1, np.int64), np.full(n, -1, np.int64), np.full(n, np.nan), np.zeros(n)) for ex in exits}
    for i, (k, pl, w) in enumerate(sigs):
        j = last[k] + 1
        if j >= m.n - 2 or k + 1 >= nb:
            continue
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        stop = pl - d * 0.25 * a[k]
        if (px - stop) * d < 0.5 * a[k]:
            stop = px - d * 0.5 * a[k]
        risk = (px - stop) * d
        cap = min(k + MAXBARS, nb - 1)
        endc = min(last[cap] + 1, m.n - 1)
        for ex in exits:
            if ex in ("R2", "MM"):
                tgt = pl + d * w if ex == "MM" else px + d * 2 * risk
                if (tgt - px) * d <= 0 or endc <= j:
                    continue
                x, fill = R31.bracket2(m, j, d, px, stop, tgt, endc)
                tm = (tgt - px) * d / risk
            elif ex == "SWING":
                steps = []
                for i2 in range(i + 1, n):
                    k2 = sigs[i2][0]
                    if k2 > cap:
                        break
                    steps.append((last[k2] + 1, sigs[i2][1] - d * 0.25 * a[k2]))
                if endc <= j:
                    continue
                x, fill = trail(m, j, d, stop, steps, endc)
                tm = 0.0
            else:
                q = min(int(P["brk"][(int(ex[1:]), d)][k + 1]), cap)
                end = min(last[q] + 1, m.n - 1)
                if end <= j:
                    continue
                x, fill = R30.held(m, j, d, px, risk, end)
                tm = 0.0
            J, X, R, TM = res[ex]
            J[i], X[i], R[i], TM[i] = j, x, R30.rvalue(m, j, x, d, px, fill, risk), tm
    return K, res


def one_position(J, X, mask):
    idx = np.flatnonzero(mask & (J >= 0))
    keep, busy = [], -1
    for i, j, x in zip(idx.tolist(), J[idx].tolist(), X[idx].tolist()):
        if j <= busy:
            continue
        keep.append(i)
        busy = x
    return np.array(keep, dtype=np.int64)


def ctx_mask(P, K, d, ctx, ses):
    msk = np.ones(len(K), bool)
    if ctx == "RIBBON":
        msk &= P["rib"][d][K]
    elif ctx == "HTF":
        msk &= P["htf"][d][K]
    if ses == "ACTIVE":
        msk &= P["act"][K]
    return msk


def month_idx(T):
    return T.astype("datetime64[M]").astype(np.int64) - (2017 - 1970) * 12


# ------------------------------------------------------------------ big moves (hindsight zigzag)
def zigzag_legs(P, tf, rev=3.0, big=10.0):
    bh, bl, a, tc = P["bh"], P["bl"], P["a"], P["tc"]
    n = len(bh)
    i0 = int(np.argmax(np.isfinite(a) & (a > 0)))
    H, L, A = bh.tolist(), bl.tolist(), a.tolist()
    piv, d, ei, hi_i, lo_i = [], 0, i0, i0, i0
    for i in range(i0 + 1, n):
        if d == 0:
            if H[i] > H[hi_i]:
                hi_i = i
            if L[i] < L[lo_i]:
                lo_i = i
            if H[hi_i] - L[lo_i] >= rev * A[i]:
                if hi_i > lo_i:
                    d, ei = 1, hi_i
                    piv.append((lo_i, -1))
                else:
                    d, ei = -1, lo_i
                    piv.append((hi_i, 1))
            continue
        if d == 1:
            if H[i] >= H[ei]:
                ei = i
            elif H[ei] - L[i] >= rev * A[ei]:
                piv.append((ei, 1))
                d, ei = -1, i
        else:
            if L[i] <= L[ei]:
                ei = i
            elif H[i] - L[ei] >= rev * A[ei]:
                piv.append((ei, -1))
                d, ei = 1, i
    legs = {1: [], -1: []}
    for (p0, t0), (p1, t1) in zip(piv[:-1], piv[1:]):
        if t0 == -1:
            size, dd = H[p1] - L[p0], 1
        else:
            size, dd = H[p0] - L[p1], -1
        if size >= big * A[p0]:
            legs[dd].append((tc[p0] - tf * MIN, tc[p1]))
    out = {}
    for dd, lg in legs.items():
        s = np.array([x[0] for x in lg], "datetime64[ns]")
        e = np.array([x[1] for x in lg], "datetime64[ns]")
        b = (s >= np.datetime64(PER["BUILD"][0])) & (s < np.datetime64(PER["BUILD"][1]))
        out[dd] = (s[b], e[b])
    return out


def catch_rate(legs, TJ, R):
    s, e = legs
    if len(s) == 0:
        return np.nan
    i = np.searchsorted(s, TJ, side="right") - 1
    ok = (i >= 0) & (R >= 1.0)
    ok[ok] &= TJ[ok] < e[i[ok]]
    return len(np.unique(i[ok])) / len(s)


# ------------------------------------------------------------------ grid
def grid(m):
    C = contexts(m)
    keys, S, N, CR = [], [], [], []
    t0 = time.time()
    for tf in TFS:
        P = prep_tf(m, tf, C)
        legs = zigzag_legs(P, tf) if MODE == "today" else None
        for d in SIDES:
            LS = lists_for(P, d)
            for imp, zone, nt in itertools.product(IMPS, ZONES, TURNS):
                sigs = signals(LS, d, imp, zone, nt)
                K, res = sim_set(m, P, sigs, d)
                T = P["tc"][K] if len(K) else np.array([], "datetime64[ns]")
                mi = month_idx(T) if len(K) else np.array([], np.int64)
                for ctx, ses in itertools.product(CTXS, SESS):
                    msk = ctx_mask(P, K, d, ctx, ses) & (mi >= 0) & (mi < NMO) if len(K) else np.zeros(0, bool)
                    for ex in EXITS:
                        J, X, R, TM = res[ex]
                        kp = one_position(J, X, msk) if len(K) else np.zeros(0, np.int64)
                        keys.append((tf, imp, zone, nt, d, ctx, ses, ex))
                        S.append(np.bincount(mi[kp], weights=R[kp], minlength=NMO)[:NMO].astype(np.float32))
                        N.append(np.bincount(mi[kp], minlength=NMO)[:NMO].astype(np.int32))
                        if legs is not None and len(kp):
                            CR.append(catch_rate(legs[d], m.t[J[kp]], R[kp]))
                        else:
                            CR.append(np.nan)
            del LS
            print(f"{MODE} {tf}m side {d:+d} done, {len(keys)} versions ({time.time() - t0:.0f}s)", flush=True)
        nlegs = {dd: len(legs[dd][0]) for dd in SIDES} if legs is not None else {}
        with open(OUT / f"legs_{tf}.pkl", "wb") as f:
            pickle.dump(nlegs, f)
        del P
    return keys, np.vstack(S), np.vstack(N), np.array(CR, float)


def mstats(S, N, p):
    a, b = PM[p]
    s, n = S[:, a:b].astype(float), N[:, a:b].sum(1)
    sd = s.std(1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(sd > 0, s.mean(1) / (sd / np.sqrt(b - a)), 0.0)
        avg = np.where(n > 0, s.sum(1) / np.maximum(n, 1), np.nan)
    yrs = (b - a + 11) // 12
    pad = np.zeros((len(s), yrs * 12 - (b - a)))
    yu = (np.hstack([s, pad]).reshape(len(s), yrs, 12).sum(2) > 0).sum(1)
    return {"n": n, "avg": avg, "t": t, "usd": s.sum(1) * DOLLARS / (b - a), "yu": yu}


def name(k):
    tf, imp, zone, nt, d, ctx, ses, ex = k
    return f"{tf}m wave {imp:g} ATR pullback {zone}% turn {nt} {'LONG' if d > 0 else 'SHORT'} {ctx} {ses} exit={ex}"


# ------------------------------------------------------------------ one version, full trade list
def version_trades(m, C, k, P=None):
    tf, imp, zone, nt, d, ctx, ses, ex = k
    P = P or prep_tf(m, tf, C)
    sigs = signals(lists_for(P, d), d, imp, zone, nt)
    K, res = sim_set(m, P, sigs, d, exits=(ex,))
    J, X, R, TM = res[ex]
    T = P["tc"][K]
    mi = month_idx(T)
    kp = one_position(J, X, ctx_mask(P, K, d, ctx, ses) & (mi >= 0) & (mi < NMO))
    out = []
    for i in kp.tolist():
        j, x = int(J[i]), int(X[i])
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        out.append((T[i], m.t[j], d, float(R[i]), m.t[x], np.nan, float(TM[i]), j))
    return out, P


def check():
    m = R29.Mkt("GOLD")
    R29._V.pop("GOLD", None)
    C = contexts(m)
    tr, _ = version_trades(m, C, (120, 3.0, "24-50", 3, 1, "NONE", "ALL", "R2"))
    T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
    R = np.array([x[3] for x in tr])
    print("engine check (round 74: 138 trades, +0.176R, t 1.28):", {k: round(v, 3) if isinstance(v, float) else v
                                                                     for k, v in R28.pst(T, R, *PER["BUILD"]).items()})


# ------------------------------------------------------------------ main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    m = R29.Mkt("GOLD")
    R29._V.pop("GOLD", None)
    keys, S, N, CR = grid(m)
    np.savez_compressed(OUT / f"grid_{MODE}.npz", S=S, N=N, CR=CR)
    with open(OUT / f"keys_{MODE}.pkl", "wb") as f:
        pickle.dump(keys, f)
    st = {p: mstats(S, N, p) for p in PM}
    tfa = np.array([k[0] for k in keys])
    L = [f"Round 77 ({MODE}): MAX TEST on gold - buy the pullback to catch the big move (plan: results/ROUND77_PLAN.md). "
         f"{len(keys):,} versions; 1R = entry - stop; $ = R x $33. Grid time {time.time() - t0:.0f}s.", ""]
    L.append("A. Versions with a positive average, per bar size (2017-22 / 2023-24 / 2025-26), and how many have t >= 2 in 2017-22:")
    for tf in TFS:
        sel = tfa == tf
        cnt = [int(((st[p]["avg"] > 0) & sel).sum()) for p in PM]
        L.append(f"   {tf:4d}m: {cnt[0]:5d} / {cnt[1]:5d} / {cnt[2]:5d} of {int(sel.sum())}; t >= 2 in 2017-22: "
                 f"{int(((st['BUILD']['t'] >= 2) & sel).sum())}")
    cnt = [int((st[p]["avg"] > 0).sum()) for p in PM]
    L.append(f"   all : {cnt[0]:5d} / {cnt[1]:5d} / {cnt[2]:5d} of {len(keys)}")
    for side, lab in ((1, "LONG"), (-1, "SHORT")):
        sel = np.array([k[4] == side for k in keys])
        cnt = [int(((st[p]["avg"] > 0) & sel).sum()) for p in PM]
        L.append(f"   {lab:5s}: {cnt[0]:5d} / {cnt[1]:5d} / {cnt[2]:5d} of {int(sel.sum())}")
    B = st["BUILD"]
    order = np.argsort(-np.nan_to_num(np.where(B["n"] >= 100, B["t"], -9), nan=-9))
    L.append("   Top 15 by 2017-22 t (>= 100 trades; 2017-22 numbers only):")
    for i in order[:15]:
        L.append(f"      {name(keys[i]):78s}: {B['n'][i]:5d} trades, avg {B['avg'][i]:+.3f}R, ${B['usd'][i]:+.0f}/month, "
                 f"t {B['t'][i]:.2f}, years up {B['yu'][i]}/6")
    qual = np.flatnonzero((B["n"] >= 100) & (B["avg"] >= 0.10) & (B["t"] >= 4.0) & (B["yu"] >= 4))
    L.append(f"   Qualify (>= 100 trades, >= +0.10R, t >= 4.0, >= 4 of 6 years up): {len(qual)}")
    if MODE != "today":
        txt = "\n".join(L)
        (OUT / f"results_{MODE}.txt").write_text(txt, encoding="utf-8")
        print(txt)
        return
    C = contexts(m)
    fin = sorted(qual.tolist(), key=lambda i: -B["t"][i])[:3]
    L.append("")
    L.append(f"B. Finalists ({len(fin)}), one try on 2023-24 and 2025-26:")
    rng = np.random.default_rng(77)
    passed = []
    for i in fin:
        k = keys[i]
        tr, P = version_trades(m, C, k)
        # risk as a share of price for the random copies: rebuild from the R definition (stop distance)
        sigs = signals(lists_for(P, k[4]), k[4], k[1], k[2], k[3])
        smap = {P["last"][s[0]] + 1: s for s in sigs}
        tr7 = []
        for (T, tj, d, R, tx, _, tm, j) in tr:
            kk, pl, w = smap[j]
            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
            stop = pl - d * 0.25 * P["a"][kk]
            if (px - stop) * d < 0.5 * P["a"][kk]:
                stop = px - d * 0.5 * P["a"][kk]
            tr7.append((T, tj, d, R, tx, (px - stop) * d / px, tm))
        RD = R74.rand_copies(m, tr7, rng)
        T_ = np.array([np.datetime64(x[0], "ns") for x in tr7], "datetime64[ns]")
        R_ = np.array([x[3] for x in tr7])
        bm = (T_ >= np.datetime64(PER["BUILD"][0])) & (T_ < np.datetime64(PER["BUILD"][1]))
        draws = np.array([np.nanmean(RD[np.arange(len(RD)), rng.integers(0, R74.NR, len(RD))]) for _ in range(200)])
        beat = float((draws < R_[bm].mean()).mean())
        m15 = copy.copy(m)
        m15.sp = m.sp * 1.5
        tx15, _ = version_trades(m15, C, k, P)
        Tx = np.array([np.datetime64(x[0], "ns") for x in tx15], "datetime64[ns]")
        Rx = np.array([x[3] for x in tx15])
        xb, xc = R28.pst(Tx, Rx, *PER["BUILD"]), R28.pst(Tx, Rx, *PER["CHECK"])
        ps = {p: R28.pst(T_, R_, *PER[p]) for p in PER}
        Cc, E = ps["CHECK"], ps["EXAM"]
        g1 = beat >= 0.95
        g2 = g1 and Cc.get("n", 0) >= 3 and Cc["avg"] > 0 and Cc["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E.get("n", 0) >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
        hold = np.median([(np.datetime64(x[4], "ns") - np.datetime64(x[1], "ns")) / np.timedelta64(1, "h") for x in tr7])
        L.append(f"   {name(k)}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; random copies "
                 f"{np.nanmean(draws):+.3f}R (beat {beat:.0%}); x1.5 {xb.get('avg', np.nan):+.3f} / {xc.get('avg', np.nan):+.3f}; "
                 f"median hold {hold:.1f} h; catches {CR[i]:.0%} of big moves")
        for p in PER:
            s_ = ps[p]
            L.append(f"        {p}: {s_.get('n', 0)} trades, win {s_.get('win', 0):.0%}, avg {s_.get('avg', np.nan):+.3f}R, "
                     f"${s_.get('usd_mo', 0):+.0f}/month, t {s_.get('td', np.nan):.2f}, years up {s_.get('yrs_up', 0)}/{s_.get('yrs', 0)}, "
                     f"worst drop ${s_.get('dd', 0):,.0f}")
        if g3:
            passed.append((i, tr7))
    for i, tr7 in passed:
        k = keys[i]
        tf, imp, zone, nt = k[:4]
        zl = list(ZONES)
        nbk = []
        for pos, lst in ((0, TFS), (1, IMPS), (2, zl), (3, TURNS)):
            q = lst.index(k[pos])
            for dq in (-1, 1):
                if 0 <= q + dq < len(lst):
                    nk = list(k)
                    nk[pos] = lst[q + dq]
                    nbk.append(tuple(nk))
        kidx = {kk: ii for ii, kk in enumerate(keys)}
        okn = 0
        L.append(f"   Nearby settings for {name(k)} (ordered settings: bar size, wave, zone, turn):")
        for nk in nbk:
            ii = kidx[nk]
            ok = st["BUILD"]["avg"][ii] > 0 and st["BUILD"]["t"][ii] >= 2.0 and st["CHECK"]["avg"][ii] > 0 and st["EXAM"]["avg"][ii] > 0
            okn += ok
            L.append(f"      {name(nk):78s}: {'ok  ' if ok else 'FAIL'} $" + " / $".join(f"{st[p]['usd'][ii]:+.0f}" for p in PM)
                     + f" a month, 2017-22 t {st['BUILD']['t'][ii]:.2f}")
        L.append(f"      -> {okn} of {len(nbk)} neighbours ok: {'ROBUST' if okn >= 2 * len(nbk) / 3 else 'not robust'}")
        rk = [abs(x[5]) * m.o[int(np.searchsorted(m.t, np.datetime64(x[1], 'ns')))] for x in tr7
              if np.datetime64(x[0], "ns") >= np.datetime64("2025-01-01")]
        if rk:
            L.append(f"      Lot check: 0.01 lot (1 oz) risks ~${np.median(rk):.2f} a trade in 2025-26 (max ${max(rk):.2f}); "
                     f"$33 a trade = ~{33 / np.median(rk) * 0.01:.2f} lot")

    # C. catching the big moves
    L.append("")
    L.append("C. Catching the big moves (2017-22; big move = hindsight zigzag leg >= 10 ATR with no 3-ATR pullback against it):")
    for tf in TFS:
        nl = pickle.load(open(OUT / f"legs_{tf}.pkl", "rb"))
        sel = (tfa == tf) & np.isfinite(CR)
        L.append(f"   {tf}m: big moves up {nl.get(1, 0)}, down {nl.get(-1, 0)}; versions' catch share: median "
                 f"{np.nanmedian(CR[sel]):.0%}, best {np.nanmax(CR[sel]):.0%}")
        for lim in (0.3, 0.5, 0.7, 0.9):
            ss = np.flatnonzero(sel & (CR >= lim))
            if len(ss):
                b = ss[np.argmax(B["usd"][ss])]
                L.append(f"      catch >= {lim:.0%}: {len(ss):4d} versions; best 2017-22 ${B['usd'][b]:+.0f}/month ({name(keys[b])}, "
                         f"catches {CR[b]:.0%}, {B['n'][b]} trades, avg {B['avg'][b]:+.3f}R; then ${st['CHECK']['usd'][b]:+.0f} / "
                         f"${st['EXAM']['usd'][b]:+.0f} a month)")
            else:
                L.append(f"      catch >= {lim:.0%}: none")
    hi = np.flatnonzero(np.isfinite(CR) & (CR >= 0.5))
    L.append(f"   All bar sizes: {len(hi)} versions catch >= 50% of big moves; of these {int((B['usd'][hi] > 0).sum())} make money in 2017-22, "
             f"{int(((B['usd'][hi] > 0) & (st['CHECK']['usd'][hi] > 0) & (st['EXAM']['usd'][hi] > 0)).sum())} in all three periods.")

    # D. walk-forward tailoring
    L.append("")
    L.append("D. Walk-forward tailoring: each year take the best version by t over the 3 years before (>= 60 trades, average > 0):")
    oos1, oos10 = [], []
    for Y in range(2020, 2027):
        a, b = (Y - 3 - 2017) * 12, (Y - 2017) * 12
        c = min(b + 12, NMO)
        s, n = S[:, a:b].astype(float), N[:, a:b].sum(1)
        sd = s.std(1, ddof=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where((sd > 0) & (n >= 60) & (s.sum(1) > 0), s.mean(1) / (sd / np.sqrt(b - a)), -9)
        top = np.argsort(-t)[:10]
        o1 = S[top[0], b:c].astype(float)
        o10 = S[top, b:c].astype(float).mean(0)
        oos1.append(o1)
        oos10.append(o10)
        L.append(f"   {Y}: picked {name(keys[top[0]])} (t {t[top[0]]:.2f}) -> {Y} ${o1.sum() * DOLLARS / (c - b):+.0f}/month; "
                 f"best-10 average ${o10.sum() * DOLLARS / (c - b):+.0f}/month")
    for lab, o in (("TOP1", np.concatenate(oos1)), ("TOP10", np.concatenate(oos10))):
        tt = o.mean() / (o.std(ddof=1) / np.sqrt(len(o)))
        e = o[-23:]
        works = o.mean() > 0 and tt >= 2.0 and e.sum() > 0
        L.append(f"   {lab}: 2020-26 ${o.mean() * DOLLARS:+.0f}/month, t {tt:.2f}; 2025-26 ${e.mean() * DOLLARS:+.0f}/month -> "
                 f"{'tailoring WORKS' if works else 'tailoring does not work'}")
    L.append("")
    L.append(f"Summary: {len(qual)} qualify, {len(fin)} finalists, {len(passed)} pass. Total time {time.time() - t0:.0f}s.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        check()
    else:
        main()
