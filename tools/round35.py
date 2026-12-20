"""Round 35: storm-timed breakout order only on the side of the bigger trend.

Plan (written before any result): results/ROUND35_PLAN.md
    python tools/round35.py trade        -> results/round35/<tag>/trades_<SYM>.pkl (R28_SPX=1.5 for the spread check)
    python tools/round35.py report       -> results/round35/results.txt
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
OUT = ROOT / "results/round35"
MARKETS, GROUPS, PER, TAG = R28.MARKETS, R28.GROUPS, R28.PER, R28.TAG
STORM = ("S10", "S30", "ALL")
TREND = ("EMA", "MOM")
HOUR = np.timedelta64(1, "h")
DAY = np.timedelta64(1, "D")
NR = 20


def one_side(m, j, a, d):
    c0 = m.c[j - 1]
    U, D = c0 + 0.25 * a, c0 - 0.25 * a
    w = int(np.searchsorted(m.t, m.t[j] + 2 * HOUR)) - 1
    if w < j:
        return None
    hit = (m.h[j:w + 1] > U) if d > 0 else (m.l[j:w + 1] < D)
    if not hit.any():
        return None
    i = j + int(np.argmax(hit))
    if d > 0:
        px = max(U, m.o[i]) + m.sp[i]
        stop, tp = D - m.sp[i], px + a
    else:
        px = min(D, m.o[i])
        stop, tp = U + 2 * m.sp[i], px - a
    end = m.idx_at(m.t[i] + 24 * HOUR)
    if end <= i:
        return None
    x, fill = R31.bracket2(m, i, d, px, stop, tp, end)
    return i, R30.rvalue(m, i, x, d, px, fill, abs(px - stop)), x


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    df = pd.read_pickle(R30.OUT / f"rows_{sym}.pkl")
    S31 = pickle.load(open(R31.OUT / "scores.pkl", "rb"))["scores"][sym]
    storms = R32.storm_tables()[sym]
    T = df["T"].to_numpy().astype("datetime64[ns]")
    tj = df["tj"].to_numpy().astype("datetime64[ns]")
    J = np.searchsorted(m.t, tj)
    okj = (J < m.n) & (m.t[np.minimum(J, m.n - 1)] == tj)
    per = R30.period(T)
    score = S31["TIMING"]
    c70 = np.array([storms[2][p][0.7] if p else np.nan for p in per])
    flags = {"S10": S31["TOP"] & np.isfinite(score), "S30": score >= c70, "ALL": np.ones(len(df), bool)}
    sides = {"EMA": np.sign(df["ema50"].to_numpy(float)), "MOM": np.sign(df["ret20d"].to_numpy(float))}
    A = df["atr"].to_numpy(float)
    cache = {}

    def get(r, d):
        if (r, d) not in cache:
            cache[(r, d)] = one_side(m, int(J[r]), A[r], d) if okj[r] else None
        return cache[(r, d)]

    pos = {t: r for r, t in enumerate(T.tolist())}
    rng = np.random.default_rng(3500 + MARKETS.index(sym))
    c0 = np.datetime64(PER["CHECK"][0])
    res, rand = {}, {}
    for st in STORM:
        for tr_ in TREND:
            out, rd, busy = [], [], -1
            for r in np.flatnonzero(flags[st] & okj & (sides[tr_] != 0)):
                if J[r] <= busy:
                    continue
                d = int(sides[tr_][r])
                g = get(r, d)
                if g is None:
                    continue
                i, Rv, x = g
                out.append((T[r], m.t[i], d, Rv, m.t[x], 0.0))
                busy = x
                if TAG == "today" and st != "ALL" and T[r] >= c0:
                    vals = np.full(NR, np.nan)
                    for q in range(NR):
                        for _ in range(6):
                            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                            r2 = pos.get((np.datetime64(T[r], "ns") + off * DAY).astype("datetime64[ns]").tolist())
                            if r2 is not None:
                                g2 = get(r2, d)
                                if g2 is not None:
                                    vals[q] = g2[1]
                                    break
                    rd.append(vals)
                else:
                    rd.append(None)
            res[(st, tr_)] = out
            rand[(st, tr_)] = rd
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k[0]}/{k[1]} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def load_tag(tag):
    return {s: pickle.load(open(OUT / tag / f"trades_{s}.pkl", "rb")) for s in MARKETS if (OUT / tag / f"trades_{s}.pkl").exists()}


def report():
    pst = R28.pst
    rng = np.random.default_rng(35)
    main, x15 = load_tag("today"), load_tag("today_x1.5")
    L = ["Round 35: storm-timed breakout on the trend side only (plan: results/ROUND35_PLAN.md). Today's XM costs; 1R = the "
         "distance to the stop (~0.5 ATR); $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    L.append("   group  storm trend | 2023-24: trades  win%   avg R  $/mo    t  mkts+ random avg(beat) x1.5  ALL-hours | "
             "2025-26: trades  avg R  $/mo  x1.5  ALL-hours | gate")
    rows = []
    for g in GROUPS:
        for st_ in ("S10", "S30"):
            for tr_ in TREND:
                key = (st_, tr_)
                T, R, Sy, RD = R30.pooled(main, g, key, with_rand=True)
                st = {p: pst(T, R, *PER[p]) for p in PER}
                Tx, Rx, _, _ = R30.pooled(x15, g, key)
                xs = {p: pst(Tx, Rx, *PER[p]) for p in PER}
                Ta, Ra, _, _ = R30.pooled(main, g, ("ALL", tr_))
                al = {p: pst(Ta, Ra, *PER[p]) for p in PER}
                mk = [pst(T[Sy == s], R[Sy == s], *PER["CHECK"]) for s in GROUPS[g]]
                mk_pos = sum(1 for x in mk if x["n"] >= 3 and x["avg"] > 0)
                a, b = PER["CHECK"]
                idx = [i for i in np.flatnonzero((T >= np.datetime64(a)) & (T < np.datetime64(b))) if RD[i] is not None]
                beat = ravg = np.nan
                if len(idx) >= 3:
                    Aa = np.array([RD[i] for i in idx])
                    draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
                    beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
                C, E = st["CHECK"], st["EXAM"]
                need = {"FX": 4, "GOLD": 1, "CRYPTO": 2}[g]
                g1 = (C["n"] >= 50 and C["avg"] >= 0.05 and C["td"] >= 2.0 and mk_pos >= need and beat >= 0.95
                      and xs["CHECK"].get("avg", -1) > 0 and C["avg"] > al["CHECK"].get("avg", 9)) if C["n"] >= 3 else False
                g2 = g1 and E["n"] >= 3 and E["avg"] > 0 and E["usd_mo"] > 0 and xs["EXAM"].get("avg", -1) > 0
                rows.append((g, key, g1, g2, st))
                L.append(f"   {g:6s} {st_:4s} {tr_:4s} | {f(C, 'n', 'd'):>6s} {f(C, 'win', '.0%'):>5s} {f(C, 'avg', '+.3f'):>7s} "
                         f"{f(C, 'usd_mo', '+.0f'):>5s} {f(C, 'td', '.2f'):>5s}  {mk_pos}/{len(GROUPS[g])} {ravg:+.3f}({beat:.0%}) "
                         f"{f(xs['CHECK'], 'avg', '+.3f'):>7s} {f(al['CHECK'], 'avg', '+.3f'):>7s} | {f(E, 'n', 'd'):>6s} "
                         f"{f(E, 'avg', '+.3f'):>7s} {f(E, 'usd_mo', '+.0f'):>5s} {f(xs['EXAM'], 'avg', '+.3f'):>7s} "
                         f"{f(al['EXAM'], 'avg', '+.3f'):>7s} | {'PASS' if g2 else ('pass 2023-24' if g1 else 'fail')}")
    L.append("")
    L.append("Detail (unseen years) for the 4 best by 2023-24 average:")
    for g, key, g1, g2, st in sorted(rows, key=lambda z: -z[4]["CHECK"].get("avg", -9))[:4]:
        for p in ("CHECK", "EXAM"):
            s = st[p]
            if s.get("n", 0) >= 3:
                L.append(f"   {g} {key[0]}/{key[1]} {p}: {s['n']} trades, win {s['win']:.0%}, avg {s['avg']:+.3f}R, "
                         f"${s['usd_mo']:+.0f}/month, t {s['td']:.2f}, longest losing streak {s['streak']}, worst drop ${s['dd']:,.0f}")
    L.append("")
    L.append(f"Summary: {sum(r[2] for r in rows)} pass 2023-24, {sum(r[3] for r in rows)} pass both (of {len(rows)}).")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    cmd = sys.argv[1]
    t0 = time.time()
    if cmd == "trade":
        syms = sys.argv[2:] or MARKETS
        with Pool(min(3, len(syms))) as p:
            for _ in p.imap_unordered(trade, syms):
                pass
        print(f"trade [{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
