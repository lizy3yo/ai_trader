"""Round 72: the user's gold EMA fan with a POWER candle on 1h / 2h / 4h bars - chosen on 2017-22 only, finalists tried once.

Plan (written before any result): results/ROUND72_PLAN.md
    python tools/round72.py     -> results/round72/results.txt
"""
from __future__ import annotations

import copy
import itertools
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round71 as R71  # noqa: E402

R47, R32, R29, R28 = R71.R47, R71.R32, R71.R29, R71.R28
OUT = ROOT / "results/round72"
PER = R28.PER
TFS = (60, 120, 240)
TRIGS = ("POWER", "POWER2")
CTXS = ("NONE", "DAILY")
EXITS = ("E8", "E21", "T2")
SIDES = ("BOTH", "LONG")
MIN = np.timedelta64(1, "m")


def prep(m, v, minutes, C):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    nb = len(bc)
    cut = np.r_[0, last[:-1] + 1]
    bo = m.o[cut]
    bv = np.add.reduceat(v, cut).astype(float)
    e8, e13, e21, e200 = (R71.ema(bc, n) for n in (8, 13, 21, 200))
    a = R32.atr_bars(bh, bl, bc, 14)
    vavg = pd.Series(bv).shift(1).rolling(20).mean().to_numpy()
    hr = pd.DatetimeIndex(tc - MIN).hour.to_numpy()
    inwin = ~((hr >= 16) & (hr <= 18))
    tc4, up4, dn4, days, dup, ddn = C
    kd = np.searchsorted(days, pd.DatetimeIndex(tc - MIN).normalize().to_numpy(), side="left") - 1
    P = {"last": last, "tc": tc, "a": a, "nb": nb, "trig": {}, "ctx": {"NONE": {}, "DAILY": {}}, "brk21": {}, "brk8": {}}
    for d in (1, -1):
        order = ((e8 > e13) & (e13 > e21)) if d > 0 else ((e8 < e13) & (e13 < e21))
        mov = np.r_[False, (np.sign(np.diff(e8)) == d) & (np.sign(np.diff(e13)) == d) & (np.sign(np.diff(e21)) == d)]
        stack = order & mov & ((bc - e8) * d > 0) & ((bc - e200) * d > 0)
        prior = pd.Series(order.astype(float)).shift(1).rolling(10).max().to_numpy()
        fan = stack & (prior == 0) & inwin
        fan[:300] = False
        P["trig"][("POWER", d)] = fan & ((bc - bo) * d >= a) & (bv >= 1.5 * vavg)
        P["trig"][("POWER2", d)] = fan & ((bc - bo) * d >= 1.5 * a) & (bv >= 2.0 * vavg)
        P["ctx"]["NONE"][d] = np.ones(nb, bool)
        P["ctx"]["DAILY"][d] = (kd >= 0) & np.where(kd >= 0, (dup if d > 0 else ddn)[np.maximum(kd, 0)], False)
        P["brk21"][d] = R71.next_true(((bc - e21) * d) < 0)
        P["brk8"][d] = R71.next_true(((bc - e8) * d) < 0)
    return P


def main():
    pst = R28.pst
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    m = R29.Mkt("GOLD")
    v = np.asarray(R29._V.pop("GOLD"), float)
    assert len(v) == m.n
    C = R71.contexts(m)
    rows, trades = [], {}
    for tf in TFS:
        P = prep(m, v, tf, C)
        for trig, ctx, ex, side in itertools.product(TRIGS, CTXS, EXITS, SIDES):
            tr = R71.run(m, P, trig, ctx, ex, side)
            key = (tf, trig, ctx, ex, side)
            trades[key] = tr
            T, R = R71.arr(tr)
            rows.append((key, {p: pst(T, R, *PER[p]) for p in PER}))
        print(f"{tf}-minute done ({time.time() - t0:.0f}s)", flush=True)

    def name(k):
        return f"{k[0]}m {k[1]} ctx={k[2]} exit={k[3]} {k[4]}"

    L = ["Round 72: the user's gold fan with a POWER candle on slower bars (plan: results/ROUND72_PLAN.md). Today's XM costs; "
         "1R = the 2-ATR stop; $ = R x $33.", ""]
    nb_pos = sum(1 for _, st in rows if st["BUILD"].get("avg", -1) > 0)
    qual = [(k, st) for k, st in rows if st["BUILD"].get("n", 0) >= 50 and st["BUILD"]["avg"] >= 0.10 and st["BUILD"]["td"] >= 3.0
            and st["BUILD"]["yrs_up"] >= 4]
    L.append(f"A. Selection on 2017-22 only: {nb_pos} of {len(rows)} versions positive; {len(qual)} qualify (>= 50 trades, >= +0.10R, "
             f"t >= 3.0, >= 4 of 6 years up).")
    L.append("   Top 12 versions by 2017-22 t (2017-22 numbers only):")
    for k, st in sorted(rows, key=lambda r: -np.nan_to_num(r[1]["BUILD"].get("td", -9), nan=-9))[:12]:
        B = st["BUILD"]
        L.append(f"      {name(k):42s}: {B.get('n', 0):5d} trades, win {B.get('win', 0):.0%}, avg {B.get('avg', np.nan):+.3f}R, "
                 f"${B.get('usd_mo', 0):+.0f}/month, t {B.get('td', np.nan):.2f}, years up {B.get('yrs_up', 0)}/{B.get('yrs', 0)}")
    fin = sorted(qual, key=lambda r: -r[1]["BUILD"]["td"])[:3]
    L.append("")
    L.append(f"B. Finalists ({len(fin)}), one try on 2023-24 and 2025-26:")
    m15 = copy.copy(m)
    m15.sp = m.sp * 1.5
    npass = 0
    rng = np.random.default_rng(72)
    for k, st in fin:
        tr = trades[k]
        T, R = R71.arr(tr)
        RD = R71.rand_copies(m, tr, k[3] == "T2", rng)
        draws = np.array([np.nanmean(RD[np.arange(len(RD)), rng.integers(0, R71.NR, len(RD))]) for _ in range(200)])
        bmask = (T >= np.datetime64(PER["BUILD"][0])) & (T < np.datetime64(PER["BUILD"][1]))
        beat = float((draws < R[bmask].mean()).mean())
        Tx, Rx = R71.arr(R71.run(m15, prep(m15, v, k[0], C), k[1], k[2], k[3], k[4]))
        xb, xc = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"])
        Cc, E = st["CHECK"], st["EXAM"]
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
        L.append(f"C. {p}: {pos} of {len(rows)} versions positive.")
    L.append("")
    L.append(f"Summary: {npass} of {len(fin)} finalists pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
