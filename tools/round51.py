"""Round 51: the crypto second leg (add once the Keltner breakout is +2 ATR) on 2h / 6h / 8h bars; 4h reference.

Plan (written before any result): results/ROUND51_PLAN.md
    python tools/round51.py trade      -> results/round51/<tag>/trades.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round51.py report     -> results/round51/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round46 as R46  # noqa: E402

R32, R31, R30, R29, R28 = R46.R32, R46.R31, R46.R30, R46.R29, R46.R28
OUT = ROOT / "results/round51"
PER, TAG = R28.PER, R28.TAG
SYMS = R46.SYMS
TFS = (2, 4, 6, 8)
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
NR = 20


def second_leg(m, hours):
    last, bh, bl, bc, tc = R32.bars(m, hours)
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
        xb = i + 1 + int(np.argmax(cond)) if cond.any() else len(bc) - 1     # bar whose close ends the base trade
        end = min(last[xb] + 1, m.n - 1)
        bx, _ = R30.held(m, j, 1, px, 3 * a[i], end)                        # base exit minute (stop or mid exit)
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
                x, fill = R30.held(m, j2, 1, p2, r2, min(end, bx) if bx < end else end)
                out.append((tc[k], m.t[j2], 1, R30.rvalue(m, j2, x, 1, p2, fill, r2), m.t[x], r2 / p2))
                break
    return out


def trade():
    out = {}
    for sym in SYMS:
        m = R29.Mkt(sym)
        R29._V.pop(sym, None)
        rng = np.random.default_rng(5100 + SYMS.index(sym))
        b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
        res, rand = {}, {}
        for H in TFS:
            tr = second_leg(m, H)
            rd = []
            for (T, tj, d, R, tx, ratio) in tr:
                if TAG != "today" or not (b0 <= T < b1):
                    rd.append(None)
                    continue
                dur = np.datetime64(tx, "ns") - np.datetime64(tj, "ns")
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
                        p = m.o[jj] + m.sp[jj]
                        x, fill = R30.held(m, jj, 1, p, ratio * p, e)
                        vals[q] = R30.rvalue(m, jj, x, 1, p, fill, ratio * p)
                        break
                rd.append(vals)
            res[H], rand[H] = tr, rd
        out[sym] = {"res": res, "rand": rand}
        print(f"{sym} [{TAG}]: " + ", ".join(f"{H}h {len(v)}" for H, v in res.items()), flush=True)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / "trades.pkl", "wb") as f:
        pickle.dump(out, f)


def report():
    pst = R28.pst
    rng = np.random.default_rng(51)
    D = {t: pickle.load(open(OUT / t / "trades.pkl", "rb")) for t in ("today", "today_x1.5", "net") if (OUT / t / "trades.pkl").exists()}
    L = ["Round 51: crypto second leg on other bar sizes (plan: results/ROUND51_PLAN.md). Today's XM costs; 1R = the second "
         "leg's 3-ATR stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass = 0
    for H in TFS:
        T, R, S, RD = R46.pooled(D["today"], H, True)
        Tx, Rx, _, _ = R46.pooled(D["today_x1.5"], H)
        Tn, Rn, _, _ = R46.pooled(D["net"], H) if "net" in D else (T, R * np.nan, None, None)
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
        if H != 4:
            npass += g3
        gate = "reference" if H == 4 else ("PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail")))
        L.append(f"   {H}-hour bars: {gate}; coins up {mk_pos}/2; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 "
                 f"{f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}")
        for p in PER:
            s = st[p]
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}")
    L.append("")
    L.append(f"Summary: {npass} of 3 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    trade() if sys.argv[1] == "trade" else report()
