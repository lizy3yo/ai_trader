"""Round 47: the gold bot's Donchian rule (long only) on other bar sizes and windows.

Plan (written before any result): results/ROUND47_PLAN.md
    python tools/round47.py trade      -> results/round47/<tag>/trades.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round47.py report     -> results/round47/results.txt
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
OUT = ROOT / "results/round47"
PER, TAG = R28.PER, R28.TAG
# name: (bar minutes, lookback bars, ema bars)
VERS = {"1h-360 (live)": (60, 360, 400), "30m-720": (30, 720, 800), "2h-180": (120, 180, 200), "4h-90": (240, 90, 100),
        "1h-180": (60, 180, 400), "1h-720": (60, 720, 400)}
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
NR = 20


def bars_min(m, minutes):
    key = m.t.astype("datetime64[m]").astype(np.int64) // minutes
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], m.n] - 1
    return last, np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[last], m.t[last] + MIN


def donchian_long(m, minutes, lb, emab):
    last, bh, bl, bc, tc = bars_min(m, minutes)
    hh = pd.Series(bh).rolling(lb).max().shift(1).to_numpy()
    ema = pd.Series(bc).ewm(span=emab, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 14)
    bu = np.r_[False, (bc[:-1] <= hh[:-1]) & (bc[1:] > hh[1:])] & (bc > ema)
    bu[:max(5 * emab, lb + 2) + 10] = False
    out, busy = [], -1
    for i in np.flatnonzero(bu):
        j = last[i] + 1
        if j >= m.n - 1 or j <= busy:
            continue
        px = m.o[j] + m.sp[j]
        risk = 3 * a[i]
        x, fill = R31.bracket2(m, j, 1, px, px - risk, px + 5 * a[i], m.n - 1)
        out.append((tc[i], m.t[j], 1, R30.rvalue(m, j, x, 1, px, fill, risk), m.t[x], risk / px))
        busy = x
    return out


def trade():
    m = R29.Mkt("GOLD")
    R29._V.pop("GOLD", None)
    rng = np.random.default_rng(47)
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    res, rand = {}, {}
    for name, (mins, lb, eb) in VERS.items():
        tr = donchian_long(m, mins, lb, eb)
        rd = []
        for (T, tj, d, R, tx, ratio) in tr:
            if TAG != "today" or not (b0 <= T < b1):
                rd.append(None)
                continue
            vals = np.full(NR, np.nan)
            for q in range(NR):
                for _ in range(6):
                    off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                    tt = np.datetime64(tj, "ns") + off * DAY
                    j = int(np.searchsorted(m.t, tt))
                    if j >= m.n - 2 or abs(m.t[j] - tt) > 2 * MIN:
                        continue
                    px = m.o[j] + m.sp[j]
                    r = ratio * px
                    x, fill = R31.bracket2(m, j, 1, px, px - r, px + r * 5 / 3, m.n - 1)
                    vals[q] = R30.rvalue(m, j, x, 1, px, fill, r)
                    break
            rd.append(vals)
        res[name], rand[name] = tr, rd
        print(f"GOLD [{TAG}] {name}: {len(tr)} trades", flush=True)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / "trades.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)


def report():
    pst = R28.pst
    rng = np.random.default_rng(470)
    D = {t: pickle.load(open(OUT / t / "trades.pkl", "rb")) for t in ("today", "today_x1.5", "net") if (OUT / t / "trades.pkl").exists()}
    L = ["Round 47: the gold bot's rule on other bar sizes and windows (plan: results/ROUND47_PLAN.md). Today's XM costs; "
         "1R = the 3-ATR stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    def arr(tag, name):
        tr = D[tag]["res"][name]
        T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
        return T, np.array([x[3] for x in tr], float)

    Tl, Rl = arr("today", "1h-360 (live)")
    npass = 0
    for name in VERS:
        T, R = arr("today", name)
        RD = D["today"]["rand"][name]
        Tx, Rx = arr("today_x1.5", name)
        Tn, Rn = arr("net", name) if "net" in D else (T, R * np.nan)
        st = {p: pst(T, R, *PER[p]) for p in PER}
        xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        Aa = np.array([RD[i] for i in idx])
        draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
        beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = B["n"] >= 50 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and beat >= 0.95
        g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
        live = name.endswith("(live)")
        if not live:
            npass += g3
        gate = "reference" if live else ("PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail")))
        L.append(f"   {name:14s}: {gate}; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / "
                 f"{f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}")
        for p, (a, b) in PER.items():
            s = st[p]
            corr = np.corrcoef(R46.monthly(T, R, a, b), R46.monthly(Tl, Rl, a, b))[0, 1] if not live else np.nan
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}" + ("" if live else f"; corr with live {corr:+.2f}"))
    L.append("")
    L.append(f"Summary: {npass} of 5 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    trade() if sys.argv[1] == "trade" else report()
