"""Round 61: managing the 30-minute crypto second leg (slower 2h / 4h exits, break-even stop) - paired, same entries.

Plan (written before any result): results/ROUND61_PLAN.md
    python tools/round61.py trade      -> results/round61/<tag>/v_<SYM>.pkl (R28_SPX=1.5 for the spread check)
    python tools/round61.py report     -> results/round61/results.txt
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
OUT = ROOT / "results/round61"
PER, TAG = R28.PER, R28.TAG
SYMS = ["BTCUSD", "ETHUSD"]
VARS = ("ROUND53", "HOLD-2H", "HOLD-4H", "BREAKEVEN", "HOLD-2H-1POS", "HOLD-4H-1POS")   # 1POS: one position per coin (added after the
# first run showed HOLD-2H / HOLD-4H let a new entry open while the previous slow-exit trade was still open)


def kel(m, minutes):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    mid = pd.Series(bc).ewm(span=24, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 24)
    return last, bc, tc, mid, a


def next_below(bc, mid):
    n = len(bc)
    idx = np.where(bc < mid, np.arange(n), n)
    return np.minimum.accumulate(idx[::-1])[::-1]


def first_hi(m, a, b, level):
    while a <= b:
        e = min(b, a + 2879)
        hit = m.h[a:e + 1] >= level
        if hit.any():
            return a + int(np.argmax(hit))
        a = e + 1
    return None


def slow_exit(m, j2, slow):
    last, nb = slow
    q = int(np.searchsorted(last, j2))
    if q >= len(last):
        return m.n - 1
    q2 = nb[q]
    return m.n - 1 if q2 >= len(last) else min(last[q2] + 1, m.n - 1)


def breakeven(m, j2, p2, r2, e):
    stop0 = p2 - r2
    s0 = R30.first_stop(m, j2, e - 1, 1, stop0)
    a = first_hi(m, j2, e - 1, p2 + r2)
    if s0 is not None and (a is None or s0 <= a):
        return s0, R30.stop_fill(m, s0, 1, stop0)
    if a is None:
        return e, m.o[e]
    s1 = R30.first_stop(m, a + 1, e - 1, 1, p2) if a + 1 <= e - 1 else None
    if s1 is not None:
        return s1, R30.stop_fill(m, s1, 1, p2)
    return e, m.o[e]


def trade_one(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    last, bc, tc, mid, a = kel(m, 30)
    slows = {}
    for nm, mins in (("HOLD-2H", 120), ("HOLD-4H", 240)):
        l2, b2, _, m2, _ = kel(m, mins)
        slows[nm] = (l2, next_below(b2, m2))
    up = mid + 2 * a
    cu = np.r_[False, (bc[1:] > up[1:]) & (bc[:-1] <= up[:-1])]
    cu[:100] = False
    out = {v: [] for v in VARS}
    vbusy = {v: -1 for v in VARS}
    busy = -1
    for i in np.flatnonzero(cu):
        j = last[i] + 1
        if j >= m.n - 1 or j <= busy:
            continue
        px = m.o[j] + m.sp[j]
        cond = bc[i + 1:] < mid[i + 1:]
        xb = i + 1 + int(np.argmax(cond)) if cond.any() else len(bc) - 1
        end = min(last[xb] + 1, m.n - 1)
        bx, _ = R30.held(m, j, 1, px, 3 * a[i], end)
        busy = bx
        for k in range(i + 1, xb):
            if last[k] >= bx:
                break
            if bc[k] - px >= 2 * a[i]:
                j2 = last[k] + 1
                if j2 >= end:
                    break
                p2 = m.o[j2] + m.sp[j2]
                r2 = 3 * a[k]
                e0 = min(end, bx)
                for v in VARS:
                    if v.endswith("1POS") and j2 <= vbusy[v]:
                        continue
                    if v == "ROUND53":
                        x, fill = R30.held(m, j2, 1, p2, r2, e0)
                    elif v == "BREAKEVEN":
                        x, fill = breakeven(m, j2, p2, r2, e0)
                    else:
                        e = slow_exit(m, j2, slows[v[:7]])
                        if e <= j2:
                            e = e0
                        x, fill = R30.held(m, j2, 1, p2, r2, e)
                    vbusy[v] = x
                    out[v].append((tc[k], R30.rvalue(m, j2, x, 1, p2, fill, r2), (m.t[x] - m.t[j2]) / np.timedelta64(1, "h")))
                break
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"v_{sym}.pkl", "wb") as f:
        pickle.dump(out, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: {len(out['ROUND53'])} entries", flush=True)
    return sym


def load(tag, v):
    T, R, H = [], [], []
    for s in SYMS:
        tr = pickle.load(open(OUT / tag / f"v_{s}.pkl", "rb"))[v]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[1] for x in tr]
        H += [x[2] for x in tr]
    T, R, H = np.array(T, "datetime64[ns]"), np.array(R, float), np.array(H, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], H[o]


def report():
    pst = R28.pst
    L = ["Round 61: managing the 30-minute crypto second leg (plan: results/ROUND61_PLAN.md). Same entries; today's XM costs; "
         "1R = the 3-ATR (30-minute) stop; $ = R x $33.", ""]
    base = {tg: load(tg, "ROUND53") for tg in ("today", "today_x1.5")}
    npass = 0
    for v in VARS:
        T, R, H = load("today", v)
        Tx, Rx, _ = load("today_x1.5", v)
        ok_all, parts = True, []
        for p in PER:
            a, b = PER[p]
            sv, sb = pst(T, R, a, b), pst(base["today"][0], base["today"][1], a, b)
            xv, xb = pst(Tx, Rx, a, b), pst(base["today_x1.5"][0], base["today_x1.5"][1], a, b)
            scaled = sv["usd_mo"] * (sb["dd"] / sv["dd"]) if sv.get("dd", 0) < 0 else np.inf
            mk = (T >= np.datetime64(a)) & (T < np.datetime64(b))
            if p == "BUILD":
                ok = sv["avg"] >= sb["avg"]
            else:
                ok = sv["avg"] > sb["avg"] and scaled >= sb["usd_mo"] and xv["avg"] > xb["avg"]
            ok_all = ok_all and ok
            parts.append(f"{p}: {sv['n']} trades avg {sv['avg']:+.3f}R (round 53 exit {sb['avg']:+.3f}R) ${sv['usd_mo']:+.0f}/month "
                         f"(round 53 ${sb['usd_mo']:+.0f}; at equal drop ${scaled:+.0f}), t {sv['td']:.2f}, drop ${sv['dd']:,.0f} (round 53 "
                         f"${sb['dd']:,.0f}), median hold {np.median(H[mk]):.0f} h; x1.5 {xv['avg']:+.3f} vs {xb['avg']:+.3f} -> "
                         f"{'ok' if ok else 'no'}")
        if v.endswith("1POS") or v == "BREAKEVEN":
            npass += ok_all
        L.append(f"   {v}: {'reference' if v == 'ROUND53' else ('PASS' if ok_all else 'fail')}")
        L += [f"      {x}" for x in parts]
    L.append("")
    L.append(f"Summary: {npass} of 3 pass (HOLD-2H-1POS, HOLD-4H-1POS, BREAKEVEN are the fair versions; HOLD-2H / HOLD-4H overlap positions).")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "trade":
        with Pool(2) as p:
            for _ in p.imap_unordered(trade_one, SYMS):
                pass
    else:
        report()
