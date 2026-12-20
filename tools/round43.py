"""Round 43: Market Profile 80% rule (open outside yesterday's value area, re-enter, travel to the other side).

Plan (written before any result): results/ROUND43_PLAN.md
    python tools/round43.py trade      -> results/round43/<tag>/trades_<SYM>.pkl (R28_SPX=1.5 / R27_MODE=net for checks)
    python tools/round43.py report     -> results/round43/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round42 as R42  # noqa: E402

R31, R30, R29, R28 = R42.R31, R42.R30, R42.R29, R42.R28
OUT = ROOT / "results/round43"
MARKETS, GROUPS, PER, TAG = R28.MARKETS, R28.GROUPS, R28.PER, R28.TAG
RULES = ("R2", "R1")
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
HOUR = np.timedelta64(1, "h")
NR = 20


def value_area(tp, v, a):
    if len(tp) < 100 or v.sum() <= 0:
        return None
    w = a / 50
    lo = tp.min()
    b = ((tp - lo) / w).astype(int)
    vol = np.bincount(b, weights=v)
    poc = int(np.argmax(vol))
    i0 = i1 = poc
    tot, cur = vol.sum(), vol[poc]
    while cur < 0.7 * tot:
        up = vol[i1 + 1] if i1 + 1 < len(vol) else -1
        dn = vol[i0 - 1] if i0 - 1 >= 0 else -1
        if up < 0 and dn < 0:
            break
        if up >= dn:
            i1 += 1
            cur += up
        else:
            i0 -= 1
            cur += dn
    return lo + i0 * w, lo + (i1 + 1) * w


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    v = R29._V.pop(sym)
    tp = (m.h + m.l + m.c) / 3
    rng = np.random.default_rng(4300 + MARKETS.index(sym))
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    res, rand = {r: [] for r in RULES}, {r: [] for r in RULES}
    for k in range(1, len(m.cut)):
        a = m.atr[k]
        if not np.isfinite(a):
            continue
        va = value_area(tp[m.cut[k - 1]:m.ends[k - 1]], v[m.cut[k - 1]:m.ends[k - 1]], a)
        if va is None:
            continue
        VAL, VAH = va
        r0, r1 = m.cut[k], m.ends[k] - 1
        op = m.o[r0]
        if VAL <= op <= VAH:
            continue
        d = -1 if op > VAH else 1
        lim = int(np.searchsorted(m.t, m.t[r0] + 12 * HOUR))
        half = np.flatnonzero((m.mins[r0:min(lim, r1)] % 30) == 29) + r0           # 30-minute closes
        inside = (m.c[half] > VAL) & (m.c[half] < VAH)
        for rule in RULES:
            need = 2 if rule == "R2" else 1
            run, sig = 0, None
            for q, ok in zip(half, inside):
                run = run + 1 if ok else 0
                if run >= need:
                    sig = q
                    break
            if sig is None or sig + 1 >= r1:
                continue
            j = sig + 1
            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
            stop = (VAL - 0.25 * a - m.sp[j]) if d > 0 else (VAH + 0.25 * a + 2 * m.sp[j])
            tgt = VAH if d > 0 else VAL
            risk = (px - stop) * d
            if risk < 3 * m.sp[j] or (tgt - px) * d < 0.5 * risk:
                continue
            x, fill = R31.bracket2(m, j, d, px, stop, tgt, r1)
            Rv = R30.rvalue(m, j, x, d, px, fill, risk)
            res[rule].append((m.t[r0], m.t[j], d, Rv, m.t[x], risk / a))
            if TAG == "today" and b0 <= m.t[r0] < b1:
                vals = np.full(NR, np.nan)
                dur = m.t[r1] - m.t[j]
                for qq in range(NR):
                    for _ in range(6):
                        off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                        tt = m.t[j] + off * DAY
                        j2 = int(np.searchsorted(m.t, tt))
                        if j2 >= m.n - 2 or abs(m.t[j2] - tt) > 2 * MIN:
                            continue
                        a2 = m.atr[m.di[j2]]
                        e2 = m.idx_at(m.t[j2] + dur)
                        if not np.isfinite(a2) or e2 <= j2:
                            continue
                        p2 = m.o[j2] + (m.sp[j2] if d > 0 else 0.0)
                        r2 = risk / a * a2
                        x2, f2 = R31.bracket2(m, j2, d, p2, p2 - d * r2, p2 + d * abs(tgt - px) / a * a2, e2)
                        vals[qq] = R30.rvalue(m, j2, x2, d, p2, f2, r2)
                        break
                rand[rule].append(vals)
            else:
                rand[rule].append(None)
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k} {len(x)}" for k, x in res.items()), flush=True)
    return sym


def load_tag(tag):
    return {s: pickle.load(open(OUT / tag / f"trades_{s}.pkl", "rb")) for s in MARKETS if (OUT / tag / f"trades_{s}.pkl").exists()}


def report():
    pst = R28.pst
    rng = np.random.default_rng(43)
    main, x15, net = load_tag("today"), load_tag("today_x1.5"), load_tag("net")
    L = ["Round 43: Market Profile 80% rule (plan: results/ROUND43_PLAN.md). Today's XM costs; 1R = the distance to the stop; "
         "$ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    npass = 0
    for g in GROUPS:
        for rule in RULES:
            T, R, S, RD = R30.pooled(main, g, rule, with_rand=True)
            Tx, Rx, _, _ = R30.pooled(x15, g, rule)
            Tn, Rn, _, _ = R30.pooled(net, g, rule) if net else (T, R * np.nan, None, None)
            st = {p: pst(T, R, *PER[p]) for p in PER}
            xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
            mk = [pst(T[S == s], R[S == s], *PER["BUILD"]) for s in GROUPS[g]]
            mk_pos = sum(1 for x in mk if x["n"] >= 3 and x["avg"] > 0)
            idx = [i for i in range(len(RD)) if RD[i] is not None]
            beat = ravg = np.nan
            if len(idx) >= 3:
                Aa = np.array([RD[i] for i in idx])
                draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
                beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
            B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
            need = {"FX": 4, "GOLD": 1, "CRYPTO": 2}[g]
            g1 = (B["n"] >= 100 and B["avg"] >= 0.05 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos >= need and beat >= 0.95) \
                if B["n"] >= 3 else False
            g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
            g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
            npass += g3
            L.append(f"   {g:6s} {rule}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; markets up "
                     f"{mk_pos}/{len(GROUPS[g])}; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {f(xb, 'avg', '+.3f')} / "
                     f"{f(xc, 'avg', '+.3f')}; old spreads 2017-22 {f(old, 'avg', '+.3f')}")
            for p in PER:
                s = st[p]
                L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                         f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}")
    L.append("")
    L.append(f"Summary: {npass} of 6 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "trade":
        t0 = time.time()
        with Pool(3) as p:
            for _ in p.imap_unordered(trade, MARKETS):
                pass
        print(f"trade [{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
