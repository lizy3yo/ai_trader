"""YouTube hunt batch 26 (2026-11-27). Plan: results/yt_hunt/batch26_PLAN.md (written before testing).

  python tools/yt_batch26_test.py    -> results/yt_hunt/batch26_results.txt + batch26_results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_batch1_test as B1         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
SYN = 29.530589
NEW0 = pd.Timestamp("2000-01-06 18:14")


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 26 - results (plan: results/yt_hunt/batch26_PLAN.md)\n")
    say("== 1 Moon phases: hold SPY from full moon to new moon")
    spy = B1.etf("SPY").AClose
    bil = B1.etf("BIL").AClose.reindex(spy.index).pct_change().fillna(0.0)
    age = ((spy.index - NEW0) / pd.Timedelta(days=1)) % SYN             # days since new moon
    pos = pd.Series(((age >= SYN / 2)).astype(float), index=spy.index)    # full -> new half
    r = spy.pct_change().fillna(0.0)
    p = pos.shift(1).fillna(0.0)
    dr = p * r + (1 - p) * bil - p.diff().abs().fillna(0.0) * 0.0005
    eq = (1 + dr).cumprod()
    a, b = B1.stats_equity(eq), B1.stats_equity(spy / spy.iloc[0])
    say(f"   rule {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f}, invested {100 * p.mean():.0f}% | hold {b[0]:.1f}%/yr, {b[1]:.0f}%, Sharpe {b[2]:.2f}")
    on, off = r[p == 1], r[p == 0]
    n1, m1, _ = tstat(on)
    n0, m0, _ = tstat(off)
    diff = m1 - m0
    se = np.sqrt(on.var(ddof=1) / len(on) + off.var(ddof=1) / len(off))
    say(f"   per day: full->new {100 * m1:+.3f}% ({n1} days) vs new->full {100 * m0:+.3f}% ({n0} days), difference t {diff / se:+.1f}")
    rng = np.random.default_rng(5)
    rand = []
    for _ in range(300):
        off_d = rng.uniform(0, SYN)
        q = (((age + off_d) % SYN) >= SYN / 2).astype(float)
        q = pd.Series(q, index=spy.index).shift(1).fillna(0.0)
        rand.append(r[q == 1].mean() - r[q == 0].mean())
    beat = 100 * np.mean(diff > np.array(rand))
    say(f"   the full->new edge beats {beat:.0f}% of 300 randomly shifted half-month calendars")
    B1.RES["XlRJguaGKd0"] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2), "b": [round(x, 2) for x in b],
                             "diff_t": round(float(diff / se), 2), "beats_random": round(beat)}
    (OUT / "batch26_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch26_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
