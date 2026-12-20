"""Round 42: opening-range breakout at the UTC day open (00:00 UTC) on gold, FX majors and crypto.

Plan (written before any result): results/ROUND42_PLAN.md
    python tools/round42.py trade      -> results/round42/<tag>/trades_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round42.py report     -> results/round42/results.txt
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
OUT = ROOT / "results/round42"
MARKETS, GROUPS, PER, TAG = R28.MARKETS, R28.GROUPS, R28.PER, R28.TAG
WS = (60, 120)
EXITS = ("EOD", "2R")
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
NR = 20


def run_one(m, i, d, px, stop, tp, end, ex):
    risk = abs(px - stop)
    if ex == "EOD":
        x, fill = R30.held(m, i, d, px, risk, end)
    else:
        x, fill = R31.bracket2(m, i, d, px, stop, tp, end)
    return R30.rvalue(m, i, x, d, px, fill, risk), x


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    utc = (pd.DatetimeIndex(m.t).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
           .tz_convert("UTC").tz_localize(None).to_numpy())
    good = ~np.isnat(utc)
    uday = np.where(good, utc.astype("datetime64[D]"), np.datetime64("NaT"))
    umin = np.where(good, (utc - uday) / MIN, -1).astype(np.int64)
    key = uday.astype("datetime64[D]").astype(np.int64)
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[cut[1:], m.n] - 1
    rng = np.random.default_rng(4200 + MARKETS.index(sym))
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    res, rand = {(w, ex): [] for w in WS for ex in EXITS}, {(w, ex): [] for w in WS for ex in EXITS}
    for c, e in zip(cut, ends):
        if not good[c] or umin[c] > 5 or e - c < 600:
            continue
        a = m.atr[m.di[c]]
        if not np.isfinite(a):
            continue
        for w in WS:
            orr = np.flatnonzero(umin[c:e + 1] < w)
            if len(orr) < 0.8 * w:
                continue
            k = c + orr[-1] + 1
            H, L = m.h[c:k].max(), m.l[c:k].min()
            if k >= e:
                continue
            up, dn = m.h[k:e + 1] > H, m.l[k:e + 1] < L
            ku = int(np.argmax(up)) if up.any() else 10 ** 9
            kd = int(np.argmax(dn)) if dn.any() else 10 ** 9
            if ku == kd:
                continue
            if ku < kd:
                i, d = k + ku, 1
                px = max(H, m.o[i]) + m.sp[i]
                stop, tp = L - m.sp[i], px + 2 * (H - L)
            else:
                i, d = k + kd, -1
                px = min(L, m.o[i])
                stop, tp = H + 2 * m.sp[i], px - 2 * (H - L)
            if abs(px - stop) < 3 * m.sp[i] or i >= e:
                continue
            for ex in EXITS:
                Rv, x = run_one(m, i, d, px, stop, tp, e, ex)
                res[(w, ex)].append((m.t[c], m.t[i], d, Rv, m.t[x], abs(px - stop) / a))
                if TAG == "today" and b0 <= m.t[c] < b1:
                    vals = np.full(NR, np.nan)
                    dur = m.t[x] - m.t[i] if ex == "EOD" else m.t[e] - m.t[i]
                    for q in range(NR):
                        for _ in range(6):
                            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                            tt = m.t[i] + off * DAY
                            j2 = int(np.searchsorted(m.t, tt))
                            if j2 >= m.n - 2 or abs(m.t[j2] - tt) > 2 * MIN:
                                continue
                            a2 = m.atr[m.di[j2]]
                            e2 = m.idx_at(m.t[j2] + max(dur, MIN))
                            if not np.isfinite(a2) or e2 <= j2:
                                continue
                            p2 = m.o[j2] + (m.sp[j2] if d > 0 else 0.0)
                            s2 = p2 - d * abs(px - stop) / a * a2
                            t2 = p2 + d * abs(tp - px) / a * a2
                            vals[q] = run_one(m, j2, d, p2, s2, t2, e2, ex)[0]
                            break
                    rand[(w, ex)].append(vals)
                else:
                    rand[(w, ex)].append(None)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k[0]}/{k[1]} {len(v)}" for k, v in res.items()), flush=True)
    return sym


def load_tag(tag):
    return {s: pickle.load(open(OUT / tag / f"trades_{s}.pkl", "rb")) for s in MARKETS if (OUT / tag / f"trades_{s}.pkl").exists()}


def report():
    pst = R28.pst
    rng = np.random.default_rng(42)
    main, x15, net = load_tag("today"), load_tag("today_x1.5"), load_tag("net")
    L = ["Round 42: opening-range breakout at 00:00 UTC (plan: results/ROUND42_PLAN.md). Today's XM costs; 1R = the distance "
         "to the stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    L.append("   group  range exit | 2017-22: trades win%  avg R  $/mo    t  yrs mkts+ random(beat) | 2023-24 avg   t | x1.5 17-22 / 23-24 | "
             "old 17-22 | 2025-26 trades avg  $/mo | gate")
    npass = 0
    for g in GROUPS:
        for w in WS:
            for ex in EXITS:
                key = (w, ex)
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
                g1 = (B["n"] >= 100 and B["avg"] >= 0.05 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos >= need
                      and beat >= 0.95) if B["n"] >= 3 else False
                g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
                g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
                npass += g3
                L.append(f"   {g:6s} {w:4d}m {ex:4s} | {f(B, 'n', 'd'):>6s} {f(B, 'win', '.0%'):>4s} {f(B, 'avg', '+.3f'):>6s} "
                         f"{f(B, 'usd_mo', '+.0f'):>5s} {f(B, 'td', '.2f'):>5s} {B.get('yrs_up', 0)}/{B.get('yrs', 0)} "
                         f"{mk_pos}/{len(GROUPS[g])} {ravg:+.3f}({beat:.0%}) | {f(C, 'avg', '+.3f'):>7s} {f(C, 'td', '.2f'):>5s} | "
                         f"{f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')} | {f(old, 'avg', '+.3f'):>7s} | {f(E, 'n', 'd'):>5s} "
                         f"{f(E, 'avg', '+.3f'):>7s} {f(E, 'usd_mo', '+.0f'):>5s} | "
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
