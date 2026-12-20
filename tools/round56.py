"""Round 56: the crypto second leg with other base breakouts (Donchian 20, Bollinger 24/2, 12-bar momentum), 30m / 2h.

Plan (written before any result): results/ROUND56_PLAN.md
    python tools/round56.py trade      -> results/round56/<tag>/sl_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round56.py report     -> results/round56/results.txt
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
OUT = ROOT / "results/round56"
PER, TAG = R28.PER, R28.TAG
SYMS = ["BTCUSD", "ETHUSD"]
BASES = ("DONCHIAN", "BOLLINGER", "MOMENTUM")
TFS = (30, 120)
NR = R52.NR


def signal(base, bh, bc, mid, a):
    if base == "DONCHIAN":
        hh = pd.Series(bh).rolling(20).max().shift(1).to_numpy()
        s = (bc > hh) & (bc > mid)
    elif base == "BOLLINGER":
        sd = pd.Series(bc).rolling(24).std(ddof=0).to_numpy()
        avg = pd.Series(bc).rolling(24).mean().to_numpy()
        s = bc > avg + 2 * sd
    else:
        prev = np.r_[np.full(12, np.nan), bc[:-12]]
        s = bc >= prev + 3 * a
    s = np.nan_to_num(s.astype(float)) > 0
    cu = np.r_[False, s[1:] & ~s[:-1]]
    cu[:100] = False
    return cu


def leg(m, base, minutes):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    mid = pd.Series(bc).ewm(span=24, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 24)
    cu = signal(base, bh, bc, mid, a)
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
                r2 = 3 * a[k]
                x, fill = R30.held(m, j2, 1, p2, r2, min(end, bx))
                out.append((tc[k], m.t[j2], 1, R30.rvalue(m, j2, x, 1, p2, fill, r2), m.t[x], r2 / p2))
                break
    return out


def trade_one(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    rng = np.random.default_rng(5600 + SYMS.index(sym))
    res, rand = {}, {}
    for b in BASES:
        for mins in TFS:
            tr = leg(m, b, mins)
            res[(b, mins)], rand[(b, mins)] = tr, R52.rand_copies(m, tr, rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"sl_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def pooled(tag, key, wr=False):
    T, R, S, RD = [], [], [], []
    for s in SYMS:
        D = pickle.load(open(OUT / tag / f"sl_{s}.pkl", "rb"))
        tr = D["res"][key]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        RD += D["rand"][key] if wr else [None] * len(tr)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def monthly(T, R):
    s = pd.Series(R, index=pd.DatetimeIndex(T))
    months = pd.period_range("2017-01", "2026-11", freq="M")
    return s.groupby(s.index.to_period("M")).sum().reindex(months, fill_value=0.0)


def keltner_ref(mins):
    T, R = [], []
    for s in SYMS:
        if mins == 30:
            tr = pickle.load(open(ROOT / f"results/round53/today/sl_{s}.pkl", "rb"))["res"]["SECOND-30M"]
        else:
            tr = pickle.load(open(ROOT / "results/round51/today/trades.pkl", "rb"))[s]["res"][2]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
    return monthly(np.array(T, "datetime64[ns]"), np.array(R, float))


def report():
    pst = R28.pst
    rng = np.random.default_rng(56)
    L = ["Round 56: the crypto second leg with other base breakouts (plan: results/ROUND56_PLAN.md). Today's XM costs; "
         "1R = the leg's 3-ATR stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass, nc = 0, 0
    for b in BASES:
        for mins in TFS:
            nc += 1
            key = (b, mins)
            T, R, S, RD = pooled("today", key, True)
            Tx, Rx, _, _ = pooled("today_x1.5", key)
            Tn, Rn, _, _ = pooled("net", key)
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
            mt, kr = monthly(T, R), keltner_ref(mins)
            cor = [np.corrcoef(mt[(mt.index >= pd.Period(a, "M")) & (mt.index < pd.Period(z, "M"))],
                               kr[(kr.index >= pd.Period(a, "M")) & (kr.index < pd.Period(z, "M"))])[0, 1] for a, z in PER.values()]
            gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
            L.append(f"   {b} {mins}-minute: {gate}; coins up {mk_pos}/2; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 "
                     f"{f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}; monthly corr with "
                     f"the Keltner second leg {cor[0]:.2f} / {cor[1]:.2f} / {cor[2]:.2f}")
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
    if sys.argv[1] == "trade":
        t0 = time.time()
        with Pool(2) as p:
            for _ in p.imap_unordered(trade_one, SYMS):
                pass
        print(f"[{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
