"""Gold Trend Rider (plan: results/GOLD_TREND_RIDER_PLAN.md, written before any result).

  python tools/gold_trend_rider.py   -> results/gold_trend_rider.txt
"""
from __future__ import annotations

import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402
from tools.gold_web import load_m1, bars, atr, ema, roll_weights, SWL, SWS, SWAP_REF   # noqa: E402

GRID = list(product((0.5, 1.0, 1.5), ("now", "turn"), (3.0, 5.0), ("long", "both")))


def prepare():
    b = bars(load_m1("GOLD"), "1h")
    c = b.c
    b["atr"] = atr(b)
    b["e20"], b["e400"] = ema(c, 20), ema(c, 400)
    mom = c > c.shift(480)
    b["regL"] = (c > b.e400) & mom
    b["regS"] = (c < b.e400) & ~mom
    b["low6"], b["high6"] = b.l.rolling(6).min(), b.h.rolling(6).max()
    hr = (b.index + pd.Timedelta(hours=1)).hour
    b["okhr"] = (hr >= 3) & (hr <= 12)
    return b


def run(b, k, trig, m, side, sx=1.0, random_entry=False, seed=0):
    o, h, l, c, sp = (b[x].to_numpy(float) for x in ("o", "h", "l", "c", "sp"))
    A, e20, e400 = b.atr.to_numpy(), b.e20.to_numpy(), b.e400.to_numpy()
    regL, regS, okhr = b.regL.to_numpy(), b.regS.to_numpy(), b.okhr.to_numpy()
    low6, high6 = b.low6.to_numpy(), b.high6.to_numpy()
    rw = roll_weights(b.index)
    sp = sp * sx
    N = len(c)
    rng = np.random.default_rng(seed)
    out = []
    i = 500
    while i < N - 2:
        d = 0
        if okhr[i] and np.isfinite(A[i]) and A[i] > 0:
            if regL[i] and (c[i] <= e20[i] - k * A[i] if not random_entry else rng.random() < 0.02):
                d = 1
            elif side == "both" and regS[i] and (c[i] >= e20[i] + k * A[i] if not random_entry else rng.random() < 0.02):
                d = -1
        if not d:
            i += 1
            continue
        s = i
        if trig == "turn" and not random_entry:
            s = None
            for j in range(i + 1, min(i + 7, N - 2)):
                if (d > 0 and not regL[j]) or (d < 0 and not regS[j]):
                    break
                if (d > 0 and c[j] > h[j - 1]) or (d < 0 and c[j] < l[j - 1]):
                    s = j
                    break
            if s is None:
                i += 1
                continue
        e = s + 1
        px = o[e] + (sp[e] if d > 0 else 0.0)
        a = A[s]
        raw = (px - (low6[s] - 0.5 * a)) if d > 0 else ((high6[s] + 0.5 * a) - px)
        dist = min(max(raw, 1.0 * a), 3.0 * a)
        stop = px - d * dist
        best = px
        ex, xi = None, None
        for q in range(e, min(e + 240, N - 1)):
            if d > 0 and l[q] <= stop:
                ex, xi = (min(stop, o[q]) if q > e else stop), q
                break
            if d < 0 and h[q] + sp[q] >= stop:
                ex, xi = (max(stop, o[q] + sp[q]) if q > e else stop), q
                break
            if (d > 0 and c[q] < e400[q]) or (d < 0 and c[q] > e400[q]):
                ex, xi = o[q + 1] + (sp[q + 1] if d < 0 else 0.0), q + 1
                break
            best = max(best, c[q]) if d > 0 else min(best, c[q])
            trail = best - d * m * a
            stop = max(stop, trail) if d > 0 else min(stop, trail)
        if ex is None:
            xi = min(e + 239, N - 1)
            ex = c[xi] + (sp[xi] if d < 0 else 0.0)
        nights = rw[xi] - rw[e]
        pnl = (ex - px) * d + nights * (SWL if d > 0 else SWS) * px / SWAP_REF
        out.append((b.index[e].normalize(), d, pnl / dist, nights, xi - e))
        i = xi + 1
    t = pd.DataFrame(out, columns=["date", "dir", "m", "nights", "bars"])
    return t[t.date >= "2017-01-01"].reset_index(drop=True)


