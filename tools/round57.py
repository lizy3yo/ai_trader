"""Round 57: the second leg on 30-minute / 1-hour bars for gold longs and crypto shorts.

Plan (written before any result): results/ROUND57_PLAN.md
    python tools/round57.py trade      -> results/round57/<tag>/sl_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round57.py report     -> results/round57/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round52 as R52  # noqa: E402
import round47 as R47  # noqa: E402

R32, R30, R29, R28 = R52.R32, R52.R30, R52.R29, R52.R28
OUT = ROOT / "results/round57"
PER, TAG = R28.PER, R28.TAG
CANDS = [("GOLD", 1, ["GOLD"]), ("CRYPTO", -1, ["BTCUSD", "ETHUSD"])]
MKTS = ["GOLD", "BTCUSD", "ETHUSD"]
TFS = (30, 60)
NR = R52.NR


def leg(m, minutes, d):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    mid = pd.Series(bc).ewm(span=24, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 24)
    band = mid + d * 2 * a
    if d > 0:
        cu = np.r_[False, (bc[1:] > band[1:]) & (bc[:-1] <= band[:-1])]
    else:
        cu = np.r_[False, (bc[1:] < band[1:]) & (bc[:-1] >= band[:-1])]
    cu[:100] = False
    out, busy = [], -1
    for i in np.flatnonzero(cu):
        j = last[i] + 1
        if j >= m.n - 1 or j <= busy:
            continue
        px = R52.entry_px(m, j, d)
        cond = (bc[i + 1:] < mid[i + 1:]) if d > 0 else (bc[i + 1:] > mid[i + 1:])
        xb = i + 1 + int(np.argmax(cond)) if cond.any() else len(bc) - 1
        end = min(last[xb] + 1, m.n - 1)
        bx, _ = R30.held(m, j, d, px, 3 * a[i], end)
        busy = bx
        for k in range(i + 1, xb):
            if last[k] >= bx:
                break
            if (bc[k] - px) * d >= 2 * a[i]:
                j2 = last[k] + 1
                if j2 >= end:
                    break
                p2 = R52.entry_px(m, j2, d)
                r2 = 3 * a[k]
                x, fill = R30.held(m, j2, d, p2, r2, min(end, bx))
                out.append((tc[k], m.t[j2], d, R30.rvalue(m, j2, x, d, p2, fill, r2), m.t[x], r2 / p2))
                break
    return out


def trade_one(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    rng = np.random.default_rng(5700 + MKTS.index(sym))
    d = 1 if sym == "GOLD" else -1
    res, rand = {}, {}
    for mins in TFS:
        tr = leg(m, mins, d)
        res[mins], rand[mins] = tr, R52.rand_copies(m, tr, rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"sl_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def pooled(tag, syms, mins, wr=False):
    T, R, S, RD = [], [], [], []
    for s in syms:
        D = pickle.load(open(OUT / tag / f"sl_{s}.pkl", "rb"))
        tr = D["res"][mins]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        RD += D["rand"][mins] if wr else [None] * len(tr)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def report():
    pst = R28.pst
    rng = np.random.default_rng(57)
    L = ["Round 57: the second leg on 30-minute / 1-hour bars for gold longs and crypto shorts (plan: results/ROUND57_PLAN.md). "
         "Today's XM costs; 1R = the leg's 3-ATR stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass, nc = 0, 0
    for g, d, syms in CANDS:
        for mins in TFS:
            nc += 1
            T, R, S, RD = pooled("today", syms, mins, True)
            Tx, Rx, _, _ = pooled("today_x1.5", syms, mins)
            Tn, Rn, _, _ = pooled("net", syms, mins)
            st = {p: pst(T, R, *PER[p]) for p in PER}
            xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
            mk_pos = sum(1 for s in syms if pst(T[S == s], R[S == s], *PER["BUILD"]).get("avg", -1) > 0)
            idx = [i for i in range(len(RD)) if RD[i] is not None]
            Aa = np.array([RD[i] for i in idx])
            draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
            beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
            B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
            g1 = B["n"] >= 50 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos == len(syms) and beat >= 0.95
            g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
            g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
            npass += g3
            gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
            L.append(f"   {g} {'LONG' if d > 0 else 'SHORT'} {mins}-minute: {gate}; markets up {mk_pos}/{len(syms)}; random copies "
                     f"{ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}; old spreads 2017-22 "
                     f"{f(old, 'avg', '+.3f')}")
            for p in PER:
                s = st[p]
                L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                         f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                         f"worst drop ${s.get('dd', 0):,.0f}")
            if len(syms) > 1:
                for s in syms:
                    q = [pst(T[S == s], R[S == s], *PER[p]) for p in PER]
                    L.append(f"          {s}: " + " | ".join(f"{p} {f(x, 'n', 'd')} tr {f(x, 'avg', '+.3f')}R "
                                                        f"${f(x, 'usd_mo', '+.0f')}/mo" for p, x in zip(PER, q)))
    L.append("")
    L.append(f"Summary: {npass} of {nc} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "trade":
        t0 = time.time()
        with Pool(3) as p:
            for _ in p.imap_unordered(trade_one, MKTS):
                pass
        print(f"[{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
