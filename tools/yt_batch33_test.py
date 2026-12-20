"""YouTube hunt batch 33 (plan: results/yt_hunt/batch33_PLAN.md, written before testing)."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.daytrade_search as D          # noqa: E402
from tools.scalp_search import stats        # noqa: E402

def run(sym, fade=True):
    days, atr, prev_rng, sigma, L = D.load(sym)
    out = []
    for n in range(1, len(days)):
        p, x = days[n - 1], days[n]
        col = np.sign(p["c"][-1] - p["o"][0])
        rg = p["h"].max() - p["l"].min()
        if col == 0 or rg <= 0:
            continue
        d = int(-col if fade else col)
        stop_d = 0.5 * rg
        px = x["o"][0] + (x["sp"][0] if d > 0 else 0.0)
        stop, tgt = px - d * stop_d, px + d * 3 * stop_d
        r = None
        for j in range(len(x["o"])):
            lo, hi = (x["l"][j], x["h"][j]) if d > 0 else (x["l"][j] + x["sp"][j], x["h"][j] + x["sp"][j])
            if (d > 0 and lo <= stop) or (d < 0 and hi >= stop):
                r = -1.0; break
            if (d > 0 and hi >= tgt) or (d < 0 and lo <= tgt):
                r = 3.0; break
        if r is None:
            last = x["c"][-1] + (x["sp"][-1] if d < 0 else 0.0)
            r = (last - px) * d / stop_d
        out.append((x["date"], d, r))
    t = pd.DataFrame(out, columns=["date", "dir", "R"])
    return t[t.date >= "2017-01-01"]

lines, res = [], {}
for sym in ("US100Cash", "US500Cash", "US30Cash", "GER40Cash", "GOLD"):
    f, c = run(sym, True), run(sym, False)
    sf = stats(f.R.to_numpy(), f.date.to_numpy()); sc = stats(c.R.to_numpy(), c.date.to_numpy())
    h = len(f) // 2
    h1, h2 = f.R.iloc[:h].mean(), f.R.iloc[h:].mean()
    lg, sh = f[f.dir > 0].R.mean(), f[f.dir < 0].R.mean()
    ok = sf["td"] >= 3 and sf["avg"] >= sc["avg"] + 0.02 and h1 > 0 and h2 > 0
    yrs = f.groupby(f.date.dt.year).R.mean().round(2).to_dict()
    line = (f"{sym}: fade {sf['n']} trades, win {100*sf['win']:.0f}%, avg {sf['avg']:+.3f}R, per-day t {sf['td']:+.1f}, halves {h1:+.3f}/{h2:+.3f}, "
            f"longs {lg:+.3f} shorts {sh:+.3f} | follow-the-candle {sc['avg']:+.3f}R -> {'PASS' if ok else 'fail'}\n   by year {yrs}")
    print(line); lines.append(line)
    res[sym] = {"n": sf["n"], "avg": round(sf["avg"], 3), "td": round(sf["td"], 2), "follow": round(sc["avg"], 3), "pass": bool(ok)}
(ROOT / "results/yt_hunt/batch33_results.txt").write_text("\n".join(lines), encoding="utf-8")
(ROOT / "results/yt_hunt/batch33_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
