"""Round 74: catch the next wave after a pullback (swing-based), gold and BTC / ETH - chosen on 2017-22, finalists tried once.

Plan (written before any result): results/ROUND74_PLAN.md
    python tools/round74.py     -> results/round74/results.txt
"""
from __future__ import annotations

import copy
import itertools
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round71 as R71  # noqa: E402

R47, R32, R31, R30, R29, R28 = R71.R47, R71.R32, R71.R31, R71.R30, R71.R29, R71.R28
OUT = ROOT / "results/round74"
PER = R28.PER
GROUPS = {"GOLD": ["GOLD"], "CRYPTO": ["BTCUSD", "ETHUSD"]}
TFS = (15, 30, 60, 120)
IMPS = (3.0, 5.0)
RETS = {"SHALLOW": (0.236, 0.5), "DEEP": (0.382, 0.786)}
EXITS = ("MM", "R2", "T21")
SIDES = ("BOTH", "LONG")
MAXBARS = 240
NR = 20
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")


def waves(hi, lo, cl, atr, ok, imp, rmin, rmax):
    """Long-side wave / pullback / turn detector on bar arrays (lists). Returns (bar, PL, W) per signal."""
    n = len(cl)
    out = []
    L0, H1, state, PL, pli = lo[0], hi[0], 0, 0.0, 0
    for i in range(1, n):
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
        if depth >= rmin and i >= 3 and c > max(hi[i - 3], hi[i - 2], hi[i - 1]) and c < H1 and ok[i]:
            out.append((i, PL, W))
            L0, H1, state = PL, h, 0
    return out


def prep(m, minutes, gold):
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    a = R32.atr_bars(bh, bl, bc, 14)
    e21 = R71.ema(bc, 21)
    hr = pd.DatetimeIndex(tc - MIN).hour.to_numpy()
    ok = ~((hr >= 16) & (hr <= 18)) if gold else np.ones(len(bc), bool)
    ok[:300] = False
    P = {"last": last, "tc": tc, "a": a, "nb": len(bc), "brk21": {d: R71.next_true(((bc - e21) * d) < 0) for d in (1, -1)}, "sig": {}}
    H, Lw, C, A, K = bh.tolist(), bl.tolist(), bc.tolist(), a.tolist(), ok.tolist()
    Hs, Ls, Cs = (-bl).tolist(), (-bh).tolist(), (-bc).tolist()
    for imp in IMPS:
        for rn, (rmin, rmax) in RETS.items():
            P["sig"][(imp, rn, 1)] = [(k, pl, w) for k, pl, w in waves(H, Lw, C, A, K, imp, rmin, rmax)]
            P["sig"][(imp, rn, -1)] = [(k, -pl, w) for k, pl, w in waves(Hs, Ls, Cs, A, K, imp, rmin, rmax)]
    return P


def run(m, P, imp, rn, ex, side):
    last, tc, a, nb = P["last"], P["tc"], P["a"], P["nb"]
    sigs = [(k, 1, pl, w) for k, pl, w in P["sig"][(imp, rn, 1)]]
    if side == "BOTH":
        sigs += [(k, -1, pl, w) for k, pl, w in P["sig"][(imp, rn, -1)]]
    sigs.sort()
    out, busy = [], -1
    for k, d, pl, w in sigs:
        j = last[k] + 1
        if j >= m.n - 2 or j <= busy or k + 1 >= nb:
            continue
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        stop = pl - d * 0.25 * a[k]
        if (px - stop) * d < 0.5 * a[k]:
            stop = px - d * 0.5 * a[k]
        risk = (px - stop) * d
        cap = min(k + MAXBARS, nb - 1)
        if ex == "T21":
            q = min(int(P["brk21"][d][k + 1]), cap)
            end = min(last[q] + 1, m.n - 1)
            if end <= j:
                continue
            x, fill = R30.held(m, j, d, px, risk, end)
            tm = 0.0
        else:
            tgt = pl + d * w if ex == "MM" else px + d * 2 * risk
            if (tgt - px) * d <= 0:
                continue
            end = min(last[cap] + 1, m.n - 1)
            x, fill = R31.bracket2(m, j, d, px, stop, tgt, end)
            tm = (tgt - px) * d / risk
        busy = x
        out.append((tc[k], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, risk), m.t[x], risk / px, tm))
    return out


def rand_copies(m, tr, rng):
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    rd = []
    for (T, tj, d, R, tx, ratio, tm) in tr:
        if not (b0 <= T < b1):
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
                e = max(m.idx_at(m.t[jj] + dur), jj + 1)
                p = m.o[jj] + (m.sp[jj] if d > 0 else 0.0)
                r = ratio * p
                if tm > 0:
                    x, fill = R31.bracket2(m, jj, d, p, p - d * r, p + d * tm * r, e)
                else:
                    x, fill = R30.held(m, jj, d, p, r, e)
                vals[q] = R30.rvalue(m, jj, x, d, p, fill, r)
                break
        rd.append(vals)
    return np.array(rd).reshape(-1, NR)


def arr(tr):
    tr = sorted(tr, key=lambda x: x[0])
    return (np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]"), np.array([x[3] for x in tr], float))


