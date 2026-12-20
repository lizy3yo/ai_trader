"""YouTube hunt batch 24 (2026-11-27). Plan: results/yt_hunt/batch24_PLAN.md (written before testing).

  python tools/yt_batch24_test.py    -> results/yt_hunt/batch24_results.txt + batch24_results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_batch1_test as B1         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say = B1.say
HALVINGS = ["2016-07-09", "2020-05-11", "2024-04-19"]


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 24 - results (plan: results/yt_hunt/batch24_PLAN.md)\n")
    say("== 1 Bitcoin halving cycle: hold from 6 months before each halving to 18 months after")
    c = pd.read_csv(ROOT / "data/btcusd_d1.csv", parse_dates=["time"]).set_index("time").close
    pos = pd.Series(0.0, index=c.index)
    for h in HALVINGS:
        h = pd.Timestamp(h)
        pos[(c.index >= h - pd.DateOffset(months=6)) & (c.index < h + pd.DateOffset(months=18))] = 1.0
    r = c.pct_change().fillna(0.0)
    p = pos.shift(1).fillna(0.0)
    dr = p * r - p.diff().abs().fillna(0.0) * 0.001
    eq = (1 + dr).cumprod()
    for s0 in ("2013-01-01", "2016-01-09"):
        e, b = eq[eq.index >= s0], c[c.index >= s0]
        a, bb = B1.stats_equity(e / e.iloc[0]), B1.stats_equity(b / b.iloc[0])
        say(f"   from {s0[:4]}: cycle rule {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f}, invested {100 * p[p.index >= s0].mean():.0f}%"
            f" | hold {bb[0]:.1f}%/yr, {bb[1]:.0f}%, Sharpe {bb[2]:.2f}")
        B1.RES[f"reA1mxHkEFA_{s0[:4]}"] = {"cagr": round(a[0], 1), "dd": round(a[1], 1), "sharpe": round(a[2], 2),
                                           "b": [round(x, 2) for x in bb]}
    for h in HALVINGS:
        h = pd.Timestamp(h)
        s, e = h - pd.DateOffset(months=6), h + pd.DateOffset(months=18)
        w = c[(c.index >= s) & (c.index < e)]
        out = c[(c.index >= e) & (c.index < e + pd.DateOffset(months=18))]
        say(f"   cycle {h:%Y}: held {w.iloc[-1] / w.iloc[0] - 1:+.0%}; the next 18 months out of the market: {out.iloc[-1] / out.iloc[0] - 1 if len(out) > 1 else float('nan'):+.0%}")
    say("   only 3 cycles -> no statistical test possible; verdict on the investing bar and the out-of-market periods")
    (OUT / "batch24_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch24_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
