"""Round 26: the crypto "second leg" (round 20 P1 add-on) run as its own bot - standalone statistics.

Plan: results/ROUND26_PLAN.md
    python tools/round26.py   ->  results/round26/results.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round9 as R9  # noqa: E402
import round20 as R20  # noqa: E402
import round22 as R22  # noqa: E402

OUT = ROOT / "results/round26"
DOLLARS = 33.0
PER = R20.PER


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    leg = [(x, r, s) for s in R20.BOTS for (x, r, k) in R20.simulate(s, "P1") if k == "add"]
    kel = [(x, r, s) for s in R20.BOTS for (x, r, k) in R20.simulate(s, "none")]
    L = ["ROUND 26 - crypto second leg as its own bot (plan: results/ROUND26_PLAN.md)",
         f"$ = R x ${DOLLARS:.0f} per trade, one unit per coin at a time. XM costs + swaps.", ""]
    ok_all = True
    for per, (a, b) in PER.items():
        r = R22.in_per(leg, a, b)
        R = np.array([x[1] for x in r])
        mt = R22.month_t(r, a, b)
        m, sh, dd = R9.monthly([x[0] for x in r], R * DOLLARS, a, b)
        coins = {s: (np.mean([x[1] for x in r if x[2] == s]), sum(1 for x in r if x[2] == s)) for s in R20.BOTS}
        yrs = pd.Series(R * DOLLARS, index=pd.DatetimeIndex([x[0] for x in r]).year).groupby(level=0).sum()
        mo = pd.Series(R * DOLLARS, index=pd.DatetimeIndex([x[0] for x in r])).groupby(lambda z: z.to_period("M")).sum()
        idx = pd.period_range(pd.Timestamp(a).to_period("M"), min(pd.Timestamp(b) - pd.Timedelta(days=1),
                              pd.Timestamp("2026-11-30")).to_period("M"), freq="M")
        mo = mo.reindex(idx, fill_value=0.0)
        kk = R22.in_per(kel, a, b)
        mk = pd.Series([x[1] * DOLLARS for x in kk], index=pd.DatetimeIndex([x[0] for x in kk])).groupby(
            lambda z: z.to_period("M")).sum().reindex(idx, fill_value=0.0)
        win = float(np.mean(R > 0))
        if per == "BUILD":
            ok = len(R) >= 40 and R.mean() >= 0.20 and mt >= 2.0 and all(v > 0 for v, _ in coins.values())
        elif per == "CHECK":
            ok = R.mean() > 0
        else:
            ok = R.mean() > 0 and m > 0
        ok_all = ok_all and ok
        L.append(f"  {per:5}: {len(R):3d} trades avg {R.mean():+.2f}R (${R.mean() * DOLLARS:+.1f}/trade) win {win:.0%} | "
                 f"${m:6.1f}/month, monthly t {mt:+.2f}, Sharpe {sh:.2f}, worst drop ${dd:5.0f} ({-dd / 1650:.0%} of $1,650), "
                 f"months up {float((mo > 0).mean()):.0%} of {len(mo)} | "
                 + " ".join(f"{s} {v:+.2f}R ({n})" for s, (v, n) in coins.items())
                 + f" | corr with Keltner bots {mo.corr(mk):+.2f} -> {'ok' if ok else 'x'}")
        L.append("           $ by year: " + ", ".join(f"{y} {v:+.0f}" for y, v in yrs.items())
                 + f" | best 5 trades = {np.sort(R)[-5:].sum() / max(R.sum(), 1e-9):.0%} of the profit")
    L.append("")
    L.append(f"VERDICT: {'FOLLOW-UP PASS' if ok_all else 'fail'} (standalone gate; rule fixed in round 20, 2025-26 first seen in round 21)")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
