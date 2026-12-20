"""Robustness of the US100 volatility breakout, stop at the open (results/daytrade/vbo_robust.txt)."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.daytrade_search as D        # noqa: E402
from tools.scalp_search import stats       # noqa: E402

DAYS = {}
def get(sym):
    if sym not in DAYS:
        DAYS[sym] = D.load(sym)
    return DAYS[sym]

def run(sym="US100Cash", k=0.5, spread_x=1.0, bot_fill=False, side=0):
    days, atr, prev, sigma, L = get(sym)
    out = []
    for n, x in enumerate(days):
        if not (np.isfinite(atr[n]) and np.isfinite(prev[n])) or atr[n] <= 0:
            continue
        sp = x["sp"] * spread_x
        unit, o0 = 0.5 * atr[n], x["o"][0]
        bl, sl = o0 + k * prev[n], o0 - k * prev[n]
        hl = np.flatnonzero(x["h"] + sp >= bl); hs = np.flatnonzero(x["l"] <= sl)
        jl = hl[0] if len(hl) else 10**9; js = hs[0] if len(hs) else 10**9
        if jl == js:
            continue
        d, j = (1, jl) if jl < js else (-1, js)
        if side and d != side:
            continue
        if bot_fill:                       # market order at the next minute's open after the touch
            j += 1
            if j >= len(x["o"]):
                continue
            px = x["o"][j] + (sp[j] if d > 0 else 0.0)
        else:
            px = max(bl, x["o"][j] + sp[j]) if d > 0 else min(sl, x["o"][j])
        stop = max(px - 2 * unit, o0) if d > 0 else min(px + 2 * unit, o0 + sp[j])
        dist = abs(px - stop)
        if dist <= 0:
            continue
        pnl = None
        for i in range(j + 1, len(x["o"])):
            if d > 0 and x["l"][i] <= stop: pnl = min(stop, x["o"][i]) - px; break
            if d < 0 and x["h"][i] + sp[i] >= stop: pnl = px - max(stop, x["o"][i] + sp[i]); break
        if pnl is None:
            pnl = (x["c"][-1] + (sp[-1] if d < 0 else 0.0) - px) * d
        out.append((x["date"], d, pnl / dist))
    t = pd.DataFrame(out, columns=["date", "dir", "m"])
    return t[t.date >= "2017-01-01"]

def line(lab, t):
    s = stats(t.m.to_numpy(), t.date.to_numpy())
    yr = t.groupby(t.date.dt.year).m.mean()
    return f"{lab}: {s['n']} trades, avg {s['avg']:+.3f} x risk, per-day t {s['td']:+.1f}, months up {100*s['mo_pos']:.0f}%, years up {int((yr>0).sum())}/{len(yr)}"

L_ = []
base = run()
L_.append(line("BASE US100 k 0.5 stop@open 2017-2026", base))
L_.append("   by year: " + ", ".join(f"{y} {v:+.2f}" for y, v in base.groupby(base.date.dt.year).m.mean().items()))
for k in (0.3, 0.4, 0.6, 0.7):
    L_.append(line(f"k {k}", run(k=k)))
L_.append(line("spread x2", run(spread_x=2.0)))
L_.append(line("bot fill (next minute open after the touch)", run(bot_fill=True)))
L_.append(line("bot fill + spread x2", run(bot_fill=True, spread_x=2.0)))
L_.append(line("longs only", run(side=1)))
L_.append(line("shorts only", run(side=-1)))
for s in ("US500Cash", "US30Cash", "GER40Cash"):
    L_.append(line(f"same rule on {s}", run(sym=s)))
txt = "\n".join(L_); print(txt)
(ROOT / "results/daytrade/vbo_robust.txt").write_text(txt, encoding="utf-8")
