"""Round 44: crypto breakout after the Friday 08:00 UTC options expiry (weekly / monthly).

Plan (written before any result): results/ROUND44_PLAN.md
    python tools/round44.py trade      -> results/round44/<tag>/trades.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round44.py report     -> results/round44/results.txt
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
import round31 as R31  # noqa: E402

R30, R29, R28 = R31.R30, R31.R29, R31.R28
OUT = ROOT / "results/round44"
PER, TAG = R28.PER, R28.TAG
SYMS = ("BTCUSD", "ETHUSD")
KINDS = ("WEEKLY", "MONTHLY")
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
HOUR = np.timedelta64(1, "h")
NR = 20


def oco(m, j, e, H, L):
    up, dn = m.h[j:e + 1] > H, m.l[j:e + 1] < L
    ku = int(np.argmax(up)) if up.any() else 10 ** 9
    kd = int(np.argmax(dn)) if dn.any() else 10 ** 9
    if ku == kd:
        return None
    if ku < kd:
        i, d = j + ku, 1
        px = max(H, m.o[i]) + m.sp[i]
        stop, tp = L - m.sp[i], px + 2 * (H - L)
    else:
        i, d = j + kd, -1
        px = min(L, m.o[i])
        stop, tp = H + 2 * m.sp[i], px - 2 * (H - L)
    x, fill = R31.bracket2(m, i, d, px, stop, tp, e)
    return i, d, px, stop, tp, x, R30.rvalue(m, i, x, d, px, fill, abs(px - stop))


def trade():
    out = {}
    for sym in SYMS:
        m = R29.Mkt(sym)
        R29._V.pop(sym, None)
        utc = (pd.DatetimeIndex(m.t).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
               .tz_convert("UTC").tz_localize(None))
        ok = ~utc.isna()
        cand = np.flatnonzero(ok & (utc.dayofweek == 4) & (utc.hour == 8) & (utc.minute == 0))
        rng = np.random.default_rng(4400 + SYMS.index(sym))
        res, rand = {k: [] for k in KINDS}, {k: [] for k in KINDS}
        for j in cand:
            u = utc[j]
            monthly = (u + pd.Timedelta(days=7)).month != u.month
            j0 = int(np.searchsorted(m.t, m.t[j] - 24 * HOUR))
            e = m.idx_at(m.t[j] + 48 * HOUR)
            if j - j0 < 1200 or e <= j:
                continue
            H, L = m.h[j0:j].max(), m.l[j0:j].min()
            if H - L < 3 * m.sp[j]:
                continue
            r = oco(m, j, e, H, L)
            if r is None:
                continue
            i, d, px, stop, tp, x, Rv = r
            a = m.atr[m.di[j]]
            for k in KINDS:
                if k == "MONTHLY" and not monthly:
                    continue
                res[k].append((m.t[j], m.t[i], d, Rv, m.t[x], 0.0))
                if TAG == "today" and np.datetime64(PER["BUILD"][0]) <= m.t[j] < np.datetime64(PER["BUILD"][1]) and np.isfinite(a):
                    vals = np.full(NR, np.nan)
                    for q in range(NR):
                        for _ in range(6):
                            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                            tt = m.t[i] + off * DAY
                            j2 = int(np.searchsorted(m.t, tt))
                            if j2 >= m.n - 2 or abs(m.t[j2] - tt) > 2 * MIN:
                                continue
                            a2 = m.atr[m.di[j2]]
                            e2 = m.idx_at(m.t[e] + off * DAY)
                            if not np.isfinite(a2) or e2 <= j2:
                                continue
                            p2 = m.o[j2] + (m.sp[j2] if d > 0 else 0.0)
                            r2 = abs(px - stop) / a * a2
                            x2, f2 = R31.bracket2(m, j2, d, p2, p2 - d * r2, p2 + d * abs(tp - px) / a * a2, e2)
                            vals[q] = R30.rvalue(m, j2, x2, d, p2, f2, r2)
                            break
                    rand[k].append(vals)
                else:
                    rand[k].append(None)
        out[sym] = {"res": res, "rand": rand}
        print(f"{sym} [{TAG}]: " + ", ".join(f"{k} {len(v)}" for k, v in res.items()), flush=True)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / "trades.pkl", "wb") as f:
        pickle.dump(out, f)


def pooled(data, k, with_rand=False):
    T, R, S, RD = [], [], [], []
    for s in SYMS:
        tr = data[s]["res"][k]
        T += [np.datetime64(x[0], "ns") for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        RD += data[s]["rand"][k] if with_rand else [None] * len(tr)
    T, R = np.array(T, "datetime64[ns]"), np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def report():
    pst = R28.pst
    rng = np.random.default_rng(44)
    D = {t: pickle.load(open(OUT / t / "trades.pkl", "rb")) for t in ("today", "today_x1.5", "net") if (OUT / t / "trades.pkl").exists()}
    L = ["Round 44: crypto breakout after the Friday options expiry (plan: results/ROUND44_PLAN.md). Today's XM costs; "
         "1R = the distance to the stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass = 0
    for k in KINDS:
        T, R, S, RD = pooled(D["today"], k, True)
        Tx, Rx, _, _ = pooled(D["today_x1.5"], k)
        Tn, Rn, _, _ = pooled(D["net"], k) if "net" in D else (T, R * np.nan, None, None)
        st = {p: pst(T, R, *PER[p]) for p in PER}
        xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
        mk_pos = sum(1 for s in SYMS if pst(T[S == s], R[S == s], *PER["BUILD"]).get("avg", -1) > 0)
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        Aa = np.array([RD[i] for i in idx])
        draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
        beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        nmin = 100 if k == "WEEKLY" else 50
        g1 = B["n"] >= nmin and B["avg"] >= 0.05 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos == 2 and beat >= 0.95
        g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        L.append(f"   {k}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; coins up {mk_pos}/2; random "
                 f"copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}; old spreads "
                 f"2017-22 {f(old, 'avg', '+.3f')}")
        for p in PER:
            s = st[p]
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}")
    L.append("")
    L.append(f"Summary: {npass} of 2 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    trade() if sys.argv[1] == "trade" else report()
