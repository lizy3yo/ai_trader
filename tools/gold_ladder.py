"""Gold breakout ladder (plan: results/GOLD_LADDER_PLAN.md, written before any result).

  python tools/gold_ladder.py   -> results/gold_ladder.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402

E = json.loads((ROOT / "data/gold_econ.json").read_text())
SWL = E["swap_long_points"] * E["point"]
RUNGS = (60, 120, 240, 360, 480)
LADDERS = {"A": (360,), "B": (240, 360), "C": (120, 240, 360), "D": (60, 120, 240, 360), "E": (120, 240, 360, 480)}


def hourly():
    d = pd.read_csv(ROOT / "data/m1/gold_m1.csv", parse_dates=["time"])
    d = d[d.time >= "2016-01-01"].set_index("time")          # server time, as the bot sees it
    d["sp"] = d.spread.astype(float) * float(E["point"])
    g = d.resample("1h")
    b = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(), "sp": g.sp.first(),
                      "n": g.close.count()}).dropna()
    b = b[b.n >= 20].drop(columns="n")
    pc = b.c.shift(1)
    b["atr"] = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    b["e400"] = b.c.ewm(span=400, adjust=False).mean()
    return b


def server_rolls(idx):
    """cumulative swap nights at each bar: rollover at server midnight; Thu 00:00 (Wed night) x3; Sun / Mon 00:00 none."""
    days = pd.date_range(idx.min().normalize(), idx.max().normalize() + pd.Timedelta(days=1), freq="D")
    w = np.select([days.dayofweek == 3, days.dayofweek.isin([6, 0])], [3.0, 0.0], 1.0)
    cw = np.cumsum(w)
    pos = np.searchsorted(days.values, np.asarray(idx, dtype="datetime64[ns]"), side="right") - 1
    return cw[pos]


def run(b, L, sx=1.0, random_p=None, seed=0):
    o, h, l, c, sp, A, e4 = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "sp", "atr", "e400"))
    sp = sp * sx
    hh = b.h.shift(1).rolling(L).max().to_numpy()
    idx = b.index
    hr, wd = idx.hour.to_numpy(), idx.dayofweek.to_numpy()
    rw = server_rolls(idx)
    sess = (hr >= 9) & (hr < 23)
    fri_close = (wd == 4) & (hr >= 21)
    rng = np.random.default_rng(seed)
    N, out, i, cool = len(c), [], 2000, -1
    while i < N - 2:
        if i <= cool or not sess[i] or fri_close[i] or wd[i] >= 5 or not np.isfinite(A[i]) or not np.isfinite(hh[i]):
            i += 1
            continue
        if random_p is not None:
            sig = c[i] > e4[i] and rng.random() < random_p and not fri_close[i]
        else:
            sig = c[i] > hh[i] and c[i - 1] <= hh[i - 1] and c[i] > e4[i]
        if not sig:
            i += 1
            continue
        e = i + 1
        px = o[e] + sp[e]
        dist = 3 * A[i]
        stop, tgt = px - dist, px + 5 * A[i]
        ex, xi = None, None
        for k in range(e, N):
            if l[k] <= stop:
                ex, xi = (min(stop, o[k]) if k > e else stop), k
                break
            if h[k] >= tgt:
                ex, xi = (max(tgt, o[k]) if k > e else tgt), k
                break
        if ex is None:
            break
        pnl = ex - px + (rw[xi] - rw[e]) * SWL * px / 4070.0          # swap scaled to the price (bot convention)
        out.append((idx[e].normalize(), pnl / dist))
        cool, i = xi + 3, xi + 1
    t = pd.DataFrame(out, columns=["date", "m"])
    return t[t.date >= "2017-01-01"].reset_index(drop=True)


def cut(t, p):
    a, b_ = PERIODS[p]
    return t[(t.date >= a) & (t.date < b_)]


def st(t):
    return stats(t.m.to_numpy(float), t.date.to_numpy()) if len(t) >= 20 else {"n": len(t)}


def money(t):
    mo = t.groupby(t.date.dt.to_period("M")).m.sum() * 10
    full = pd.period_range("2017-01", t.date.max().to_period("M"), freq="M")
    mo = mo.reindex(full, fill_value=0.0)
    return mo.mean(), mo.min(), mo.max(), (mo > 0).mean()


def main():
    b = hourly()
    L_ = []
    T = {L: run(b, L) for L in RUNGS}
    T2 = {L: run(b, L, sx=2.0) for L in RUNGS}
    rnd = {L: pd.concat([run(b, L, random_p=len(T[L]) / max(1, (b.index >= "2017-01-01").sum()) * 3, seed=s) for s in range(10)])
           for L in RUNGS}
    for L in RUNGS:
        t = T[L]
        per = {p: cut(t, p).m.mean() for p in PERIODS}
        rp = {p: cut(rnd[L], p).m.mean() for p in PERIODS}
        s = st(t)
        ok = all(per[p] > 0 and per[p] > rp[p] for p in PERIODS)
        mo = len(t) / max(1, t.date.dt.to_period("M").nunique())
        L_.append(f"rung {L:3d}h: {s['n']} trades ({mo:.1f}/month) win {100 * s['win']:.0f}% avg {s['avg']:+.3f}R t {s['td']:+.1f} | "
                  f"build {per['build']:+.3f} check {per['check']:+.3f} exam {per['exam']:+.3f} | random longs "
                  + " ".join(f"{rp[p]:+.3f}" for p in PERIODS) + f" | double spread {T2[L].m.mean():+.3f}"
                  + ("" if L == 360 else f" -> {'new rung PASSES' if ok else 'new rung fails'}"))
    best, bt = None, -99
    for name, rs in LADDERS.items():
        t = pd.concat([T[r] for r in rs])
        sb = st(cut(t, "build"))
        avg, worst, top, up = money(t)
        L_.append(f"ladder {name} {rs}: build t {sb['td']:+.1f} avg {sb['avg']:+.3f} | check {cut(t, 'check').m.mean():+.3f} exam "
                  f"{cut(t, 'exam').m.mean():+.3f} | $500 at $10 a trade per rung, 2017-26: ${avg:+.1f}/month, worst ${worst:+.0f}, "
                  f"best ${top:+.0f}, months up {100 * up:.0f}%")
        if sb["td"] > bt:
            best, bt = name, sb["td"]
    rs = LADDERS[best]
    t = pd.concat([T[r] for r in rs])
    t2 = pd.concat([T2[r] for r in rs])
    sb, sc, se = st(cut(t, "build")), st(cut(t, "check")), st(cut(t, "exam"))
    a_avg, a_worst, _, _ = money(T[360])
    avg, worst, _, _ = money(t)
    ok = (sb["td"] >= 3 and sb["yrs_pos"] >= 4 and sc["avg"] > 0 and se["avg"] > 0 and se["td"] >= 1.5 and t2.m.mean() > 0
          and avg > a_avg and worst >= 2 * a_worst)
    L_.append(f"CHOSEN ladder {best} {rs}: build t {sb['td']:+.1f} yrs {sb['yrs_pos']}/6 | check {sc['avg']:+.3f} (t {sc['td']:+.1f}) | "
              f"exam {se['avg']:+.3f} (t {se['td']:+.1f}, months up {100 * se['mo_pos']:.0f}%) | double spread {t2.m.mean():+.3f} | "
              f"${avg:+.1f}/month vs ladder A ${a_avg:+.1f}, worst ${worst:+.0f} vs ${a_worst:+.0f} -> {'PASS' if ok else 'FAIL'}")
    txt = "\n".join(L_)
    print(txt)
    (ROOT / "results/gold_ladder.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
