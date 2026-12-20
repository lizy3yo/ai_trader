"""Round 76: nearby settings for round 75's crypto next-wave pass (3h, wave 5 ATR, shallow pullback, EMA21 ride, long).

Plan (written before any result): results/ROUND76_PLAN.md
    python tools/round76.py     -> results/round76/results.txt
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round74 as R74  # noqa: E402

R71, R47, R32, R30, R29, R28 = R74.R71, R74.R47, R74.R32, R74.R30, R74.R29, R74.R28
OUT = ROOT / "results/round76"
PER = R28.PER
SYMS = ["BTCUSD", "ETHUSD"]
BASE = dict(tf=180, imp=5.0, rmin=0.236, rmax=0.5, nturn=3, buf=0.25)
SETS = [("round 75 rule", {}), ("150-minute bars", {"tf": 150}), ("210-minute bars", {"tf": 210}), ("240-minute bars", {"tf": 240}),
        ("wave 4 ATR", {"imp": 4.0}), ("wave 6 ATR", {"imp": 6.0}), ("pullback 23.6-61.8%", {"rmax": 0.618}),
        ("pullback 14.6-50%", {"rmin": 0.146}), ("2-bar turn", {"nturn": 2}), ("4-bar turn", {"nturn": 4}),
        ("stop 0.1 ATR under", {"buf": 0.1}), ("stop 0.5 ATR under", {"buf": 0.5})]


def waves(hi, lo, cl, atr, imp, rmin, rmax, nturn):
    out = []
    L0, H1, state, PL, pli = lo[0], hi[0], 0, 0.0, 0
    for i in range(1, len(cl)):
        h, l, c = hi[i], lo[i], cl[i]
        if state == 0:
            if l < L0:
                L0, H1 = l, h
            elif h > H1:
                H1 = h
            a = atr[i]
            if a > 0 and H1 - L0 >= imp * a and H1 - l >= rmin * (H1 - L0):
                state, PL, pli = 1, l, i
            continue
        if h > H1:
            H1, state = h, 0
            continue
        if l < PL:
            PL, pli = l, i
        W = H1 - L0
        depth = (H1 - PL) / W
        if depth > rmax:
            L0, H1, state = PL, max(hi[pli:i + 1]), 0
            continue
        if depth >= rmin and i >= nturn and i >= 300 and c > max(hi[i - nturn:i]) and c < H1:
            out.append((i, PL, W))
            L0, H1, state = PL, h, 0
    return out


def run(m, tf, imp, rmin, rmax, nturn, buf):
    last, bh, bl, bc, tc = R47.bars_min(m, tf)
    a = R32.atr_bars(bh, bl, bc, 14)
    brk = R71.next_true((bc - R71.ema(bc, 21)) < 0)
    nb = len(bc)
    out, busy = [], -1
    for k, pl, w in waves(bh.tolist(), bl.tolist(), bc.tolist(), a.tolist(), imp, rmin, rmax, nturn):
        j = last[k] + 1
        if j >= m.n - 2 or j <= busy or k + 1 >= nb:
            continue
        px = m.o[j] + m.sp[j]
        stop = pl - buf * a[k]
        if px - stop < 0.5 * a[k]:
            stop = px - 0.5 * a[k]
        risk = px - stop
        q = min(int(brk[k + 1]), k + R74.MAXBARS, nb - 1)
        end = min(last[q] + 1, m.n - 1)
        if end <= j:
            continue
        x, fill = R30.held(m, j, 1, px, risk, end)
        busy = x
        out.append((tc[k], R30.rvalue(m, j, x, 1, px, fill, risk)))
    return out


def main():
    pst = R28.pst
    OUT.mkdir(parents=True, exist_ok=True)
    MK = {s: R29.Mkt(s) for s in SYMS}
    for s in SYMS:
        R29._V.pop(s, None)
    L = ["Round 76: nearby settings for the crypto next-wave pass (plan: results/ROUND76_PLAN.md). Today's XM costs; 1R = entry - stop; "
         "$ = R x $33.", ""]
    rows = []
    for name, ch in SETS:
        p = dict(BASE, **ch)
        tr = sum((run(MK[s], **p) for s in SYMS), [])
        tr.sort(key=lambda x: x[0])
        T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
        R = np.array([x[1] for x in tr], float)
        st = {q: pst(T, R, *PER[q]) for q in PER}
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        ok = B["avg"] > 0 and B["td"] >= 2.0 and C["avg"] > 0 and E["avg"] > 0
        rows.append((name, ok, B["usd_mo"], C["usd_mo"], E["usd_mo"]))
        L.append(f"   {name:22s}: {'ok  ' if ok else 'FAIL'} | " + " | ".join(
            f"{q} {st[q]['n']} tr {st[q]['avg']:+.3f}R ${st[q]['usd_mo']:+.0f}/mo t {st[q]['td']:.2f} drop ${st[q]['dd']:,.0f}" for q in PER))
    nb_ = rows[1:]
    nok = sum(r[1] for r in nb_)
    med = [float(np.median([r[k] for r in nb_])) for k in (2, 3, 4)]
    ref = rows[0][2:]
    half = all(med[k] >= 0.5 * ref[k] for k in range(3))
    L.append("")
    L.append(f"Neighbours passing all three periods: {nok} of {len(nb_)}; median $/month {med[0]:+.0f} / {med[1]:+.0f} / {med[2]:+.0f} vs rule "
             f"{ref[0]:+.0f} / {ref[1]:+.0f} / {ref[2]:+.0f} -> {'ROBUST' if nok >= 8 and half else 'not robust'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
