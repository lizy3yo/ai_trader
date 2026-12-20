"""Round 73: the user's EMA 8/13/21 fan staircase on BTC / ETH - 48 versions chosen on 2017-22 only, finalists tried once.

Plan (written before any result): results/ROUND73_PLAN.md
    python tools/round73.py     -> results/round73/results.txt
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
import round71 as R71  # noqa: E402

R47, R32, R29, R28 = R71.R47, R71.R32, R71.R29, R71.R28
OUT = ROOT / "results/round73"
PER = R28.PER
SYMS = ["BTCUSD", "ETHUSD"]
TFS = (15, 30, 60, 120)
TRIGS = ("FAN", "POWER")
EXITS = ("E8", "E21", "T2")
SIDES = ("BOTH", "LONG")


def prep(m, v, minutes):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    nb = len(bc)
    cut = np.r_[0, last[:-1] + 1]
    bo = m.o[cut]
    bv = np.add.reduceat(v, cut).astype(float)
    e8, e13, e21, e200 = (R71.ema(bc, n) for n in (8, 13, 21, 200))
    a = R32.atr_bars(bh, bl, bc, 14)
    vavg = pd.Series(bv).shift(1).rolling(20).mean().to_numpy()
    P = {"last": last, "tc": tc, "a": a, "nb": nb, "trig": {}, "ctx": {"NONE": {}}, "brk21": {}, "brk8": {}}
    for d in (1, -1):
        order = ((e8 > e13) & (e13 > e21)) if d > 0 else ((e8 < e13) & (e13 < e21))
        mov = np.r_[False, (np.sign(np.diff(e8)) == d) & (np.sign(np.diff(e13)) == d) & (np.sign(np.diff(e21)) == d)]
        stack = order & mov & ((bc - e8) * d > 0) & ((bc - e200) * d > 0)
        prior = pd.Series(order.astype(float)).shift(1).rolling(10).max().to_numpy()
        fan = stack & (prior == 0)
        fan[:300] = False
        P["trig"][("FAN", d)] = fan
        P["trig"][("POWER", d)] = fan & ((bc - bo) * d >= a) & (bv >= 1.5 * vavg)
        P["ctx"]["NONE"][d] = np.ones(nb, bool)
        P["brk21"][d] = R71.next_true(((bc - e21) * d) < 0)
        P["brk8"][d] = R71.next_true(((bc - e8) * d) < 0)
    return P


def monthly(T, R):
    s = pd.Series(R, index=pd.DatetimeIndex(T))
    return s.groupby(s.index.to_period("M")).sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0.0)


def main():
    pst = R28.pst
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    MK, V = {}, {}
    for s in SYMS:
        MK[s] = R29.Mkt(s)
        V[s] = np.asarray(R29._V.pop(s), float)
        assert len(V[s]) == MK[s].n
    rows, trades = [], {}
    for tf in TFS:
        PP = {s: prep(MK[s], V[s], tf) for s in SYMS}
        for trig, ex, side in itertools.product(TRIGS, EXITS, SIDES):
            key = (tf, trig, ex, side)
            tr = {s: R71.run(MK[s], PP[s], trig, "NONE", ex, side) for s in SYMS}
            trades[key] = tr
            T, R = R71.arr(sorted(tr["BTCUSD"] + tr["ETHUSD"], key=lambda x: x[0]))
            st = {p: pst(T, R, *PER[p]) for p in PER}
            st["coins"] = sum(1 for s in SYMS if pst(*R71.arr(tr[s]), *PER["BUILD"]).get("avg", -1) > 0)
            rows.append((key, st))
        print(f"{tf}-minute done ({time.time() - t0:.0f}s)", flush=True)

    def name(k):
        return f"{k[0]}m {k[1]} exit={k[2]} {k[3]}"

    L = ["Round 73: the user's EMA-fan staircase on BTC / ETH (plan: results/ROUND73_PLAN.md). Today's XM costs; 1R = the 2-ATR stop; "
         "$ = R x $33.", ""]
    nb_pos = sum(1 for _, st in rows if st["BUILD"].get("avg", -1) > 0)
    qual = [(k, st) for k, st in rows if st["BUILD"].get("n", 0) >= 100 and st["BUILD"]["avg"] >= 0.10 and st["BUILD"]["td"] >= 3.0
            and st["BUILD"]["yrs_up"] >= 4 and st["coins"] == 2]
    L.append(f"A. Selection on 2017-22 only: {nb_pos} of {len(rows)} versions positive; {len(qual)} qualify (>= 100 trades, >= +0.10R, "
             f"t >= 3.0, >= 4 of 6 years up, both coins positive).")
    L.append("   Top 12 versions by 2017-22 t (2017-22 numbers only):")
    for k, st in sorted(rows, key=lambda r: -np.nan_to_num(r[1]["BUILD"].get("td", -9), nan=-9))[:12]:
        B = st["BUILD"]
        L.append(f"      {name(k):30s}: {B.get('n', 0):5d} trades, win {B.get('win', 0):.0%}, avg {B.get('avg', np.nan):+.3f}R, "
                 f"${B.get('usd_mo', 0):+.0f}/month, t {B.get('td', np.nan):.2f}, years up {B.get('yrs_up', 0)}/{B.get('yrs', 0)}, "
                 f"coins up {st['coins']}/2")
    fin = sorted(qual, key=lambda r: -r[1]["BUILD"]["td"])[:3]
    L.append("")
    L.append(f"B. Finalists ({len(fin)}), one try on 2023-24 and 2025-26:")
    rng = np.random.default_rng(73)
    sl = []
    for s in SYMS:
        tr = pickle.load(open(ROOT / f"results/round53/today/sl_{s}.pkl", "rb"))["res"]["SECOND-30M"]
        sl += [(np.datetime64(x[0], "ns"), x[3]) for x in tr]
    msl = monthly(np.array([x[0] for x in sl]), np.array([x[1] for x in sl]))
    hz = {s: pickle.load(open(ROOT / f"results/round31/hourly_{s}.pkl", "rb")) for s in SYMS}
    npass = 0
    for k, st in fin:
        trs = trades[k]
        RDs, Txs, Rxs = [], [], []
        for s in SYMS:
            RDs.append(R71.rand_copies(MK[s], trs[s], k[2] == "T2", rng))
            m15 = copy.copy(MK[s])
            m15.sp = MK[s].sp * 1.5
            Tx, Rx = R71.arr(R71.run(m15, prep(m15, V[s], k[0]), k[1], "NONE", k[2], k[3]))
            Txs.append(Tx)
            Rxs.append(Rx)
        RD = np.vstack(RDs)
        T, R = R71.arr(sorted(trs["BTCUSD"] + trs["ETHUSD"], key=lambda x: x[0]))
        draws = np.array([np.nanmean(RD[np.arange(len(RD)), rng.integers(0, R71.NR, len(RD))]) for _ in range(200)])
        bmask = (T >= np.datetime64(PER["BUILD"][0])) & (T < np.datetime64(PER["BUILD"][1]))
        beat = float((draws < R[bmask].mean()).mean())
        Tx, Rx = np.concatenate(Txs), np.concatenate(Rxs)
        o = np.argsort(Tx)
        Tx, Rx = Tx[o], Rx[o]
        xb, xc = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"])
        Cc, E = st["CHECK"], st["EXAM"]
        g1 = beat >= 0.95
        g2 = g1 and Cc.get("n", 0) >= 3 and Cc["avg"] > 0 and Cc["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E.get("n", 0) >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        mt = monthly(T, R)
        cor = [np.corrcoef(mt[(mt.index >= pd.Period(a, "M")) & (mt.index < pd.Period(b, "M"))],
                           msl[(msl.index >= pd.Period(a, "M")) & (msl.index < pd.Period(b, "M"))])[0, 1] for a, b in PER.values()]
        hold = np.median([(np.datetime64(x[4], "ns") - np.datetime64(x[1], "ns")) / np.timedelta64(1, "h") for x in trs["BTCUSD"] + trs["ETHUSD"]])
        lots = []
        for s in SYMS:
            tc, bc = np.asarray(hz[s]["tc"]), np.asarray(hz[s]["bc"])
            xs = [x for x in trs[s] if np.datetime64(x[0], "ns") >= np.datetime64("2025-01-01")]
            rk = np.array([0.01 * x[5] * bc[max(int(np.searchsorted(tc, np.datetime64(x[1], "ns"))) - 1, 0)] for x in xs])
            lots.append(f"{s[:3]} 0.01 lot ~${np.median(rk):.2f} (max ${rk.max():.2f})" if len(rk) else f"{s[:3]} -")
        L.append(f"   {name(k)}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; random copies "
                 f"{np.nanmean(draws):+.3f}R (beat {beat:.0%}); x1.5 {xb.get('avg', np.nan):+.3f} / {xc.get('avg', np.nan):+.3f}; "
                 f"median hold {hold:.1f} h; corr with the 30m second leg {cor[0]:.2f} / {cor[1]:.2f} / {cor[2]:.2f}; " + "; ".join(lots))
        for p in PER:
            s_ = st[p]
            L.append(f"        {p}: {s_.get('n', 0)} trades, win {s_.get('win', 0):.0%}, avg {s_.get('avg', np.nan):+.3f}R, "
                     f"${s_.get('usd_mo', 0):+.0f}/month, t {s_.get('td', np.nan):.2f}, years up {s_.get('yrs_up', 0)}/{s_.get('yrs', 0)}, "
                     f"worst drop ${s_.get('dd', 0):,.0f}")
    L.append("")
    for p in ("CHECK", "EXAM"):
        pos = sum(1 for _, st in rows if st[p].get("avg", -1) > 0)
        posq = sum(1 for _, st in qual if st[p].get("avg", -1) > 0)
        L.append(f"C. {p}: {pos} of {len(rows)} versions positive; of the {len(qual)} that qualified, {posq} positive.")
    L.append("")
    L.append(f"Summary: {npass} of {len(fin)} finalists pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
