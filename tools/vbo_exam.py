"""Watch-item exam for the volatility breakout (plan: results/DAYTRADE_SEARCH_PLAN.md, amendment 2026-11-27)."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.daytrade_search as D            # noqa: E402
from tools.scalp_search import PERIODS, stats  # noqa: E402

def trades(sym, k, so):
    days, atr, prev, sigma, L = D.load(sym)
    t = pd.DataFrame(D.vbo(days, atr, prev, k, so), columns=["date", "dir", "R"])
    t["market"] = sym
    return t

out, lines = {}, []
cache = {}
for k in (0.5, 0.75):
    for so in (False, True):
        t = trades("US100Cash", k, so)
        cache[("US100Cash", k, so)] = t
        row = {}
        for p in ("build", "check", "exam"):
            a, b = PERIODS[p]
            x = t[(t.date >= a) & (t.date < b)]
            row[p] = stats(x.R.to_numpy(), x.date.to_numpy())
        out[f"US100 k{k}{' stop@open' if so else ''}"] = row
pool = [cache[("US100Cash", 0.5, True)]] + [trades(s, 0.5, True) for s in ("US500Cash", "US30Cash", "GER40Cash")]
P = pd.concat(pool)
row = {}
for p in ("build", "check", "exam"):
    a, b = PERIODS[p]
    x = P[(P.date >= a) & (P.date < b)]
    row[p] = stats(x.R.to_numpy(), x.date.to_numpy())
    for m in x.market.unique():
        row[f"{p}_{m}"] = round(float(x[x.market == m].R.mean()), 3)
out["POOL 4 indices k0.5 stop@open"] = row
for name, r in out.items():
    e = r["exam"]
    ok = e.get("avg", -1) > 0.03 and e.get("td", -9) >= 2 and e.get("mo_pos", 0) >= 0.5
    s = f"{name}: " + " | ".join(f"{p} n {r[p]['n']} avg {r[p].get('avg', float('nan')):+.3f}R t {r[p].get('td', float('nan')):+.1f} months+ {100*r[p].get('mo_pos', 0):.0f}% {r[p].get('per_day', 0):.2f}/day" for p in ("build", "check", "exam"))
    s += f" -> exam {'PASSES (watch item)' if ok else 'fails'}"
    if "exam_US100Cash" in r:
        s += "\n   exam per index: " + ", ".join(f"{m} {v:+.3f}R" for m, v in r.items() if m.startswith("exam_"))
    print(s); lines.append(s)
(ROOT / "results/daytrade/vbo_exam.txt").write_text("\n".join(lines), encoding="utf-8")
