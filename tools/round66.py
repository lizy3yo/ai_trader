"""Round 66: crypto second leg with a tight 0.75-ATR stop (5R target or run to the base exit), 30m / 2h.

Plan (written before any result): results/ROUND66_PLAN.md
    python tools/round66.py trade      -> results/round66/<tag>/t_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round66.py report     -> results/round66/results.txt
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

R32, R31, R30, R29, R28 = R52.R32, R52.R31, R52.R30, R52.R29, R52.R28
OUT = ROOT / "results/round66"
PER, TAG = R28.PER, R28.TAG
SYMS = ["BTCUSD", "ETHUSD"]
CANDS = [("TIGHT-30M-5R", 30, 5.0), ("TIGHT-30M-RUN", 30, None), ("TIGHT-2H-5R", 120, 5.0), ("TIGHT-2H-RUN", 120, None)]
STOPK = 0.75
NR = R52.NR
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")


def sim(m, j, px, risk, tgt, end):
    if tgt is None:
        return R30.held(m, j, 1, px, risk, end)
    return R31.bracket2(m, j, 1, px, px - risk, px + tgt * risk, end)


def leg(m, minutes, tgt):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    mid = pd.Series(bc).ewm(span=24, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 24)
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
                j2 = last[k] + 1
                if j2 >= end:
                    break
                p2 = m.o[j2] + m.sp[j2]
                r2 = STOPK * a[k]
                x, fill = sim(m, j2, p2, r2, tgt, min(end, bx))
                out.append((tc[k], m.t[j2], 1, R30.rvalue(m, j2, x, 1, p2, fill, r2), m.t[x], r2 / p2, m.t[min(end, bx)]))
                break
    return out


def rand_copies(m, tr, tgt, rng):
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    rd = []
    for (T, tj, d, R, tx, ratio, tend) in tr:
        if TAG != "today" or not (b0 <= T < b1):
            rd.append(None)
            continue
        dur = np.datetime64(tend, "ns") - np.datetime64(tj, "ns")       # same time limit as the real trade's base exit
        vals = np.full(NR, np.nan)
        for q in range(NR):
            for _ in range(6):
                off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                tt = np.datetime64(tj, "ns") + off * DAY
                jj = int(np.searchsorted(m.t, tt))
                if jj >= m.n - 2 or abs(m.t[jj] - tt) > 2 * MIN:
                    continue
                e = m.idx_at(m.t[jj] + dur)
                if e <= jj:
                    continue
                p = m.o[jj] + m.sp[jj]
                x, fill = sim(m, jj, p, ratio * p, tgt, e)
                vals[q] = R30.rvalue(m, jj, x, 1, p, fill, ratio * p)
                break
        rd.append(vals)
    return rd


def trade_one(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    rng = np.random.default_rng(6600 + SYMS.index(sym))
    res, rand = {}, {}
    for name, mins, tgt in CANDS:
        tr = leg(m, mins, tgt)
        res[name], rand[name] = tr, rand_copies(m, tr, tgt, rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"t_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def pooled(tag, name, wr=False):
    T, R, S, RD, RT = [], [], [], [], []
    for s in SYMS:
        D = pickle.load(open(OUT / tag / f"t_{s}.pkl", "rb"))
        tr = D["res"][name]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        RT += [x[5] for x in tr]
        RD += D["rand"][name] if wr else [None] * len(tr)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o], np.array(RT)[o]


def report():
    pst = R28.pst
    rng = np.random.default_rng(66)
    hz = {s: pickle.load(open(ROOT / f"results/round31/hourly_{s}.pkl", "rb")) for s in SYMS}
    L = ["Round 66: crypto second leg with a tight 0.75-ATR stop (plan: results/ROUND66_PLAN.md). Today's XM costs; 1R = the tight "
         "stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass = 0
    for name, _, _ in CANDS:
        T, R, S, RD, RT = pooled("today", name, True)
        Tx, Rx, _, _, _ = pooled("today_x1.5", name)
        Tn, Rn, _, _, _ = pooled("net", name)
        st = {p: pst(T, R, *PER[p]) for p in PER}
        xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
        mk_pos = sum(1 for s in SYMS if pst(T[S == s], R[S == s], *PER["BUILD"]).get("avg", -1) > 0)
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        Aa = np.array([RD[i] for i in idx])
        draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
        beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = B["n"] >= 50 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos == 2 and beat >= 0.95
        g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        # lot check (2025-26): 0.01 lot risk = 0.01 x stop share x price
        lots = []
        for s in SYMS:
            tc, bc = np.asarray(hz[s]["tc"]), np.asarray(hz[s]["bc"])
            sel = (S == s) & (T >= np.datetime64("2025-01-01"))
            k = np.searchsorted(tc, T[sel]) - 1
            rk = 0.01 * RT[sel] * bc[np.maximum(k, 0)]
            lots.append(f"{s[:3]} 0.01 lot risks ~${np.median(rk):.2f} (max ${rk.max():.2f})" if len(rk) else f"{s[:3]} -")
        gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
        L.append(f"   {name}: {gate}; coins up {mk_pos}/2; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / "
                 f"{f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}; " + "; ".join(lots))
        for p in PER:
            s = st[p]
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}")
    L.append("")
    L.append(f"Summary: {npass} of {len(CANDS)} pass.")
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
