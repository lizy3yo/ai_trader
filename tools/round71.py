"""Round 71: tailoring the user's gold EMA-fan pattern - 144 versions chosen on 2017-22 only, finalists tried once on 2023-26.

Plan (written before any result): results/ROUND71_PLAN.md
    python tools/round71.py     -> results/round71/rows.pkl, results/round71/results.txt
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
import round52 as R52  # noqa: E402
import round47 as R47  # noqa: E402

R32, R31, R30, R29, R28 = R52.R32, R52.R31, R52.R30, R52.R29, R52.R28
OUT = ROOT / "results/round71"
PER = R28.PER
TFS = (5, 15, 30, 60)
TRIGS = ("FAN", "POWER")
CTXS = ("NONE", "HTF", "DAILY")
EXITS = ("E21", "E8", "T2")
SIDES = ("BOTH", "LONG")
MAXBARS = 240
NR = 20
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def next_true(flag):
    n = len(flag)
    idx = np.where(flag, np.arange(n), n)
    return np.minimum.accumulate(idx[::-1])[::-1]


def contexts(m):
    last4, bh4, bl4, bc4, tc4 = R47.bars_min(m, 240)
    f8, f13, f21 = ema(bc4, 8), ema(bc4, 13), ema(bc4, 21)
    up4, dn4 = (f8 > f13) & (f13 > f21), (f8 < f13) & (f13 < f21)
    t = pd.DatetimeIndex(m.t)
    dc = pd.Series(m.c, index=t).groupby(t.normalize()).last()
    de = dc.ewm(span=50, adjust=False).mean()
    days = dc.index.to_numpy()
    return tc4, up4, dn4, days, (dc > de).to_numpy(), (dc < de).to_numpy()


def prep(m, v, minutes, C):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    nb = len(bc)
    cut = np.r_[0, last[:-1] + 1]
    bo = m.o[cut]
    bv = np.add.reduceat(v, cut).astype(float)
    e8, e13, e21, e200 = ema(bc, 8), ema(bc, 13), ema(bc, 21), ema(bc, 200)
    a = R32.atr_bars(bh, bl, bc, 14)
    vavg = pd.Series(bv).shift(1).rolling(20).mean().to_numpy()
    hr = pd.DatetimeIndex(tc - MIN).hour.to_numpy()
    inwin = (hr >= 3) & (hr <= 11)
    tc4, up4, dn4, days, dup, ddn = C
    k4 = np.searchsorted(tc4, tc, side="right") - 1
    kd = np.searchsorted(days, pd.DatetimeIndex(tc - MIN).normalize().to_numpy(), side="left") - 1
    P = {"last": last, "tc": tc, "a": a, "nb": nb, "trig": {}, "ctx": {"NONE": {}, "HTF": {}, "DAILY": {}}, "brk21": {}, "brk8": {}}
    for d in (1, -1):
        order = ((e8 > e13) & (e13 > e21)) if d > 0 else ((e8 < e13) & (e13 < e21))
        mov = np.r_[False, (np.sign(np.diff(e8)) == d) & (np.sign(np.diff(e13)) == d) & (np.sign(np.diff(e21)) == d)]
        stack = order & mov & ((bc - e8) * d > 0) & ((bc - e200) * d > 0)
        prior = pd.Series(order.astype(float)).shift(1).rolling(10).max().to_numpy()
        fan = stack & (prior == 0) & inwin
        fan[:300] = False
        power = fan & ((bc - bo) * d >= a) & (bv >= 1.5 * vavg)
        P["trig"][("FAN", d)], P["trig"][("POWER", d)] = fan, power
        P["ctx"]["NONE"][d] = np.ones(nb, bool)
        P["ctx"]["HTF"][d] = (k4 >= 0) & np.where(k4 >= 0, (up4 if d > 0 else dn4)[np.maximum(k4, 0)], False)
        P["ctx"]["DAILY"][d] = (kd >= 0) & np.where(kd >= 0, (dup if d > 0 else ddn)[np.maximum(kd, 0)], False)
        P["brk21"][d] = next_true(((bc - e21) * d) < 0)
        P["brk8"][d] = next_true(((bc - e8) * d) < 0)
    return P


def run(m, P, trig, ctx, ex, side):
    last, tc, a, nb = P["last"], P["tc"], P["a"], P["nb"]
    sigs = []
    for d in ((1, -1) if side == "BOTH" else (1,)):
        mask = P["trig"][(trig, d)] & P["ctx"][ctx][d]
        sigs += [(k, d) for k in np.flatnonzero(mask)]
    sigs.sort()
    out, busy = [], -1
    for k, d in sigs:
        j = last[k] + 1
        if j >= m.n - 2 or j <= busy or k + 1 >= nb:
            continue
        brk = P["brk8"][d] if ex == "E8" else P["brk21"][d]
        q = min(int(brk[k + 1]), k + MAXBARS, nb - 1)
        end = min(last[q] + 1, m.n - 1)
        if end <= j:
            continue
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        risk = 2 * a[k]
        if ex == "T2":
            x, fill = R31.bracket2(m, j, d, px, px - d * risk, px + d * 2 * risk, end)
        else:
            x, fill = R30.held(m, j, d, px, risk, end)
        busy = x
        out.append((tc[k], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, risk), m.t[x], risk / px))
    return out


def rand_copies(m, tr, tgt, rng):
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    rd = []
    for (T, tj, d, R, tx, ratio) in tr:
        if not (b0 <= T < b1):
            continue
        dur = np.datetime64(tx, "ns") - np.datetime64(tj, "ns")
        vals = np.full(NR, np.nan)
        for q in range(NR):
            for _ in range(6):
                off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                tt = np.datetime64(tj, "ns") + off * DAY
                jj = int(np.searchsorted(m.t, tt))
                if jj >= m.n - 2 or abs(m.t[jj] - tt) > 2 * MIN:
                    continue
                e = max(m.idx_at(m.t[jj] + dur), jj + 1)
                p = m.o[jj] + (m.sp[jj] if d > 0 else 0.0)
                r = ratio * p
                if tgt:
                    x, fill = R31.bracket2(m, jj, d, p, p - d * r, p + d * 2 * r, e)
                else:
                    x, fill = R30.held(m, jj, d, p, r, e)
                vals[q] = R30.rvalue(m, jj, x, d, p, fill, r)
                break
        rd.append(vals)
    return np.array(rd)


def arr(tr):
    T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
    R = np.array([x[3] for x in tr], float)
    return T, R


def main():
    pst = R28.pst
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    m = R29.Mkt("GOLD")
    v = np.asarray(R29._V.pop("GOLD"), float)
    assert len(v) == m.n, (len(v), m.n)
    C = contexts(m)
    rows, trades = [], {}
    for tf in TFS:
        P = prep(m, v, tf, C)
        for trig, ctx, ex, side in itertools.product(TRIGS, CTXS, EXITS, SIDES):
            tr = run(m, P, trig, ctx, ex, side)
            key = (tf, trig, ctx, ex, side)
            trades[key] = tr
            T, R = arr(tr)
            rows.append((key, {p: pst(T, R, *PER[p]) for p in PER}))
        print(f"{tf}-minute done ({time.time() - t0:.0f}s)", flush=True)
    with open(OUT / "rows.pkl", "wb") as f:
        pickle.dump(rows, f)

    def name(k):
        return f"{k[0]}m {k[1]} ctx={k[2]} exit={k[3]} {k[4]}"

    L = ["Round 71: tailoring the user's gold EMA-fan pattern (plan: results/ROUND71_PLAN.md). Today's XM costs; 1R = the 2-ATR stop; "
         "$ = R x $33.", ""]
    nb_pos = sum(1 for _, st in rows if st["BUILD"].get("avg", -1) > 0)
    qual = [(k, st) for k, st in rows if st["BUILD"].get("n", 0) >= 100 and st["BUILD"]["avg"] >= 0.10 and st["BUILD"]["td"] >= 3.0
            and st["BUILD"]["yrs_up"] >= 4]
    L.append(f"A. Selection on 2017-22 only: {nb_pos} of {len(rows)} versions positive; {len(qual)} qualify (>= 100 trades, >= +0.10R, "
             f"t >= 3.0, >= 4 of 6 years up).")
    L.append("   Top 15 versions by 2017-22 t (2017-22 numbers only):")
    for k, st in sorted(rows, key=lambda r: -np.nan_to_num(r[1]["BUILD"].get("td", -9), nan=-9))[:15]:
        B = st["BUILD"]
        L.append(f"      {name(k):42s}: {B.get('n', 0):5d} trades, win {B.get('win', 0):.0%}, avg {B.get('avg', np.nan):+.3f}R, "
                 f"${B.get('usd_mo', 0):+.0f}/month, t {B.get('td', np.nan):.2f}, years up {B.get('yrs_up', 0)}/{B.get('yrs', 0)}")
    fin = sorted(qual, key=lambda r: -r[1]["BUILD"]["td"])[:3]
    L.append("")
    L.append(f"B. Finalists ({len(fin)}), one try on 2023-24 and 2025-26:")
    m15 = copy.copy(m)
    m15.sp = m.sp * 1.5
    npass = 0
    rng = np.random.default_rng(71)
    for k, st in fin:
        tr = trades[k]
        T, R = arr(tr)
        RD = rand_copies(m, tr, k[3] == "T2", rng)
        draws = np.array([np.nanmean(RD[np.arange(len(RD)), rng.integers(0, NR, len(RD))]) for _ in range(200)])
        bmask = (T >= np.datetime64(PER["BUILD"][0])) & (T < np.datetime64(PER["BUILD"][1]))
        beat = float((draws < R[bmask].mean()).mean())
        P15 = prep(m15, v, k[0], C)
        Tx, Rx = arr(run(m15, P15, k[1], k[2], k[3], k[4]))
        xb, xc = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"])
        B, Cc, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = beat >= 0.95
        g2 = g1 and Cc.get("n", 0) >= 3 and Cc["avg"] > 0 and Cc["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E.get("n", 0) >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        L.append(f"   {name(k)}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; random copies "
                 f"{np.nanmean(draws):+.3f}R (beat {beat:.0%}); x1.5 {xb.get('avg', np.nan):+.3f} / {xc.get('avg', np.nan):+.3f}")
        for p in PER:
            s = st[p]
            L.append(f"        {p}: {s.get('n', 0)} trades, win {s.get('win', 0):.0%}, avg {s.get('avg', np.nan):+.3f}R, "
                     f"${s.get('usd_mo', 0):+.0f}/month, t {s.get('td', np.nan):.2f}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}")
    L.append("")
    for p in ("CHECK", "EXAM"):
        pos = sum(1 for _, st in rows if st[p].get("avg", -1) > 0)
        posq = sum(1 for _, st in qual if st[p].get("avg", -1) > 0)
        L.append(f"C. {p}: {pos} of {len(rows)} versions positive; of the {len(qual)} that qualified in 2017-22, {posq} positive.")
    L.append("")
    L.append(f"Summary: {npass} of {len(fin)} finalists pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
