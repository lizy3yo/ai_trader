"""Round 58: buy 30-minute dips while the live 4-hour crypto Keltner trade is open.

Plan (written before any result): results/ROUND58_PLAN.md
    python tools/round58.py trade      -> results/round58/<tag>/dip_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round58.py report     -> results/round58/results.txt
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
OUT = ROOT / "results/round58"
PER, TAG = R28.PER, R28.TAG
SYMS = ["BTCUSD", "ETHUSD"]
CANDS = [("DIP-HOLD", 0.0, False), ("DIP-BOUNCE", 0.0, True), ("DEEP-DIP-BOUNCE", 1.0, True)]
NR = R52.NR


def base_trades(m):
    last, bh, bl, bc, tc = R47.bars_min(m, 240)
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
        out.append((j, bx))
    return out


def dips(m, base, depth, bounce):
    last, bh, bl, bc, tc = R47.bars_min(m, 30)
    mid = pd.Series(bc).ewm(span=24, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 24)
    lo = mid - depth * a
    cross = np.r_[False, (bc[1:] < lo[1:]) & (bc[:-1] >= lo[:-1])]
    push = bc >= mid + 2 * a
    out = []
    for (j0, bx) in base:
        k0 = int(np.searchsorted(last, j0))          # first 30-minute bar that ends at or after the base entry
        k1 = int(np.searchsorted(last, bx))          # bars must close before the base exit
        busy = -1
        for k in range(max(k0, 100), k1):
            if not cross[k] or last[k] < j0:
                continue
            j2 = last[k] + 1
            if j2 >= bx or j2 <= busy:
                continue
            e2 = bx
            if bounce:
                pq = np.flatnonzero(push[k + 1:k1])
                if len(pq):
                    e2 = min(bx, last[k + 1 + pq[0]] + 1)
            p2 = m.o[j2] + m.sp[j2]
            r2 = 3 * a[k]
            x, fill = R30.held(m, j2, 1, p2, r2, e2)
            busy = x
            out.append((tc[k], m.t[j2], 1, R30.rvalue(m, j2, x, 1, p2, fill, r2), m.t[x], r2 / p2))
    return out


def trade_one(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    rng = np.random.default_rng(5800 + SYMS.index(sym))
    base = base_trades(m)
    res, rand = {}, {}
    for name, depth, bounce in CANDS:
        tr = dips(m, base, depth, bounce)
        res[name], rand[name] = tr, R52.rand_copies(m, tr, rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"dip_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: base {len(base)}; " + ", ".join(f"{k} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def pooled(tag, name, wr=False):
    T, R, S, RD = [], [], [], []
    for s in SYMS:
        D = pickle.load(open(OUT / tag / f"dip_{s}.pkl", "rb"))
        tr = D["res"][name]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        RD += D["rand"][name] if wr else [None] * len(tr)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def monthly(T, R):
    s = pd.Series(R, index=pd.DatetimeIndex(T))
    months = pd.period_range("2017-01", "2026-11", freq="M")
    return s.groupby(s.index.to_period("M")).sum().reindex(months, fill_value=0.0)


def refs():
    k46 = pickle.load(open(ROOT / "results/round46/today/trades.pkl", "rb"))
    out = {}
    T, R = [], []
    for s in SYMS:
        T += [np.datetime64(x[0], "ns") for x in k46[s]["res"][4]]
        R += [x[3] for x in k46[s]["res"][4]]
    out["4h Keltner"] = monthly(np.array(T, "datetime64[ns]"), np.array(R, float))
    T, R = [], []
    for s in SYMS:
        tr = pickle.load(open(ROOT / f"results/round53/today/sl_{s}.pkl", "rb"))["res"]["SECOND-30M"]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
    out["30m second leg"] = monthly(np.array(T, "datetime64[ns]"), np.array(R, float))
    return out


def report():
    pst = R28.pst
    rng = np.random.default_rng(58)
    REF = refs()
    L = ["Round 58: buy 30-minute dips while the 4-hour crypto Keltner trade is open (plan: results/ROUND58_PLAN.md). Today's XM "
         "costs; 1R = the 3-ATR (30-minute) stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass = 0
    for name, _, _ in CANDS:
        T, R, S, RD = pooled("today", name, True)
        Tx, Rx, _, _ = pooled("today_x1.5", name)
        Tn, Rn, _, _ = pooled("net", name)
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
        mt = monthly(T, R)
        cs = []
        for rn, rv in REF.items():
            c = [np.corrcoef(mt[(mt.index >= pd.Period(a, "M")) & (mt.index < pd.Period(z, "M"))],
                             rv[(rv.index >= pd.Period(a, "M")) & (rv.index < pd.Period(z, "M"))])[0, 1] for a, z in PER.values()]
            cs.append(f"{rn} {c[0]:.2f} / {c[1]:.2f} / {c[2]:.2f}")
        gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
        L.append(f"   {name}: {gate}; coins up {mk_pos}/2; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / "
                 f"{f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}; monthly corr: " + "; ".join(cs))
        for p in PER:
            s = st[p]
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}")
        for s in SYMS:
            q = [pst(T[S == s], R[S == s], *PER[p]) for p in PER]
            L.append(f"          {s}: " + " | ".join(f"{p} {f(x, 'n', 'd')} tr {f(x, 'avg', '+.3f')}R ${f(x, 'usd_mo', '+.0f')}/mo"
                                                for p, x in zip(PER, q)))
    L.append("")
    L.append(f"Summary: {npass} of {len(CANDS)} pass.")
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
