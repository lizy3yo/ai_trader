"""Round 69: the gold "EMA fan" staircase run (EMA 8 / 13 / 21 fan opens after a flat patch, ride until EMA21 breaks).

Plan (written before any result): results/ROUND69_PLAN.md
    python tools/round69.py trade      -> results/round69/<tag>/fan_<CAND>.pkl (R28_SPX=1.5 / R27_MODE=net / gross)
    python tools/round69.py report     -> results/round69/results.txt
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

R32, R30, R29, R28 = R52.R32, R52.R30, R52.R29, R52.R28
OUT = ROOT / "results/round69"
PER, TAG = R28.PER, R28.TAG
CANDS = [("FAN-1M", 1, False), ("FAN-5M", 5, False), ("FAN-15M", 15, False), ("FAN-RUN-1M", 1, True)]
NR = 20
MAXBARS = 240


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def next_true(flag):
    n = len(flag)
    idx = np.where(flag, np.arange(n), n)
    return np.minimum.accumulate(idx[::-1])[::-1]


def fan(m, minutes, run):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    nb = len(bc)
    e8, e13, e21, e200 = ema(bc, 8), ema(bc, 13), ema(bc, 21), ema(bc, 200)
    a = R32.atr_bars(bh, bl, bc, 14)
    hr = pd.DatetimeIndex(tc - np.timedelta64(1, "m")).hour.to_numpy()
    inwin = (hr >= 3) & (hr <= 11)
    out, busy = [], -1
    sigs = []
    brks = {d: next_true(((bc - e21) * d) < 0) for d in (1, -1)}    # next bar (>= k) whose close is through EMA21
    for d in (1, -1):
        order = ((e8 > e13) & (e13 > e21)) if d > 0 else ((e8 < e13) & (e13 < e21))
        mov = np.r_[False, (np.sign(np.diff(e8)) == d) & (np.sign(np.diff(e13)) == d) & (np.sign(np.diff(e21)) == d)]
        stack = order & mov & ((bc - e8) * d > 0) & ((bc - e200) * d > 0)
        prior = pd.Series(order.astype(float)).shift(1).rolling(10).max().to_numpy()
        opens = stack & (prior == 0)
        opens[:300] = False
        held_fan = order & (((bc - e21) * d) > 0)
        nbreak = next_true(~held_fan)
        for s in np.flatnonzero(opens & inwin):
            if run:
                stop_k = min(nbreak[s + 1] if s + 1 < nb else nb, s + 1 + MAXBARS, nb)
                seg = (bc[s + 1:stop_k] - (bc[s] + d * 2 * a[s])) * d >= 0
                if not seg.any():
                    continue
                k = s + 1 + int(np.argmax(seg))
            else:
                k = s
            sigs.append((k, d))
    sigs.sort()
    for k, d in sigs:
        j = last[k] + 1
        if j >= m.n - 2 or j <= busy or k + 1 >= nb:
            continue
        q = min(int(brks[d][k + 1]), k + MAXBARS, nb - 1)
        end = min(last[q] + 1, m.n - 1)
        if end <= j:
            continue
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        risk = 2 * a[k]
        x, fill = R30.held(m, j, d, px, risk, end)
        busy = x
        if d > 0:
            mfe = float(np.max(m.h[j:x + 1]) - px)
        else:
            mfe = float(px - np.min(m.l[j:x + 1] + m.sp[j:x + 1]))
        out.append((tc[k], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, risk), m.t[x], risk / px, mfe, float(m.sp[j]),
                    float((m.t[x] - m.t[j]) / np.timedelta64(1, "m")), float(risk)))
    return out


def trade_one(cand):
    name, minutes, run = cand
    t0 = time.time()
    m = R29.Mkt("GOLD")
    R29._V.pop("GOLD", None)
    tr = fan(m, minutes, run)
    rng = np.random.default_rng(6900 + [c[0] for c in CANDS].index(name))
    rd = R52.rand_copies(m, [x[:6] for x in tr], rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"fan_{name}.pkl", "wb") as f:
        pickle.dump({"res": tr, "rand": rd}, f)
    print(f"{name} [{TAG}] {time.time() - t0:.0f}s: {len(tr)} trades", flush=True)
    return name


def load(tag, name):
    p = OUT / tag / f"fan_{name}.pkl"
    if not p.exists():
        return None
    D = pickle.load(open(p, "rb"))
    tr = D["res"]
    T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
    A = np.array([x[2:3] + x[3:4] + x[6:10] for x in tr], float) if tr else np.zeros((0, 6))
    return T, A, D["rand"]


def report():
    pst = R28.pst
    rng = np.random.default_rng(69)
    L = ["Round 69: the gold EMA-fan staircase run (plan: results/ROUND69_PLAN.md). Today's XM costs; 1R = the 2-ATR stop; "
         "$ = R x $33. $ moves are per 1 ounce = per 0.01 lot.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass = 0
    for name, minutes, run in CANDS:
        T, A, RD = load("today", name)
        d, R = A[:, 0], A[:, 1]
        st = {p: pst(T, R, *PER[p]) for p in PER}
        oth = {}
        for tg in ("today_x1.5", "net", "gross"):
            z = load(tg, name)
            oth[tg] = {p: pst(z[0], z[1][:, 1], *PER[p]) for p in PER} if z is not None else {}
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        Aa = np.array([RD[i] for i in idx])
        draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
        beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        xb, xc = oth["today_x1.5"].get("BUILD", {}), oth["today_x1.5"].get("CHECK", {})
        g1 = B["n"] >= 100 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and beat >= 0.95
        g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
        L.append(f"   {name}: {gate}; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}")
        for p in PER:
            s = st[p]
            g = oth["gross"].get(p, {})
            mk = (T >= np.datetime64(PER[p][0])) & (T < np.datetime64(PER[p][1]))
            L.append(f"        {p}: {f(s, 'n', 'd')} trades ({s.get('n', 0) / {'BUILD': 72, 'CHECK': 24, 'EXAM': 23}[p] / 21:.1f} a day), "
                     f"win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, ${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up "
                     f"{s.get('yrs_up', 0)}/{s.get('yrs', 0)}, worst drop ${s.get('dd', 0):,.0f} | NO COSTS avg {f(g, 'avg', '+.3f')}R | long "
                     f"{R[mk & (d > 0)].mean():+.3f}R / short {R[mk & (d < 0)].mean():+.3f}R | median run after entry ${np.median(A[mk, 2]):.2f}, "
                     f"spread ${np.median(A[mk, 3]):.2f}, stop ${np.median(A[mk, 5]):.2f}, hold {np.median(A[mk, 4]):.0f} min")
    L.append("")
    L.append(f"Summary: {npass} of {len(CANDS)} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "trade":
        with Pool(2) as p:
            for _ in p.imap_unordered(trade_one, CANDS):
                pass
    else:
        report()
