"""Breakout Pro 4: pyramiding on the US100 / US500 breakout. Plan: results/VBO_PYRAMID_PLAN.md.

  python tools/vbo_pyramid.py   -> results/daytrade/vbo_pyramid.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS      # noqa: E402
from tools.vbo_exits import load, pstat      # noqa: E402

# variant: list of (add level in R, stop after this add in R from the first entry)
PLANS = {"BASE": [], "P1": [(1.0, 0.0)], "P2": [(1.0, 0.0), (2.0, 1.0)], "P3": [(0.5, -0.25)]}


def trade(x, u, pv, plan, spx=1.0, k=0.5):
    o, h, l, c = x["o"], x["h"], x["l"], x["c"]
    sp = x["sp"] * spx
    o0 = o[0]
    bl, sl = o0 + k * pv, o0 - k * pv
    hl, hs = np.flatnonzero(h + sp >= bl), np.flatnonzero(l <= sl)
    jl = hl[0] if len(hl) else 10 ** 9
    js = hs[0] if len(hs) else 10 ** 9
    if jl == js:
        return None
    d, j = (1, jl) if jl < js else (-1, js)
    j += 1
    if j >= len(o):
        return None
    px = o[j] + (sp[j] if d > 0 else 0.0)
    stop = max(px - 2 * u, o0) if d > 0 else min(px + 2 * u, o0 + sp[j])
    dist = abs(px - stop)
    if dist <= 0:
        return None
    entries = [px]
    nxt = 0

    def hit_stop(i, s):
        return (l[i] <= s) if d > 0 else (h[i] + sp[i] >= s)

    def stop_fill(i, s):
        return min(s, o[i]) if d > 0 else max(s, o[i] + sp[i])

    ex = None
    for i in range(j, len(o)):
        if hit_stop(i, stop):
            ex = stop_fill(i, stop)
            break
        while nxt < len(plan):
            lvl = px + d * plan[nxt][0] * dist
            touched = (h[i] + sp[i] >= lvl) if d > 0 else (l[i] <= lvl)
            if not touched:
                break
            fill = max(lvl, o[i] + sp[i]) if d > 0 else min(lvl, o[i])
            entries.append(fill)
            stop = px + d * plan[nxt][1] * dist
            nxt += 1
        if nxt and hit_stop(i, stop) and ex is None and len(entries) > 1:
            # conservative: an add and its new stop in the same minute -> stopped at the new stop
            if (d > 0 and l[i] <= stop) or (d < 0 and h[i] + sp[i] >= stop):
                ex = stop
                break
    if ex is None:
        ex = c[-1] + (sp[-1] if d < 0 else 0.0)
    pnl = sum((ex - e) * d for e in entries)
    return x["date"], pnl / dist, len(entries)


def main():
    L = ["BREAKOUT PRO 4 - pyramiding (dollars at $10 first risk; bot fill; XM spread)", ""]
    verdict = {}
    for sym in ("US100Cash", "US500Cash"):
        days, unit, prev = load(sym)
        L.append(f"== {sym}")
        res = {}
        for spx in (1.0, 2.0):
            for v, plan in PLANS.items():
                rows = [r for n, x in enumerate(days) if np.isfinite(unit[n]) and np.isfinite(prev[n]) and unit[n] > 0
                        and (r := trade(x, unit[n], prev[n], plan, spx)) is not None]
                T = pd.DataFrame(rows, columns=["date", "m", "units"])
                T = T[T.date >= "2017-01-01"].reset_index(drop=True)
                T["usd"] = 10 * T.m
                s = pstat(T)
                mo = T.groupby(T.date.dt.to_period("M")).usd.sum()
                eq = T.usd.cumsum()
                dd = (eq - eq.cummax()).min()
                res[(v, spx)] = dict(s=s, dd=dd, worst=T.usd.min(), mo=mo)
                L.append(f"  {'x2 spread ' if spx > 1 else ''}{v:5s} " + " | ".join(
                    f"{p} ${10 * s[p]['avg']:+.2f}/tr Sh {s[p]['sh']:.2f}" for p in PERIODS)
                    + f" | ${mo.mean():+.0f}/mo, best ${mo.max():+.0f}, worst ${mo.min():+.0f}, months up {100 * (mo > 0).mean():.0f}%,"
                      f" worst drop ${dd:.0f}, worst trade ${T.usd.min():.2f}, biggest ${T.usd.max():.0f}, days with adds {100 * (T.units > 1).mean():.0f}%")
        b, b2 = res[("BASE", 1.0)], res[("BASE", 2.0)]
        for v in ("P1", "P2", "P3"):
            r, r2 = res[(v, 1.0)], res[(v, 2.0)]
            ok = all(r["s"][p]["avg"] > b["s"][p]["avg"] and r["s"][p]["sh"] >= 0.9 * b["s"][p]["sh"] for p in PERIODS) \
                and r["dd"] >= 1.25 * b["dd"] and r["worst"] >= -15 \
                and all(r2["s"][p]["avg"] > b2["s"][p]["avg"] for p in PERIODS)
            verdict.setdefault(v, []).append(ok)
        L.append("")
    L.append("== verdict (US100, US500)")
    for v, x in verdict.items():
        L.append(f"   {v}: {x} -> {'PASS' if all(x) else 'fail'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/daytrade/vbo_pyramid.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
