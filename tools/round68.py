"""Round 68: "night scalper" - fade 15-minute Bollinger extremes in the quiet New York evening, FX majors.

Plan (written before any result): results/ROUND68_PLAN.md
    python tools/round68.py trade      -> results/round68/<tag>/ns_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round68.py report     -> results/round68/results.txt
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
OUT = ROOT / "results/round68"
PER, TAG, FX = R28.PER, R28.TAG, R28.FX
KS = (2.0, 2.5)
NR = 20
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")


def night(m, k):
    last, bh, bl, bc, tc = R47.bars_min(m, 15)
    avg = pd.Series(bc).rolling(20).mean().to_numpy()
    sd = pd.Series(bc).rolling(20).std(ddof=0).to_numpy()
    a = R32.atr_bars(bh, bl, bc, 14)
    ti = pd.DatetimeIndex(tc)
    mins = ti.hour * 60 + ti.minute
    dow = ti.dayofweek                                   # Monday = 0
    win = (mins >= 18 * 60 + 15) & (mins <= 23 * 60) & (dow <= 3)
    out, busy = [], -1
    for i in np.flatnonzero(win):
        if i < 50 or not np.isfinite(sd[i]):
            continue
        d = 1 if bc[i] < avg[i] - k * sd[i] else (-1 if bc[i] > avg[i] + k * sd[i] else 0)
        if d == 0:
            continue
        j = last[i] + 1
        if j >= m.n - 2 or j <= busy:
            continue
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        tp = avg[i]
        if (tp - px) * d <= 0:
            continue
        risk = 2 * a[i]
        day = pd.Timestamp(tc[i]).normalize() + pd.Timedelta(days=1, hours=1)
        end = m.idx_at(np.datetime64(day))
        if end <= j:
            continue
        x, fill = R31.bracket2(m, j, d, px, px - d * risk, tp, end)
        busy = x
        out.append((tc[i], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, risk), m.t[x], risk / px, abs(tp - px) / risk,
                    m.t[end] - m.t[j]))
    return out


def rand_copies(m, tr, rng):
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    rd = []
    for (T, tj, d, R, tx, ratio, tmult, dur) in tr:
        if TAG != "today" or not (b0 <= T < b1):
            rd.append(None)
            continue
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
                p = m.o[jj] + (m.sp[jj] if d > 0 else 0.0)
                r = ratio * p
                x, fill = R31.bracket2(m, jj, d, p, p - d * r, p + d * tmult * r, e)
                vals[q] = R30.rvalue(m, jj, x, d, p, fill, r)
                break
        rd.append(vals)
    return rd


def trade_one(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    rng = np.random.default_rng(6800 + FX.index(sym))
    res, rand = {}, {}
    for k in KS:
        tr = night(m, k)
        res[k], rand[k] = tr, rand_copies(m, tr, rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"ns_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"k {k}: {len(v)}" for k, v in res.items()), flush=True)
    return sym


def pooled(tag, k, wr=False):
    T, R, S, RD = [], [], [], []
    for s in FX:
        D = pickle.load(open(OUT / tag / f"ns_{s}.pkl", "rb"))
        tr = D["res"][k]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        RD += D["rand"][k] if wr else [None] * len(tr)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def report():
    pst = R28.pst
    rng = np.random.default_rng(68)
    L = ["Round 68: night scalper on the FX majors (plan: results/ROUND68_PLAN.md). Today's XM costs; 1R = the 2-ATR stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass = 0
    for k in KS:
        T, R, S, RD = pooled("today", k, True)
        Tx, Rx, _, _ = pooled("today_x1.5", k)
        Tn, Rn, _, _ = pooled("net", k)
        st = {p: pst(T, R, *PER[p]) for p in PER}
        xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
        mk_pos = sum(1 for s in FX if pst(T[S == s], R[S == s], *PER["BUILD"]).get("avg", -1) > 0)
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        Aa = np.array([RD[i] for i in idx])
        draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
        beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = B["n"] >= 100 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos > 3 and beat >= 0.95
        g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
        L.append(f"   Bollinger k={k}: {gate}; pairs up {mk_pos}/7; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / "
                 f"{f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}")
        for p in PER:
            s = st[p]
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}")
        for s in FX:
            q = [pst(T[S == s], R[S == s], *PER[p]) for p in PER]
            L.append(f"          {s}: " + " | ".join(f"{p} {f(x, 'n', 'd')} tr {f(x, 'avg', '+.3f')}R ${f(x, 'usd_mo', '+.0f')}/mo"
                                                for p, x in zip(PER, q)))
    L.append("")
    L.append(f"Summary: {npass} of {len(KS)} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "trade":
        with Pool(3) as p:
            for _ in p.imap_unordered(trade_one, FX):
                pass
    else:
        report()
