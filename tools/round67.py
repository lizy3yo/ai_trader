"""Round 67: gold at round-number levels ($25 / $50): fade the first touch, or follow an hourly close through it.

Plan (written before any result): results/ROUND67_PLAN.md
    python tools/round67.py trade      -> results/round67/<tag>/rn.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round67.py report     -> results/round67/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round52 as R52  # noqa: E402

R31, R30, R29, R28 = R52.R31, R52.R30, R52.R29, R52.R28
OUT = ROOT / "results/round67"
PER, TAG = R28.PER, R28.TAG
CANDS = [("REJECT-50", "reject", 50.0), ("REJECT-25", "reject", 25.0), ("BREAK-50", "break", 50.0), ("BREAK-25", "break", 25.0)]
NR = 20
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
HOLD = np.timedelta64(8, "h")


def atr_at(h, t):
    tc, atr = np.asarray(h["tc"]), np.asarray(h["atr"], float)
    k = np.searchsorted(tc, t, side="right") - 1
    return np.where(k >= 0, atr[np.maximum(k, 0)], np.nan)


def reject(m, h, step):
    out, busy = [], -1
    t0 = np.datetime64("2016-09-01")
    lo, hi = np.floor(np.nanmin(m.l) / step) * step, np.ceil(np.nanmax(m.h) / step) * step
    cand = []
    for L in np.arange(lo, hi + step, step):
        touch = np.flatnonzero((m.h >= L) & (m.l <= L))
        if len(touch) == 0:
            continue
        gap = np.r_[np.inf, (m.t[touch[1:]] - m.t[touch[:-1]]) / np.timedelta64(1, "h")]
        for i in touch[gap >= 24]:
            if i < 1 or m.t[i] < t0:
                continue
            cand.append((i, L))
    cand.sort()
    for i, L in cand:
        if i <= busy:
            continue
        a = float(atr_at(h, m.t[i]))
        if not np.isfinite(a) or a <= 0:
            continue
        d = -1 if m.c[i - 1] < L else 1                         # from below -> sell at the level; from above -> buy
        px = max(L, m.o[i]) if d < 0 else min(L + m.sp[i], m.o[i] + m.sp[i])
        end = m.idx_at(m.t[i] + HOLD)
        if end <= i:
            continue
        stop, tp = px - d * 0.5 * a, px + d * 1.0 * a
        x, fill = R31.bracket2(m, i, d, px, stop, tp, end)
        busy = x
        out.append((m.t[i], m.t[i], d, R30.rvalue(m, i, x, d, px, fill, 0.5 * a), m.t[x], 0.5 * a / px, 2.0))
    return out


def brk(m, h, step):
    tc, bc = np.asarray(h["tc"]), np.asarray(h["bc"], float)
    atr = np.asarray(h["atr"], float)
    lvl_prev, lvl_now = np.floor(bc[:-1] / step), np.floor(bc[1:] / step)
    out, busy = [], np.datetime64("1970-01-01", "ns")
    last_cross = {}
    for q in np.flatnonzero(lvl_now != lvl_prev) + 1:
        L = max(lvl_prev[q - 1], lvl_now[q - 1]) * step
        d = 1 if bc[q] > bc[q - 1] else -1
        prev = last_cross.get(L)
        last_cross[L] = tc[q]
        if tc[q] < np.datetime64("2016-09-01") or (prev is not None and tc[q] - prev < DAY):
            continue
        if abs(lvl_now[q - 1] - lvl_prev[q - 1]) != 1:
            continue
        j = int(np.searchsorted(m.t, tc[q]))
        if j >= m.n - 2 or m.t[j] - tc[q] > 5 * MIN or m.t[j] <= busy:
            continue
        a = atr[q]
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        end = m.idx_at(m.t[j] + HOLD)
        if end <= j or not np.isfinite(a):
            continue
        x, fill = R31.bracket2(m, j, d, px, px - d * a, px + d * 2 * a, end)
        busy = m.t[x]
        out.append((tc[q], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, a), m.t[x], a / px, 2.0 / 1.0))
    return out


def rand_copies(m, tr, kind, rng):
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    rd = []
    for (T, tj, d, R, tx, ratio, tmult) in tr:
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
                e = m.idx_at(m.t[jj] + HOLD)
                if e <= jj:
                    continue
                p = m.o[jj] + (m.sp[jj] if d > 0 else 0.0)
                r = ratio * p
                x, fill = R31.bracket2(m, jj, d, p, p - d * r, p + d * tmult * r, e)
                vals[q] = R30.rvalue(m, jj, x, d, p, fill, r)
                break
        rd.append(vals)
    return rd


def trade():
    t0 = time.time()
    m = R29.Mkt("GOLD")
    R29._V.pop("GOLD", None)
    h = pickle.load(open(ROOT / "results/round31/hourly_GOLD.pkl", "rb"))
    rng = np.random.default_rng(6700)
    res, rand = {}, {}
    for name, kind, step in CANDS:
        tr = reject(m, h, step) if kind == "reject" else brk(m, h, step)
        res[name], rand[name] = tr, rand_copies(m, tr, kind, rng)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / "rn.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"GOLD [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k} {len(v)}" for k, v in res.items()), flush=True)


def report():
    pst = R28.pst
    rng = np.random.default_rng(67)
    D = {t: pickle.load(open(OUT / t / "rn.pkl", "rb")) for t in ("today", "today_x1.5", "net")}
    L = ["Round 67: gold at round-number levels (plan: results/ROUND67_PLAN.md). Today's XM costs; 1R = the stop; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    def arr(tag, name):
        tr = D[tag]["res"][name]
        return np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]"), np.array([x[3] for x in tr], float)

    npass = 0
    for name, _, _ in CANDS:
        T, R = arr("today", name)
        RD = D["today"]["rand"][name]
        Tx, Rx = arr("today_x1.5", name)
        Tn, Rn = arr("net", name)
        st = {p: pst(T, R, *PER[p]) for p in PER}
        xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        Aa = np.array([RD[i] for i in idx])
        draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
        beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = B["n"] >= 100 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and beat >= 0.95
        g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
        L.append(f"   {name}: {gate}; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / {f(xc, 'avg', '+.3f')}; "
                 f"old spreads 2017-22 {f(old, 'avg', '+.3f')}")
        for p in PER:
            s = st[p]
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}")
    L.append("")
    L.append(f"Summary: {npass} of {len(CANDS)} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    trade() if sys.argv[1] == "trade" else report()
