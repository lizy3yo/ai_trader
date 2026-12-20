"""Round 37: the live bots' rules (Keltner 4h, Donchian 1h) on the other markets, one side at a time.

Plan (written before any result): results/ROUND37_PLAN.md. Trades from round 32 (results/round32/<tag>/sys_<SYM>.pkl).
    python tools/round37.py rand      -> results/round37/rand_<SYM>.pkl  (random-timing copies of 2017-22 trades)
    python tools/round37.py report    -> results/round37/results.txt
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
import round32 as R32  # noqa: E402

R31, R30, R29, R28 = R32.R31, R32.R30, R32.R29, R32.R28
OUT = ROOT / "results/round37"
MARKETS, PER = R28.MARKETS, R28.PER
FX = R28.FX
CANDS = [("KELTNER-4H", 1, "GOLD", ["GOLD"]), ("KELTNER-4H", 1, "FX", FX), ("KELTNER-4H", -1, "FX", FX),
         ("KELTNER-4H", -1, "GOLD", ["GOLD"]), ("DONCHIAN-1H", 1, "CRYPTO", ["BTCUSD", "ETHUSD"]),
         ("DONCHIAN-1H", 1, "FX", FX), ("DONCHIAN-1H", -1, "FX", FX), ("DONCHIAN-1H", -1, "CRYPTO", ["BTCUSD", "ETHUSD"])]
NR = 20
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")


def load(tag, sym):
    return pickle.load(open(R32.OUT / tag / f"sys_{sym}.pkl", "rb"))


def rand(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    tr = load("today", sym)
    rng = np.random.default_rng(3700 + MARKETS.index(sym))
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    out = {}
    for sysname, lst in tr.items():
        res = []
        for (T, tj, d, R, tx, ratio) in lst:
            if not (b0 <= T < b1):
                res.append(None)
                continue
            dur = np.datetime64(tx, "ns") - np.datetime64(tj, "ns")
            vals = np.full(NR, np.nan)
            for q in range(NR):
                for _ in range(6):
                    off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                    tt = np.datetime64(tj, "ns") + off * DAY
                    j = int(np.searchsorted(m.t, tt))
                    if j >= m.n - 2 or abs(m.t[j] - tt) > 2 * MIN:
                        continue
                    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                    risk = ratio * px
                    if sysname == "KELTNER-4H":
                        end = m.idx_at(m.t[j] + dur)
                        if end <= j:
                            continue
                        x, fill = R30.held(m, j, d, px, risk, end)
                    else:
                        x, fill = R31.bracket2(m, j, d, px, px - d * risk, px + d * risk * 5 / 3, m.n - 1)
                    vals[q] = R30.rvalue(m, j, x, d, px, fill, risk)
                    break
            res.append(vals)
        out[sysname] = res
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"rand_{sym}.pkl", "wb") as f:
        pickle.dump(out, f)
    print(f"{sym}: random copies in {time.time() - t0:.0f}s", flush=True)
    return sym


def pooled(tag, sysname, side, syms, with_rand=False):
    T, R, S, RD = [], [], [], []
    for s in syms:
        tr = load(tag, s)[sysname]
        rd = pickle.load(open(OUT / f"rand_{s}.pkl", "rb"))[sysname] if with_rand else [None] * len(tr)
        for x, r in zip(tr, rd):
            if x[2] == side:
                T.append(np.datetime64(x[0], "ns"))
                R.append(x[3])
                S.append(s)
                RD.append(r)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def report():
    pst = R28.pst
    rng = np.random.default_rng(37)
    L = ["Round 37: the live bots' rules on the other markets, one side at a time (plan: results/ROUND37_PLAN.md). "
         "Today's XM costs; 1R = the 3-ATR stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    L.append("   system       side  group  | 2017-22: trades win%  avg R  $/mo    t  yrs  mkts+ random(beat) | 2023-24 avg   t | "
             "x1.5 17-22 / 23-24 | 2025-26 trades avg  $/mo | gate")
    npass = 0
    for sysname, side, g, syms in CANDS:
        T, R, S, RD = pooled("today", sysname, side, syms, with_rand=True)
        Tx, Rx, _, _ = pooled("today_x1.5", sysname, side, syms)
        st = {p: pst(T, R, *PER[p]) for p in PER}
        xb, xc = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"])
        mk = [pst(T[S == s], R[S == s], *PER["BUILD"]) for s in syms]
        mk_pos = sum(1 for x in mk if x["n"] >= 3 and x["avg"] > 0)
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        beat = ravg = np.nan
        if len(idx) >= 3:
            Aa = np.array([RD[i] for i in idx])
            draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
            beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        need = len(syms) // 2 + 1
        g1 = (B["n"] >= 100 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos >= need and beat >= 0.95) \
            if B["n"] >= 3 else False
        g2 = g1 and C["n"] >= 3 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["n"] >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        L.append(f"   {sysname:12s} {'LONG' if side > 0 else 'SHORT':5s} {g:6s} | {f(B, 'n', 'd'):>6s} {f(B, 'win', '.0%'):>4s} "
                 f"{f(B, 'avg', '+.3f'):>6s} {f(B, 'usd_mo', '+.0f'):>5s} {f(B, 'td', '.2f'):>5s} {B.get('yrs_up', 0)}/{B.get('yrs', 0)} "
                 f"{mk_pos}/{len(syms)} {ravg:+.3f}({beat:.0%}) | {f(C, 'avg', '+.3f'):>7s} {f(C, 'td', '.2f'):>5s} | "
                 f"{f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')} | {f(E, 'n', 'd'):>4s} {f(E, 'avg', '+.3f'):>7s} "
                 f"{f(E, 'usd_mo', '+.0f'):>5s} | {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}")
        for s in syms:
            q = [pst(T[S == s], R[S == s], *PER[p]) for p in PER]
            L.append(f"        {s:7s}: " + " | ".join(f"{p} {f(x, 'n', 'd')} trades {f(x, 'avg', '+.3f')}R ${f(x, 'usd_mo', '+.0f')}/mo"
                                                for p, x in zip(PER, q)))
    L.append("")
    L.append(f"Summary: {npass} of {len(CANDS)} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "rand":
        t0 = time.time()
        with Pool(3) as p:
            for _ in p.imap_unordered(rand, MARKETS):
                pass
        print(f"rand done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
