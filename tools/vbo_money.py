"""Money per month for the US100 volatility breakout (k 0.5) at 2% risk with real stop distances and XM's min lot."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.daytrade_search as D        # noqa: E402

def trades(stop_open):
    days, atr, prev, sigma, L = D.load("US100Cash")
    out = []
    for n, x in enumerate(days):
        if not (np.isfinite(atr[n]) and np.isfinite(prev[n])) or atr[n] <= 0:
            continue
        unit, o0 = 0.5 * atr[n], x["o"][0]
        bl, sl = o0 + 0.5 * prev[n], o0 - 0.5 * prev[n]
        hl = np.flatnonzero(x["h"] + x["sp"] >= bl); hs = np.flatnonzero(x["l"] <= sl)
        jl = hl[0] if len(hl) else 10**9; js = hs[0] if len(hs) else 10**9
        if jl == js:
            continue
        d, j = (1, jl) if jl < js else (-1, js)
        px = max(bl, x["o"][j] + x["sp"][j]) if d > 0 else min(sl, x["o"][j])
        stop = px - d * 2 * unit
        if stop_open:
            stop = max(stop, o0) if d > 0 else min(stop, o0 + x["sp"][j])
        dist = abs(px - stop)
        pnl = None
        for i in range(j + 1, len(x["o"])):
            if d > 0 and x["l"][i] <= stop: pnl = min(stop, x["o"][i]) - px; break
            if d < 0 and x["h"][i] + x["sp"][i] >= stop: pnl = px - max(stop, x["o"][i] + x["sp"][i]); break
        if pnl is None:
            last = x["c"][-1] + (x["sp"][-1] if d < 0 else 0.0)
            pnl = (last - px) * d
        out.append((x["date"], d, pnl, dist))
    return pd.DataFrame(out, columns=["date", "dir", "pnl", "dist"])

def account(t, start, risk=0.02, per_pt_lot=1.0, vmin=0.1, step=0.1):
    eq, rows = start, []
    for _, r in t.iterrows():
        want = eq * risk
        lots = np.floor(want / (r.dist * per_pt_lot) / step) * step
        if lots < vmin:
            lots = vmin if vmin * r.dist * per_pt_lot <= 1.5 * want else 0
        p = lots * r.pnl * per_pt_lot
        eq += p
        rows.append((r.date, p, lots > 0))
    s = pd.DataFrame(rows, columns=["date", "p", "traded"]).set_index("date")
    mo = s.p.resample("ME").sum()
    return eq, mo, s.traded.mean()

lines = []
for so in (False, True):
    t = trades(so)
    t = t[t.date >= "2021-01-01"]
    t["m"] = t.pnl / t.dist
    lab = "stop at the open" if so else "2R disaster stop only"
    lines.append(f"US100 volatility breakout k 0.5, {lab}, 2021-01 -> 2026-11: {len(t)} trades ({len(t)/71:.1f} a month), "
                 f"avg {t.m.mean():+.3f} x risk, win {100*(t.m>0).mean():.0f}%, median stop {t.dist.median():.0f} points")
    for start in (500, 1000, 2500, 5000):
        # fixed-size view: risk stays 2% of the START (no compounding) -> plain $ per month
        eq, mo, tr = account(t, start, risk=0.02)
        flat = (t.m * start * 0.02)
        moflat = flat.groupby(t.date.dt.to_period("M")).sum()
        lines.append(f"   start ${start:,}: fixed 2% of start -> average ${moflat.mean():,.0f}/month, median ${moflat.median():,.0f}, "
                     f"worst month ${moflat.min():,.0f}, months up {100*(moflat>0).mean():.0f}% | compounding 2% -> ${start:,} became ${eq:,.0f}"
                     f" (traded {100*tr:.0f}% of signals with the min lot)")
txt = "\n".join(lines); print(txt)
(ROOT / "results/daytrade/vbo_money.txt").write_text(txt, encoding="utf-8")
