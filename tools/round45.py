"""Round 45: fade the 30-minute push into the daily 4 pm London fix on the 7 FX majors.

Plan (written before any result): results/ROUND45_PLAN.md
    python tools/round45.py trade      -> results/round45/<tag>/trades_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round45.py report     -> results/round45/results.txt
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
import round31 as R31  # noqa: E402

R30, R29, R28 = R31.R30, R31.R29, R31.R28
OUT = ROOT / "results/round45"
FX, PER, TAG = R28.FX, R28.PER, R28.TAG
KS = (0.10, 0.15)
HOLDS = {"H30": 30, "H60": 60}
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
NR = 20


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    lon = (pd.DatetimeIndex(m.t).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
           .tz_convert("Europe/London").tz_localize(None))
    ok = ~lon.isna()
    lmin = np.where(ok, lon.hour * 60 + lon.minute, -1)
    lday = np.where(ok, lon.normalize().to_numpy().astype("datetime64[D]").astype(np.int64), -1)
    i_1559 = np.flatnonzero(lmin == 15 * 60 + 59)
    rng = np.random.default_rng(4500 + FX.index(sym))
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    res, rand = {}, {}
    for k in KS:
        for hn, hm in HOLDS.items():
            res[(k, hn)], rand[(k, hn)] = [], []
    for i in i_1559:
        j0 = i - 30
        if j0 < 0 or lmin[j0] != 15 * 60 + 29 or lday[j0] != lday[i]:
            continue
        j = i + 6
        if j >= m.n - 70 or lmin[j] != 16 * 60 + 5 or lday[j] != lday[i]:
            continue
        a = m.atr[m.di[i]]
        if not np.isfinite(a):
            continue
        mv = m.c[i] - m.c[j0]
        d = -1 if mv > 0 else 1
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        risk = abs(mv)
        if risk < 3 * m.sp[j]:
            continue
        for k in KS:
            if abs(mv) < k * a:
                continue
            for hn, hm in HOLDS.items():
                end = j + hm
                if m.t[end] - m.t[j] > (hm + 5) * MIN:
                    continue
                x, fill = R30.held(m, j, d, px, risk, end)
                Rv = R30.rvalue(m, j, x, d, px, fill, risk)
                res[(k, hn)].append((m.t[i], m.t[j], d, Rv, m.t[x], risk / a))
                if TAG == "today" and b0 <= m.t[i] < b1:
                    vals = np.full(NR, np.nan)
                    for q in range(NR):
                        for _ in range(6):
                            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                            tt = m.t[j] + off * DAY
                            j2 = int(np.searchsorted(m.t, tt))
                            if j2 >= m.n - 70 or abs(m.t[j2] - tt) > 2 * MIN:
                                continue
                            a2 = m.atr[m.di[j2]]
                            e2 = m.idx_at(m.t[j2] + hm * MIN)
                            if not np.isfinite(a2) or e2 <= j2:
                                continue
                            p2 = m.o[j2] + (m.sp[j2] if d > 0 else 0.0)
                            r2 = risk / a * a2
                            x2, f2 = R30.held(m, j2, d, p2, r2, e2)
                            vals[q] = R30.rvalue(m, j2, x2, d, p2, f2, r2)
                            break
                    rand[(k, hn)].append(vals)
                else:
                    rand[(k, hn)].append(None)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k[0]}/{k[1]} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def report():
    pst = R28.pst
    rng = np.random.default_rng(45)
    D = {t: {s: pickle.load(open(OUT / t / f"trades_{s}.pkl", "rb")) for s in FX if (OUT / t / f"trades_{s}.pkl").exists()}
         for t in ("today", "today_x1.5", "net")}
    L = ["Round 45: fade the push into the 4 pm London fix (plan: results/ROUND45_PLAN.md). Today's XM costs; 1R = the "
         "pre-fix move; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    def pooled(tag, key, wr=False):
        T, R, S, RD = [], [], [], []
        for s, v in D[tag].items():
            T += [np.datetime64(x[0], "ns") for x in v["res"][key]]
            R += [x[3] for x in v["res"][key]]
            S += [s] * len(v["res"][key])
            RD += v["rand"][key] if wr else [None] * len(v["res"][key])
        T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
        o = np.argsort(T, kind="stable")
        return T[o], R[o], np.array(S)[o], [RD[i] for i in o]

    npass = 0
    for k in KS:
        for hn in HOLDS:
            key = (k, hn)
            T, R, S, RD = pooled("today", key, True)
            Tx, Rx, _, _ = pooled("today_x1.5", key)
            Tn, Rn, _, _ = pooled("net", key) if D["net"] else (T, R * np.nan, None, None)
            st = {p: pst(T, R, *PER[p]) for p in PER}
            xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
            mk_pos = sum(1 for s in FX if pst(T[S == s], R[S == s], *PER["BUILD"]).get("avg", -1) > 0)
            idx = [i for i in range(len(RD)) if RD[i] is not None]
            Aa = np.array([RD[i] for i in idx])
            draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
            beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
            B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
            g1 = B["n"] >= 100 and B["avg"] >= 0.05 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos >= 4 and beat >= 0.95
            g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
            g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
            npass += g3
            L.append(f"   k {k:.2f} {hn}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; markets up "
                     f"{mk_pos}/7; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}"
                     f"; old spreads 2017-22 {f(old, 'avg', '+.3f')}")
            for p in PER:
                s = st[p]
                L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                         f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}")
    L.append("")
    L.append(f"Summary: {npass} of 4 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "trade":
        t0 = time.time()
        with Pool(3) as p:
            for _ in p.imap_unordered(trade, FX):
                pass
        print(f"trade [{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