def cut(t, p):
    a, b_ = PERIODS[p]
    return t[(t.date >= a) & (t.date < b_)]


def st(t):
    return stats(t.m.to_numpy(float), t.date.to_numpy()) if len(t) >= 20 else {"n": len(t)}


def fmt(s):
    if s.get("n", 0) < 20:
        return f"n {s.get('n', 0)}"
    return f"n {s['n']} avg {s['avg']:+.3f}R t {s['td']:+.1f} win {100 * s['win']:.0f}% yrs {s['yrs_pos']}/{s['yrs']} months up {100 * s['mo_pos']:.0f}%"


def main():
    b = prepare()
    L, best, bt = [], None, -99
    for k, trig, m, side in GRID:
        t = run(b, k, trig, m, side)
        sb = st(cut(t, "build"))
        L.append(f"BUILD k {k} {trig} trail {m} {side}: {fmt(sb)}")
        if sb.get("td", -99) > bt:
            best, bt = (k, trig, m, side), sb["td"]
    k, trig, m, side = best
    t = run(b, k, trig, m, side)
    sb, sc, se = (st(cut(t, p)) for p in ("build", "check", "exam"))
    g1 = sb.get("n", 0) >= 150 and sb.get("avg", -1) >= 0.10 and sb.get("td", 0) >= 2.5 and sb.get("yrs_pos", 0) >= 4
    g2 = sc.get("avg", -1) > 0 and sc.get("td", 0) >= 1
    L.append(f"CHOSEN k {k} {trig} trail {m} {side}")
    L.append(f"G1 BUILD {fmt(sb)} -> {'pass' if g1 else 'FAIL'}")
    L.append(f"G2 CHECK {fmt(sc)} -> {'pass' if g2 else 'FAIL'}")
    t2 = run(b, k, trig, m, side, sx=2.0)
    rnd = pd.concat([run(b, k, trig, m, side, random_entry=True, seed=s_) for s_ in range(20)])
    rp = {p: cut(rnd, p).m.mean() for p in PERIODS}
    L.append(f"EXAM 2025-26 {fmt(se)} | double spread exam {cut(t2, 'exam').m.mean():+.3f}, all {t2.m.mean():+.3f}")
    L.append("random entries in the same regime, same exits (20 seeds): " + " ".join(f"{p} {v:+.3f}" for p, v in rp.items()))
    beats = all(cut(t, p).m.mean() > rp[p] for p in PERIODS)
    g3 = se.get("avg", -1) > 0 and se.get("td", 0) >= 1.5 and se.get("mo_pos", 0) >= 0.5 and cut(t2, "exam").m.mean() > 0 and beats
    L.append(f"G3 -> {'PASS' if (g1 and g2 and g3) else 'FAIL'} (beats random in every period: {beats})")
    mo = t.groupby(t.date.dt.to_period("M")).m.sum() * 10
    L.append(f"trades/month {len(t) / max(1, t.date.dt.to_period('M').nunique()):.1f}, avg hold {t.bars.mean():.0f} hours, swap nights "
             f"{t.nights.mean():.1f}; $500 at $10 a trade 2017-26: average ${mo.mean():+.1f}/month, worst ${mo.min():+.0f}, best ${mo.max():+.0f}")
    yrs = t.groupby(t.date.dt.year).m.agg(["count", "mean"]).round(3)
    L.append("by year: " + " ".join(f"{y}:{r['mean']:+.3f}({int(r['count'])})" for y, r in yrs.iterrows()))
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/gold_trend_rider.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
