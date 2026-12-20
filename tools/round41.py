"""Round 41: turn of the month (long) on gold and crypto.

Plan (written before any result): results/ROUND41_PLAN.md
    python tools/round41.py trade      -> results/round41/<tag>/trades_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round41.py report     -> results/round41/results.txt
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
import round31 as R31  # noqa: E402

R30, R29, R28 = R31.R30, R31.R29, R31.R28
OUT = ROOT / "results/round41"
PER, TAG = R28.PER, R28.TAG
SYMS = ("GOLD", "BTCUSD", "ETHUSD")
GROUPS = {"GOLD": ["GOLD"], "CRYPTO": ["BTCUSD", "ETHUSD"]}
WIN = {"TOM5": (2, 3), "TOM3": (1, 2)}          # (days before month end, days into the new month)
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
NR = 20


def hold(m, j, x):
    px = m.o[j] + m.sp[j]
    return (m.o[x] - px + m.swap(j, x, 1, px))


def trade():
    out = {}
    for sym in SYMS:
        m = R29.Mkt(sym)
        R29._V.pop(sym, None)
        D = m.D.astype("datetime64[D]")
        mon = D.astype("datetime64[M]")
        rng = np.random.default_rng(4100 + SYMS.index(sym))
        res, rand = {}, {}
        for w, (nb, na) in WIN.items():
            tr, rd = [], []
            months = np.unique(mon)
            for M in months[1:-1]:
                idx_old = np.flatnonzero(mon == M - 1)
                idx_new = np.flatnonzero(mon == M)
                if len(idx_old) < nb or len(idx_new) < na + 1:
                    continue
                k0, k1 = idx_old[-nb], idx_new[na]                 # start of entry day, start of the day after exit
                j, x = m.cut[k0], m.cut[k1]
                a = m.atr[k0]
                if not np.isfinite(a) or x >= m.n:
                    continue
                Rv = hold(m, j, x) / a
                T = m.t[j]
                tr.append((T, T, 1, Rv, m.t[x], 0.0))
                if TAG == "today" and np.datetime64(PER["BUILD"][0]) <= T < np.datetime64(PER["BUILD"][1]):
                    dur = m.t[x] - m.t[j]
                    vals = np.full(NR, np.nan)
                    for q in range(NR):
                        for _ in range(6):
                            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                            tt = m.t[j] + off * DAY
                            j2 = int(np.searchsorted(m.t, tt))
                            if j2 >= m.n - 2 or abs(m.t[j2] - tt) > 2 * MIN:
                                continue
                            x2 = int(np.searchsorted(m.t, m.t[j2] + dur))
                            a2 = m.atr[m.di[j2]]
                            if x2 >= m.n or not np.isfinite(a2):
                                continue
                            vals[q] = hold(m, j2, x2) / a2
                            break
                    rd.append(vals)
                else:
                    rd.append(None)
            res[w], rand[w] = tr, rd
        out[sym] = {"res": res, "rand": rand}
        print(f"{sym} [{TAG}]: " + ", ".join(f"{k} {len(v)}" for k, v in res.items()), flush=True)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / "trades.pkl", "wb") as f:
        pickle.dump(out, f)


def pooled(data, g, w, with_rand=False):
    T, R, S, RD = [], [], [], []
    for s in GROUPS[g]:
        tr = data[s]["res"][w]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        RD += data[s]["rand"][w] if with_rand else [None] * len(tr)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def report():
    pst = R28.pst
    rng = np.random.default_rng(41)
    D = {t: pickle.load(open(OUT / t / "trades.pkl", "rb")) for t in ("today", "today_x1.5", "net") if (OUT / t / "trades.pkl").exists()}
    L = ["Round 41: turn of the month, long gold / crypto (plan: results/ROUND41_PLAN.md). Today's XM costs; 1R = one daily "
         "ATR at entry; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass = 0
    for g in GROUPS:
        for w in WIN:
            T, R, S, RD = pooled(D["today"], g, w, True)
            Tx, Rx, _, _ = pooled(D["today_x1.5"], g, w)
            Tn, Rn, _, _ = pooled(D["net"], g, w) if "net" in D else (T, R * np.nan, None, None)
            st = {p: pst(T, R, *PER[p]) for p in PER}
            xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
            mk_pos = sum(1 for s in GROUPS[g] if pst(T[S == s], R[S == s], *PER["BUILD"]).get("avg", -1) > 0)
            idx = [i for i in range(len(RD)) if RD[i] is not None]
            Aa = np.array([RD[i] for i in idx])
            draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
            beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
            B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
            g1 = B["n"] >= 50 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos == len(GROUPS[g]) and beat >= 0.95
            g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
            g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
            npass += g3
            L.append(f"   {g:6s} {w}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; random copies "
                     f"{ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}; old spreads 2017-22 "
                     f"{f(old, 'avg', '+.3f')}")
            for p in PER:
                s = st[p]
                L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                         f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                         f"worst drop ${s.get('dd', 0):,.0f}")
    L.append("")
    L.append(f"Summary: {npass} of 4 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    trade() if sys.argv[1] == "trade" else report()
