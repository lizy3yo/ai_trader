"""Round 70: the gold staircase "step" - buy the resumption after a pause to EMA13 inside an open EMA 8/13/21 fan.

Plan (written before any result): results/ROUND70_PLAN.md
    python tools/round70.py trade      -> results/round70/<tag>/step_<CAND>.pkl (R28_SPX=1.5 / R27_MODE=net / gross)
    python tools/round70.py report     -> results/round70/results.txt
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
import round69 as R69  # noqa: E402

R52, R47, R32, R30, R29, R28 = R69.R52, R69.R47, R69.R32, R69.R30, R69.R29, R69.R28
OUT = ROOT / "results/round70"
PER, TAG = R28.PER, R28.TAG
CANDS = [("STEP-1M", 1), ("STEP-5M", 5), ("STEP-15M", 15)]
NR = 20
MAXBARS = 240


def step(m, minutes):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    nb = len(bc)
    e8, e13, e21, e200 = (R69.ema(bc, n) for n in (8, 13, 21, 200))
    a = R32.atr_bars(bh, bl, bc, 14)
    hr = pd.DatetimeIndex(tc - np.timedelta64(1, "m")).hour.to_numpy()
    inwin = (hr >= 3) & (hr <= 11)
    sigs = []
    brks = {}
    for d in (1, -1):
        ok = (((e8 > e13) & (e13 > e21)) if d > 0 else ((e8 < e13) & (e13 < e21))) & (((bc - e21) * d) > 0)
        prior = pd.Series(ok.astype(float)).shift(1).rolling(10).min().to_numpy()
        touch = (bl <= e13) if d > 0 else (bh >= e13)
        pause = (prior == 1) & touch & (((bc - e21) * d) > 0) & (((bc - e200) * d) > 0) & inwin
        pause[:300] = False
        brks[d] = R69.next_true(((bc - e21) * d) < 0)
        sigs += [(p, d) for p in np.flatnonzero(pause)]
    sigs.sort()
    out, busy = [], -1
    for p, d in sigs:
        a0, b0 = last[p] + 1, last[min(p + 3, nb - 1)]
        if a0 <= busy or b0 >= m.n - 2 or b0 < a0:
            continue
        if d > 0:
            lvl = bh[p]
            hit = (m.h[a0:b0 + 1] + m.sp[a0:b0 + 1]) >= lvl
        else:
            lvl = bl[p]
            hit = m.l[a0:b0 + 1] <= lvl
        if not hit.any():
            continue
        j = a0 + int(np.argmax(hit))
        px = max(lvl, m.o[j] + m.sp[j]) if d > 0 else min(lvl, m.o[j])
        stop = e21[p] - d * 0.5 * a[p]
        if (px - stop) * d < a[p]:
            stop = px - d * a[p]
        risk = (px - stop) * d
        ke = int(np.searchsorted(last, j))
        q = min(int(brks[d][ke]), ke + MAXBARS, nb - 1)
        end = min(last[q] + 1, m.n - 1)
        if end <= j:
            continue
        x, fill = R30.held(m, j, d, px, risk, end)
        busy = x
        mfe = float(np.max(m.h[j:x + 1]) - px) if d > 0 else float(px - np.min(m.l[j:x + 1] + m.sp[j:x + 1]))
        out.append((tc[p], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, risk), m.t[x], risk / px, mfe, float(m.sp[j]),
                    float((m.t[x] - m.t[j]) / np.timedelta64(1, "m")), float(risk)))
    return out


def trade_one(cand):
    name, minutes = cand
    t0 = time.time()
    m = R29.Mkt("GOLD")
    R29._V.pop("GOLD", None)
    tr = step(m, minutes)
    rng = np.random.default_rng(7000 + [c[0] for c in CANDS].index(name))
    rd = R52.rand_copies(m, [x[:6] for x in tr], rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"step_{name}.pkl", "wb") as f:
        pickle.dump({"res": tr, "rand": rd}, f)
    print(f"{name} [{TAG}] {time.time() - t0:.0f}s: {len(tr)} trades", flush=True)
    return name


def report():
    R69.OUT, R69.CANDS = OUT, [(n, mm, False) for n, mm in CANDS]
    orig = R69.load

    def load(tag, name):
        p = OUT / tag / f"step_{name}.pkl"
        if not p.exists():
            return None
        D = pickle.load(open(p, "rb"))
        tr = D["res"]
        T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
        A = np.array([x[2:3] + x[3:4] + x[6:10] for x in tr], float) if tr else np.zeros((0, 6))
        return T, A, D["rand"]

    R69.load = load
    try:
        R69.report()
    finally:
        R69.load = orig
    txt = (OUT / "results.txt").read_text(encoding="utf-8").replace(
        "Round 69: the gold EMA-fan staircase run (plan: results/ROUND69_PLAN.md). Today's XM costs; 1R = the 2-ATR stop;",
        "Round 70: the gold staircase step (plan: results/ROUND70_PLAN.md). Today's XM costs; 1R = entry - stop;")
    (OUT / "results.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "trade":
        with Pool(2) as p:
            for _ in p.imap_unordered(trade_one, CANDS):
                pass
    else:
        report()
