"""Round 59: crypto catch-up trade - one coin's second-leg signal buys the other coin if it has not broken out yet.

Plan (written before any result): results/ROUND59_PLAN.md
    python tools/round59.py trade      -> results/round59/<tag>/cu.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round59.py report     -> results/round59/results.txt
"""
from __future__ import annotations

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

R32, R30, R29, R28 = R52.R32, R52.R30, R52.R29, R52.R28
OUT = ROOT / "results/round59"
PER, TAG = R28.PER, R28.TAG
PAIRS = [("BTCUSD", "ETHUSD"), ("ETHUSD", "BTCUSD")]
TFS = (30, 120)
NR = R52.NR


def kel(m, minutes):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    mid = pd.Series(bc).ewm(span=24, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 24)
    return last, bc, tc, mid, a


def leader_signals(m, minutes):
    """(signal close time, leader base exit time) for each second-leg signal."""
    last, bc, tc, mid, a = kel(m, minutes)
    up = mid + 2 * a
    cu = np.r_[False, (bc[1:] > up[1:]) & (bc[:-1] <= up[:-1])]
    cu[:100] = False
    out, busy = [], -1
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
                if last[k] + 1 < bx:
                    out.append((tc[k], m.t[bx]))
                break
    return out


def catch_up(lead, lag, minutes):
    sig = leader_signals(lead, minutes)
    last, bc, tc, mid, a = kel(lag, minutes)
    out = []
    busy_t = np.datetime64("1970-01-01", "ns")
    for (ts, tx) in sig:
        q = int(np.searchsorted(tc, ts, side="right")) - 1          # lagging coin's last bar closed at or before the signal
        if q < 100 or tc[q] < ts - np.timedelta64(minutes, "m"):
            continue
        if bc[q] >= mid[q] + 2 * a[q]:                               # lagging coin already broke out -> no trade
            continue
        j2 = int(np.searchsorted(lag.t, ts))
        if j2 >= lag.n - 2 or lag.t[j2] - ts > np.timedelta64(5, "m") or lag.t[j2] <= busy_t:
            continue
        e2 = lag.idx_at(tx)
        if e2 <= j2:
            continue
        p2 = lag.o[j2] + lag.sp[j2]
        r2 = 3 * a[q]
        x, fill = R30.held(lag, j2, 1, p2, r2, e2)
        busy_t = lag.t[x]
        out.append((ts, lag.t[j2], 1, R30.rvalue(lag, j2, x, 1, p2, fill, r2), lag.t[x], r2 / p2))
    return out


def trade():
    t0 = time.time()
    mk = {s: R29.Mkt(s) for s in ("BTCUSD", "ETHUSD")}
    res, rand = {}, {}
    for n, (ld, lg) in enumerate(PAIRS):
        rng = np.random.default_rng(5900 + n)
        for mins in TFS:
            tr = catch_up(mk[ld], mk[lg], mins)
            res[(ld, mins)], rand[(ld, mins)] = tr, R52.rand_copies(mk[lg], tr, rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / "cu.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"[{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k} {len(v)}" for k, v in res.items()), flush=True)


def report():
    pst = R28.pst
    rng = np.random.default_rng(59)
    D = {t: pickle.load(open(OUT / t / "cu.pkl", "rb")) for t in ("today", "today_x1.5", "net")}
    L = ["Round 59: crypto catch-up trade (plan: results/ROUND59_PLAN.md). Today's XM costs; 1R = the 3-ATR stop on the "
         "lagging coin; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    def arr(tag, key):
        tr = D[tag]["res"][key]
        T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
        R = np.array([x[3] for x in tr], float)
        return T, R

    npass, nc = 0, 0
    for ld, lg in PAIRS:
        for mins in TFS:
            nc += 1
            key = (ld, mins)
            T, R = arr("today", key)
            RD = D["today"]["rand"][key]
            Tx, Rx = arr("today_x1.5", key)
            Tn, Rn = arr("net", key)
            st = {p: pst(T, R, *PER[p]) for p in PER}
            xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
            idx = [i for i in range(len(RD)) if RD[i] is not None]
            beat = ravg = np.nan
            if len(idx) >= 3:
                Aa = np.array([RD[i] for i in idx])
                draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
                beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
            B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
            g1 = B.get("n", 0) >= 50 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and beat >= 0.95
            g2 = g1 and C.get("n", 0) >= 3 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
            g3 = g2 and E.get("n", 0) >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
            npass += g3
            gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
            L.append(f"   {ld[:3]} leads -> buy {lg[:3]}, {mins}-minute: {gate}; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 "
                     f"{f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}")
            for p in PER:
                s = st[p]
                L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                         f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                         f"worst drop ${s.get('dd', 0):,.0f}")
    L.append("")
    L.append(f"Summary: {npass} of {nc} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    trade() if sys.argv[1] == "trade" else report()
