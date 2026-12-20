"""Round 55: nearby settings and bar sizes for the 30-minute crypto second leg (robustness).

Plan (written before any result): results/ROUND55_PLAN.md
    python tools/round55.py     -> results/round55/results.txt   (R28_SPX=1.5 for the spread check of the 15-minute row)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round52 as R52  # noqa: E402

R32, R30, R29, R28 = R52.R32, R52.R30, R52.R29, R52.R28
OUT = ROOT / "results/round55"
PER, TAG = R28.PER, R28.TAG
SYMS = ["BTCUSD", "ETHUSD"]
MIN = np.timedelta64(1, "m")
BASE = dict(mins=30, off=0, ema=24, band=2.0, add=2.0, stopk=3.0)
SETS = [("round 53 rule (30m)", {}), ("15-minute bars", {"mins": 15}), ("45-minute bars", {"mins": 45}),
        ("add +1.5 ATR", {"add": 1.5}), ("add +3 ATR", {"add": 3.0}), ("stop 2 ATR", {"stopk": 2.0}), ("stop 4 ATR", {"stopk": 4.0}),
        ("EMA 16", {"ema": 16}), ("EMA 36", {"ema": 36}), ("band 1.5 ATR", {"band": 1.5}), ("band 2.5 ATR", {"band": 2.5}),
        ("bars shifted 15 min", {"off": 15})]


def bars_off(m, minutes, off):
    key = (m.t.astype("datetime64[m]").astype(np.int64) + off) // minutes
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], m.n] - 1
    return last, np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[last], m.t[last] + MIN


def leg(m, mins, off, ema, band, add, stopk):
    last, bh, bl, bc, tc = bars_off(m, mins, off)
    mid = pd.Series(bc).ewm(span=ema, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, ema)
    up = mid + band * a
    cu = np.r_[False, (bc[1:] > up[1:]) & (bc[:-1] <= up[:-1])]
    cu[:100] = False
    out, busy = [], -1
    for i in np.flatnonzero(cu):
        j = last[i] + 1
        if j >= m.n - 1 or j <= busy:
            continue
        px = m.o[j] + m.sp[j]
        cond = bc[i + 1:] < mid[i + 1:]
        xb = i + 1 + int(np.argmax(cond)) if cond.any() else len(bc) - 1
        end = min(last[xb] + 1, m.n - 1)
        bx, _ = R30.held(m, j, 1, px, 3 * a[i], end)
        busy = bx
        for k in range(i + 1, xb):
            if last[k] >= bx:
                break
            if bc[k] - px >= add * a[i]:
                j2 = last[k] + 1
                if j2 >= end:
                    break
                p2 = m.o[j2] + m.sp[j2]
                r2 = stopk * a[k]
                x, fill = R30.held(m, j2, 1, p2, r2, min(end, bx))
                out.append((tc[k], R30.rvalue(m, j2, x, 1, p2, fill, r2)))
                break
    return out


def run(mk, p):
    tr = []
    for s in SYMS:
        tr += leg(mk[s], **p)
    T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
    R = np.array([x[1] for x in tr], float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o]


def main():
    pst = R28.pst
    OUT.mkdir(parents=True, exist_ok=True)
    mk = {s: R29.Mkt(s) for s in SYMS}
    if TAG != "today":
        T, R = run(mk, dict(BASE, mins=15))
        txt = f"[{TAG}] 15-minute bars: " + " | ".join(f"{q} {pst(T, R, *PER[q])['n']} tr {pst(T, R, *PER[q])['avg']:+.3f}R" for q in PER)
        (OUT / f"x_{TAG}.txt").write_text(txt, encoding="utf-8")
        print(txt)
        return
    L = ["Round 55: nearby settings for the 30-minute crypto second leg (plan: results/ROUND55_PLAN.md). Today's XM costs; "
         "1R = the leg's own stop; $ = R x $33.", ""]
    rows = []
    for name, ch in SETS:
        T, R = run(mk, dict(BASE, **ch))
        st = {q: pst(T, R, *PER[q]) for q in PER}
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        ok = B["avg"] > 0 and B["td"] >= 2.0 and C["avg"] > 0 and E["avg"] > 0
        rows.append((name, ok, B["usd_mo"], C["usd_mo"], E["usd_mo"]))
        L.append(f"   {name:20s}: {'ok  ' if ok else 'FAIL'} | " + " | ".join(
            f"{q} {st[q]['n']} tr {st[q]['avg']:+.3f}R ${st[q]['usd_mo']:+.0f}/mo t {st[q]['td']:.2f} drop ${st[q]['dd']:,.0f}"
            for q in PER))
    nb = rows[1:]
    nok = sum(r[1] for r in nb)
    med = [float(np.median([r[k] for r in nb])) for k in (2, 3, 4)]
    ref = rows[0][2:]
    half = all(med[k] >= 0.5 * ref[k] for k in range(3))
    L.append("")
    L.append(f"Neighbours passing all three periods: {nok} of {len(nb)}; median $/month {med[0]:+.0f} / {med[1]:+.0f} / {med[2]:+.0f} "
             f"vs rule {ref[0]:+.0f} / {ref[1]:+.0f} / {ref[2]:+.0f} -> {'ROBUST' if nok >= 8 and half else 'not robust'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
