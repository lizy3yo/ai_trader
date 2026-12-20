"""Round 40: bounce after a panic hour (big move on >= 3x normal tick volume), fade after a panic spike.

Plan (written before any result): results/ROUND40_PLAN.md
    python tools/round40.py trade      -> results/round40/<tag>/trades_<SYM>.pkl  (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round40.py report     -> results/round40/results.txt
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
OUT = ROOT / "results/round40"
MARKETS, GROUPS, PER, TAG = R28.MARKETS, R28.GROUPS, R28.PER, R28.TAG
KS = (0.75, 1.0)
SIDES = {"BOUNCE": 1, "FADE": -1}
HOLD = np.timedelta64(24, "h")
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
NR = 20


def one(m, j, d, tdist, sdist, end):
    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
    stop, tp = px - d * sdist, px + d * tdist
    x, fill = R31.bracket2(m, j, d, px, stop, tp, end)
    return R30.rvalue(m, j, x, d, px, fill, sdist), x


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    df = pd.read_pickle(R30.OUT / f"rows_{sym}.pkl")
    H = R31.load_h(sym)
    T = df["T"].to_numpy().astype("datetime64[ns]")
    b = np.searchsorted(H["tc"], T)
    bh, bl = H["bh"][b], H["bl"][b]
    tj = df["tj"].to_numpy().astype("datetime64[ns]")
    J = np.searchsorted(m.t, tj)
    okj = (J < m.n - 1) & (m.t[np.minimum(J, m.n - 1)] == tj)
    A, r1, vr = df["atr"].to_numpy(float), df["ret1"].to_numpy(float), df["vol_ratio"].to_numpy(float)
    rng = np.random.default_rng(4000 + MARKETS.index(sym))
    c0 = np.datetime64(PER["BUILD"][0])
    c1 = np.datetime64(PER["BUILD"][1])
    res, rand = {}, {}
    for side, d in SIDES.items():
        for k in KS:
            panic = okj & (vr >= 3.0) & ((r1 <= -k) if d > 0 else (r1 >= k))
            tr, rd, busy = [], [], -1
            for r in np.flatnonzero(panic):
                j = int(J[r])
                if j <= busy:
                    continue
                px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                a = A[r]
                tdist = 0.5 * abs(r1[r]) * a
                stop = (bl[r] - 0.25 * a - m.sp[j]) if d > 0 else (bh[r] + 0.25 * a + 2 * m.sp[j])
                sdist = (px - stop) * d
                if sdist <= 0 or tdist <= 0:
                    continue
                end = m.idx_at(m.t[j] + HOLD)
                Rv, x = one(m, j, d, tdist, sdist, end)
                tr.append((T[r], m.t[j], d, Rv, m.t[x], sdist / a))
                busy = x
                if TAG == "today" and c0 <= T[r] < c1:
                    vals = np.full(NR, np.nan)
                    for q in range(NR):
                        for _ in range(6):
                            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                            tt = m.t[j] + off * DAY
                            j2 = int(np.searchsorted(m.t, tt))
                            if j2 >= m.n - 2 or abs(m.t[j2] - tt) > 2 * MIN:
                                continue
                            a2 = m.atr[m.di[j2 - 1]]
                            e2 = m.idx_at(m.t[j2] + HOLD)
                            if not np.isfinite(a2) or e2 <= j2:
                                continue
                            vals[q] = one(m, j2, d, tdist / a * a2, sdist / a * a2, e2)[0]
                            break
                    rd.append(vals)
                else:
                    rd.append(None)
            res[(side, k)], rand[(side, k)] = tr, rd
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k[0]}/{k[1]} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def load_tag(tag):
    return {s: pickle.load(open(OUT / tag / f"trades_{s}.pkl", "rb")) for s in MARKETS if (OUT / tag / f"trades_{s}.pkl").exists()}


def report():
    pst = R28.pst
    rng = np.random.default_rng(40)
    main, x15, net = load_tag("today"), load_tag("today_x1.5"), load_tag("net")
    L = ["Round 40: bounce after a panic hour / fade a panic spike (plan: results/ROUND40_PLAN.md). Today's XM costs; 1R = "
         "the distance to the stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    L.append("   group  side   k    | 2017-22: trades win%  avg R  $/mo    t  mkts+ random(beat) | 2023-24 avg   t | x1.5 17-22 / 23-24 "
             "| old 17-22 | 2025-26 trades avg  $/mo | gate")
    npass = 0
    for g in GROUPS:
        for side in SIDES:
            for k in KS:
                key = (side, k)
                T, R, S, RD = R30.pooled(main, g, key, with_rand=True)
                Tx, Rx, _, _ = R30.pooled(x15, g, key)
                Tn, Rn, _, _ = R30.pooled(net, g, key) if net else (T, R * np.nan, None, None)
                st = {p: pst(T, R, *PER[p]) for p in PER}
                xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
                mk = [pst(T[S == s], R[S == s], *PER["BUILD"]) for s in GROUPS[g]]
                mk_pos = sum(1 for x in mk if x["n"] >= 3 and x["avg"] > 0)
                idx = [i for i in range(len(RD)) if RD[i] is not None]
                beat = ravg = np.nan
                if len(idx) >= 3:
                    Aa = np.array([RD[i] for i in idx])
                    draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
                    beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
                B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
                need = {"FX": 4, "GOLD": 1, "CRYPTO": 2}[g]
                g1 = (B["n"] >= 50 and B["avg"] >= 0.10 and B["td"] >= 2.0 and mk_pos >= need and beat >= 0.95) if B["n"] >= 3 else False
                g2 = g1 and C["n"] >= 3 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
                g3 = g2 and E["n"] >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
                npass += g3
                L.append(f"   {g:6s} {side:6s} {k:<4g} | {f(B, 'n', 'd'):>6s} {f(B, 'win', '.0%'):>4s} {f(B, 'avg', '+.3f'):>6s} "
                         f"{f(B, 'usd_mo', '+.0f'):>5s} {f(B, 'td', '.2f'):>5s} {mk_pos}/{len(GROUPS[g])} {ravg:+.3f}({beat:.0%}) | "
                         f"{f(C, 'avg', '+.3f'):>7s} {f(C, 'td', '.2f'):>5s} | {f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')} | "
                         f"{f(old, 'avg', '+.3f'):>7s} | {f(E, 'n', 'd'):>4s} {f(E, 'avg', '+.3f'):>7s} {f(E, 'usd_mo', '+.0f'):>5s} | "
                         f"{'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}")
    L.append("")
    L.append(f"Summary: {npass} of 12 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "trade":
        t0 = time.time()
        with Pool(3) as p:
            for _ in p.imap_unordered(trade, MARKETS):
                pass
        print(f"trade [{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
