"""Round 46: the crypto Keltner rule (long only) on 2h / 6h / 8h / 12h / daily bars; 4h shown for reference.

Plan (written before any result): results/ROUND46_PLAN.md
    python tools/round46.py trade      -> results/round46/<tag>/trades.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round46.py report     -> results/round46/results.txt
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
import round32 as R32  # noqa: E402

R31, R30, R29, R28 = R32.R31, R32.R30, R32.R29, R32.R28
OUT = ROOT / "results/round46"
PER, TAG = R28.PER, R28.TAG
SYMS = ("BTCUSD", "ETHUSD")
TFS = (2, 4, 6, 8, 12, 24)
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
NR = 20


def keltner_long(m, hours):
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
        risk = 3 * a[i]
        cond = bc[i + 1:] < mid[i + 1:]
        end = min(last[i + 1 + int(np.argmax(cond))] + 1, m.n - 1) if cond.any() else m.n - 1
        x, fill = R30.held(m, j, 1, px, risk, end)
        out.append((tc[i], m.t[j], 1, R30.rvalue(m, j, x, 1, px, fill, risk), m.t[x], risk / px))
        busy = x
    return out


def trade():
    out = {}
    for sym in SYMS:
        m = R29.Mkt(sym)
        R29._V.pop(sym, None)
        rng = np.random.default_rng(4600 + SYMS.index(sym))
        b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
        res, rand = {}, {}
        for H in TFS:
            tr = keltner_long(m, H)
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
                        j = int(np.searchsorted(m.t, tt))
                        if j >= m.n - 2 or abs(m.t[j] - tt) > 2 * MIN:
                            continue
                        end = m.idx_at(m.t[j] + dur)
                        if end <= j:
                            continue
                        px = m.o[j] + m.sp[j]
                        x, fill = R30.held(m, j, 1, px, ratio * px, end)
                        vals[q] = R30.rvalue(m, j, x, 1, px, fill, ratio * px)
                        break
                rd.append(vals)
            res[H], rand[H] = tr, rd
        out[sym] = {"res": res, "rand": rand}
        print(f"{sym} [{TAG}]: " + ", ".join(f"{H}h {len(v)}" for H, v in res.items()), flush=True)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / "trades.pkl", "wb") as f:
        pickle.dump(out, f)


def pooled(data, H, wr=False):
    T, R, S, RD = [], [], [], []
    for s in SYMS:
        tr = data[s]["res"][H]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        RD += data[s]["rand"][H] if wr else [None] * len(tr)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def monthly(T, R, a, b):
    s = pd.Series(R, index=pd.DatetimeIndex(T))
    s = s[(s.index >= a) & (s.index < b)]
    months = pd.period_range(a, pd.Timestamp(b) - pd.Timedelta(days=1), freq="M")
    return s.groupby(s.index.to_period("M")).sum().reindex(months, fill_value=0.0)


def report():
    pst = R28.pst
    rng = np.random.default_rng(46)
    D = {t: pickle.load(open(OUT / t / "trades.pkl", "rb")) for t in ("today", "today_x1.5", "net") if (OUT / t / "trades.pkl").exists()}
    L = ["Round 46: crypto Keltner rule, long only, on other bar sizes (plan: results/ROUND46_PLAN.md). Today's XM costs; "
         "1R = the 3-ATR stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    T4, R4, _, _ = pooled(D["today"], 4)
    npass = 0
    for H in TFS:
        T, R, S, RD = pooled(D["today"], H, True)
        Tx, Rx, _, _ = pooled(D["today_x1.5"], H)
        Tn, Rn, _, _ = pooled(D["net"], H) if "net" in D else (T, R * np.nan, None, None)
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
        L.append(f"   {H:2d}-hour bars: {gate}; coins up {mk_pos}/2; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 "
                 f"{f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}")
        for p, (a, b) in PER.items():
            s = st[p]
            corr = np.corrcoef(monthly(T, R, a, b), monthly(T4, R4, a, b))[0, 1] if H != 4 else np.nan
            both = (monthly(T, R, a, b) + monthly(T4, R4, a, b)) * 33
            eq = both.cumsum()
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}" + ("" if H == 4 else
                                                            f"; corr with 4h {corr:+.2f}; with 4h ${both.mean():+.0f}/month, "
                                                            f"worst month-end drop ${(eq - eq.cummax().clip(lower=0)).min():,.0f}"))
    L.append("")
    L.append(f"Summary: {npass} of 5 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    trade() if sys.argv[1] == "trade" else report()
