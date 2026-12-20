"""Round 33: fade 20-hour stretches only in hours the timing model calls calm.

Plan (written before any result): results/ROUND33_PLAN.md
    python tools/round33.py trade        -> results/round33/<tag>/trades_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round33.py report       -> results/round33/results.txt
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
OUT = ROOT / "results/round33"
MARKETS, GROUPS, PER, TAG = R28.MARKETS, R28.GROUPS, R28.PER, R28.TAG
DOLLARS = 33.0
LEVELS = {"Z2": 2.0, "Z15": 1.5}
REGIMES = ("CALM", "ALL", "STORM")
HOLD = np.timedelta64(8, "h")
MIN = np.timedelta64(1, "m")
DAY = np.timedelta64(1, "D")
NR = 20


def one(m, j, d, ratio, a, end):
    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
    tp = px + d * ratio * a
    risk = 0.5 * a
    x, fill = R31.bracket2(m, j, d, px, px - d * risk, tp, end)
    return R30.rvalue(m, j, x, d, px, fill, risk), x


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    df = pd.read_pickle(R30.OUT / f"rows_{sym}.pkl")
    storms = R32.storm_tables()[sym]
    T = df["T"].to_numpy().astype("datetime64[ns]")
    score = R32.score_at(storms, T)
    per = R30.period(T)
    c30 = np.array([storms[2][p][0.3] if p else np.nan for p in per])
    c70 = np.array([storms[2][p][0.7] if p else np.nan for p in per])
    H = R31.load_h(sym)
    b = np.searchsorted(H["tc"], T)
    sma = pd.Series(H["bc"]).rolling(20).mean().to_numpy()[b]
    z = df["bbz"].to_numpy(float)
    J = np.searchsorted(m.t, df["tj"].to_numpy().astype("datetime64[ns]"))
    okj = (J < m.n) & (m.t[np.minimum(J, m.n - 1)] == df["tj"].to_numpy().astype("datetime64[ns]"))
    A = df["atr"].to_numpy(float)
    reg = {"CALM": score < c30, "ALL": np.isfinite(score) | True, "STORM": score >= c70}
    res, rand = {}, {}
    rng = np.random.default_rng(3300 + MARKETS.index(sym))
    c0 = np.datetime64(PER["CHECK"][0])
    for rg in REGIMES:
        for lv, zz in LEVELS.items():
            tr, rd, busy = [], [], -1
            for r in np.flatnonzero(okj & reg[rg] & (np.abs(z) >= zz) & np.isfinite(sma)):
                j = int(J[r])
                if j <= busy:
                    continue
                d = -1 if z[r] > 0 else 1
                px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                dist = (sma[r] - px) * d
                if dist < 3 * m.sp[j]:
                    continue
                end = m.idx_at(m.t[j] + HOLD)
                if end <= j:
                    continue
                Rv, x = one(m, j, d, dist / A[r], A[r], end)
                tr.append((T[r], m.t[j], d, Rv, m.t[x], dist / A[r]))
                busy = x
                if TAG == "today" and T[r] >= c0 and rg == "CALM":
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
                            vals[q] = one(m, j2, d, dist / A[r], a2, e2)[0]
                            break
                    rd.append(vals)
                else:
                    rd.append(None)
            res[(rg, lv)] = tr
            rand[(rg, lv)] = rd
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k[0]}/{k[1]} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def load_tag(tag):
    out = {}
    for s in MARKETS:
        p = OUT / tag / f"trades_{s}.pkl"
        if p.exists():
            out[s] = pickle.load(open(p, "rb"))
    return out


def report():
    pst = R28.pst
    rng = np.random.default_rng(33)
    main, x15, net = load_tag("today"), load_tag("today_x1.5"), load_tag("net")
    L = ["Round 33: fade 20-hour stretches only in calm hours (plan: results/ROUND33_PLAN.md). Today's XM costs; "
         "1R = 0.5 ATR; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    L.append("A. The same fade in calm / all / storm hours: average R (trades) per period")
    for g in GROUPS:
        for lv in LEVELS:
            parts = []
            for rg in REGIMES:
                T, R, _, _ = R30.pooled(main, g, (rg, lv))
                parts.append(f"{rg} " + " ".join(f"{p} {f(pst(T, R, *PER[p]), 'avg', '+.3f')} ({pst(T, R, *PER[p]).get('n', 0)})"
                                                 for p in PER))
            L.append(f"   {g:6s} {lv:4s}: " + " | ".join(parts))
    L.append("")
    L.append("B. Candidates (CALM hours only)")
    L.append("   group  level | 2023-24: trades  win%   avg R  $/mo    t  mkts+ random avg(beat) x1.5  vs ALL | 2025-26: trades"
             "  avg R  $/mo  x1.5 | gate")
    rows = []
    for g in GROUPS:
        for lv in LEVELS:
            key = ("CALM", lv)
            T, R, Sy, RD = R30.pooled(main, g, key, with_rand=True)
            st = {p: pst(T, R, *PER[p]) for p in PER}
            Tx, Rx, _, _ = R30.pooled(x15, g, key)
            xs = {p: pst(Tx, Rx, *PER[p]) for p in PER}
            Ta, Ra, _, _ = R30.pooled(main, g, ("ALL", lv))
            allc = pst(Ta, Ra, *PER["CHECK"])
            mk = [pst(T[Sy == s], R[Sy == s], *PER["CHECK"]) for s in GROUPS[g]]
            mk_pos = sum(1 for x in mk if x["n"] >= 3 and x["avg"] > 0)
            a, b = PER["CHECK"]
            idx = [i for i in np.flatnonzero((T >= np.datetime64(a)) & (T < np.datetime64(b))) if RD[i] is not None]
            beat, ravg = np.nan, np.nan
            if len(idx) >= 3:
                Aa = np.array([RD[i] for i in idx])
                draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
                beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
            C, E = st["CHECK"], st["EXAM"]
            need = {"FX": 4, "GOLD": 1, "CRYPTO": 2}[g]
            g1 = (C["n"] >= 50 and C["avg"] >= 0.05 and C["td"] >= 2.0 and mk_pos >= need and beat >= 0.95
                  and xs["CHECK"].get("avg", -1) > 0 and C["avg"] > allc.get("avg", 9)) if C["n"] >= 3 else False
            g2 = g1 and E["n"] >= 3 and E["avg"] > 0 and E["usd_mo"] > 0 and xs["EXAM"].get("avg", -1) > 0
            rows.append((g, lv, g1, g2))
            L.append(f"   {g:6s} {lv:4s}  | {f(C, 'n', 'd'):>6s} {f(C, 'win', '.0%'):>5s} {f(C, 'avg', '+.3f'):>7s} "
                     f"{f(C, 'usd_mo', '+.0f'):>5s} {f(C, 'td', '.2f'):>5s}  {mk_pos}/{len(GROUPS[g])} {ravg:+.3f}({beat:.0%}) "
                     f"{f(xs['CHECK'], 'avg', '+.3f'):>7s} {f(allc, 'avg', '+.3f'):>7s} | {f(E, 'n', 'd'):>6s} "
                     f"{f(E, 'avg', '+.3f'):>7s} {f(E, 'usd_mo', '+.0f'):>5s} {f(xs['EXAM'], 'avg', '+.3f'):>7s} | "
                     f"{'PASS' if g2 else ('pass 2023-24' if g1 else 'fail')}")
            for p in ("CHECK", "EXAM"):
                s = st[p]
                if s.get("n", 0) >= 3:
                    L.append(f"        {p}: win {s['win']:.0%}, avg win {s['avgwin']:+.2f}R, longest losing streak {s['streak']}, "
                             f"worst drop ${s['dd']:,.0f}, months up {s['mo_up']:.0%}")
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
