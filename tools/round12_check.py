"""Round 12 follow-up diagnostics for the two filters that passed (B1 funding, B3 DVOL). Post-hoc: these checks do not change
the pre-registered verdict; they show how much the result could be luck.

    python tools/round12_check.py   ->  results/round12/check.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round12 as R12  # noqa: E402


def main():
    data = {}
    for sym, (fst, dst, _) in R12.COINS.items():
        data[sym] = {"F": R12.funding_daily(fst), "V": R12.dvol_daily(dst)}
    parts = []
    for sym, (fst, dst, stem) in R12.COINS.items():
        t = R12.bot_rows(stem)
        t["sym"] = sym
        t["frank"] = [R12.latest(data[sym]["F"], "rank", w, 8) for w in t.open_time]
        t["vrank"] = [R12.latest(data[sym]["V"], "rank", w, 11) for w in t.open_time]
        parts.append(t)
    T = pd.concat(parts).sort_values("close_time")
    rng = np.random.default_rng(12)
    L = ["ROUND 12 - post-hoc checks of the two passing filters ($33 a trade). Not part of the verdict.", ""]
    for name, col, thrs, PER in (("funding rank", "frank", (0.80, 0.85, 0.90, 0.95), R12.A_PER),
                                 ("DVOL rank", "vrank", (0.70, 0.80, 0.90), R12.C_PER)):
        L.append(f"Skip a bot entry when {name} >= threshold")
        for per, (a, b) in PER.items():
            u = T[(T.close_time >= a) & (T.close_time < b)]
            L.append(f"  {per} ({a[:7]} to {b[:7]}): all {len(u)} trades avg {u.R.mean():+.2f}R")
            for thr in thrs:
                skip = u[u[col] >= thr]
                keep = u[~(u[col] >= thr)]
                k = len(skip)
                if k == 0:
                    L.append(f"    >= {thr:.2f}: skips 0 trades")
                    continue
                gain = keep.R.mean() - u.R.mean()
                sims = np.array([np.delete(u.R.to_numpy(), rng.choice(len(u), k, replace=False)).mean() - u.R.mean()
                                 for _ in range(20000)])
                p = (sims >= gain).mean()
                by = "; ".join(f"{s[:3]} skips {int((skip.sym == s).sum())} (avg {skip[skip.sym == s].R.mean():+.2f}R)"
                               for s in R12.COINS if (skip.sym == s).any())
                L.append(f"    >= {thr:.2f}: skips {k:2d} trades, their avg {skip.R.mean():+.2f}R (${skip.R.sum() * 33:+6.0f} total), "
                         f"kept avg {keep.R.mean():+.2f}R; random skips of {k} do as well {p:.0%} of the time | {by}")
        L.append("")
    # both filters together
    L.append("Both filters together (skip if funding rank >= 0.90 OR DVOL rank >= 0.80)")
    for per, (a, b) in R12.A_PER.items():
        u = T[(T.close_time >= a) & (T.close_time < b)]
        keep = u[~((u.frank >= 0.90) | (u.vrank >= 0.80))]
        um, _, udd = R12.R9.monthly(u.close_time, u.R * 33, a, b)
        km, _, kdd = R12.R9.monthly(keep.close_time, keep.R * 33, a, b)
        L.append(f"  {per}: bots n {len(u)} avg {u.R.mean():+.2f}R ${um:6.1f}/mo drop ${udd:5.0f} | both filters n {len(keep)} "
                 f"avg {keep.R.mean():+.2f}R ${km:6.1f}/mo drop ${kdd:5.0f}")
    txt = "\n".join(L)
    (R12.OUT / "check.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