def main():
    pst = R28.pst
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    L = ["Round 74: catch the next wave after a pullback (plan: results/ROUND74_PLAN.md). Today's XM costs; 1R = entry - stop "
         "(0.25 ATR beyond the pullback low); $ = R x $33.", ""]
    keep = {}
    for g, syms in GROUPS.items():
        MK = {s: R29.Mkt(s) for s in syms}
        for s in syms:
            R29._V.pop(s, None)
        rows, trades, PPs = [], {}, {}
        for tf in TFS:
            PP = {s: prep(MK[s], tf, g == "GOLD") for s in syms}
            PPs[tf] = PP
            for imp, rn, ex, side in itertools.product(IMPS, RETS, EXITS, SIDES):
                key = (tf, imp, rn, ex, side)
                tr = {s: run(MK[s], PP[s], imp, rn, ex, side) for s in syms}
                trades[key] = tr
                T, R = arr(sum(tr.values(), []))
                st = {p: pst(T, R, *PER[p]) for p in PER}
                st["coins"] = sum(1 for s in syms if pst(*arr(tr[s]), *PER["BUILD"]).get("avg", -1) > 0)
                rows.append((key, st))
            print(f"{g} {tf}-minute done ({time.time() - t0:.0f}s)", flush=True)

        def name(k):
            return f"{k[0]}m wave {k[1]:g} ATR {k[2]} exit={k[3]} {k[4]}"

        nb_pos = sum(1 for _, st in rows if st["BUILD"].get("avg", -1) > 0)
        qual = [(k, st) for k, st in rows if st["BUILD"].get("n", 0) >= 100 and st["BUILD"]["avg"] >= 0.10 and st["BUILD"]["td"] >= 3.0
                and st["BUILD"]["yrs_up"] >= 4 and st["coins"] == len(syms)]
        L.append(f"== {g} ==")
        L.append(f"A. Selection on 2017-22 only: {nb_pos} of {len(rows)} versions positive; {len(qual)} qualify.")
        L.append("   Top 10 by 2017-22 t (2017-22 numbers only):")
        for k, st in sorted(rows, key=lambda r: -np.nan_to_num(r[1]["BUILD"].get("td", -9), nan=-9))[:10]:
            B = st["BUILD"]
            L.append(f"      {name(k):44s}: {B.get('n', 0):5d} trades, win {B.get('win', 0):.0%}, avg {B.get('avg', np.nan):+.3f}R, "
                     f"${B.get('usd_mo', 0):+.0f}/month, t {B.get('td', np.nan):.2f}, years up {B.get('yrs_up', 0)}/{B.get('yrs', 0)}, "
                     f"markets up {st['coins']}/{len(syms)}")
        fin = sorted(qual, key=lambda r: -r[1]["BUILD"]["td"])[:3]
        L.append(f"B. Finalists ({len(fin)}), one try on 2023-24 and 2025-26:")
        rng = np.random.default_rng(74)
        for k, st in fin:
            trs = trades[k]
            RD = np.vstack([rand_copies(MK[s], trs[s], rng) for s in syms])
            T, R = arr(sum(trs.values(), []))
            draws = np.array([np.nanmean(RD[np.arange(len(RD)), rng.integers(0, NR, len(RD))]) for _ in range(200)])
            bm = (T >= np.datetime64(PER["BUILD"][0])) & (T < np.datetime64(PER["BUILD"][1]))
            beat = float((draws < R[bm].mean()).mean())
            xt = []
            for s in syms:
                m15 = copy.copy(MK[s])
                m15.sp = MK[s].sp * 1.5
                xt += run(m15, prep(m15, k[0], g == "GOLD"), k[1], k[2], k[3], k[4])
            Tx, Rx = arr(xt)
            xb, xc = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"])
            Cc, E = st["CHECK"], st["EXAM"]
            g1 = beat >= 0.95
            g2 = g1 and Cc.get("n", 0) >= 3 and Cc["avg"] > 0 and Cc["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
            g3 = g2 and E.get("n", 0) >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
            if g3:
                keep[(g,) + k] = trs
            hold = np.median([(np.datetime64(x[4], "ns") - np.datetime64(x[1], "ns")) / np.timedelta64(1, "h") for x in sum(trs.values(), [])])
            L.append(f"   {name(k)}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; random copies "
                     f"{np.nanmean(draws):+.3f}R (beat {beat:.0%}); x1.5 {xb.get('avg', np.nan):+.3f} / {xc.get('avg', np.nan):+.3f}; "
                     f"median hold {hold:.1f} h")
            for p in PER:
                s_ = st[p]
                L.append(f"        {p}: {s_.get('n', 0)} trades, win {s_.get('win', 0):.0%}, avg {s_.get('avg', np.nan):+.3f}R, "
                         f"${s_.get('usd_mo', 0):+.0f}/month, t {s_.get('td', np.nan):.2f}, years up {s_.get('yrs_up', 0)}/{s_.get('yrs', 0)}, "
                         f"worst drop ${s_.get('dd', 0):,.0f}")
        for p in ("CHECK", "EXAM"):
            pos = sum(1 for _, st in rows if st[p].get("avg", -1) > 0)
            posq = sum(1 for _, st in qual if st[p].get("avg", -1) > 0)
            L.append(f"C. {p}: {pos} of {len(rows)} versions positive; of the {len(qual)} that qualified, {posq} positive.")
        L.append("")
        del MK, PPs
    with open(OUT / "passed_trades.pkl", "wb") as f:
        pickle.dump(keep, f)
    L.append(f"Summary: {len(keep)} finalist(s) pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
