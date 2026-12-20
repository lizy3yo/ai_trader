"""Round 13: EXAM-only test of the two implied-volatility rules picked from round 12's CHECK results.

Plan (written before any result): results/ROUND13_PLAN.md
    python tools/round13.py   ->  results/round13/results.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round12 as R12  # noqa: E402

OUT = ROOT / "results/round13"
EXAM = ("2025-01-01", "2026-12-01")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = {}
    for sym, (fst, dst, _) in R12.COINS.items():
        xm = R12.load_xm(sym)
        data[sym] = {"xm": xm, "D": R12.daily_xm(xm), "V": R12.dvol_daily(dst)}

    def c1(sym):
        V = data[sym]["V"]
        return pd.Series(np.where(V["z"] >= 1.5, 1, 0), index=V.index)

    def c2(sym):
        V, D = data[sym]["V"], data[sym]["D"]
        vals = (V["dvol"] - D["rv30"].reindex(V.index)).to_numpy()
        rank = np.full(len(vals), np.nan)
        for i in range(60, len(vals)):
            w = vals[i - 60:i]
            w = w[np.isfinite(w)]
            if np.isfinite(vals[i]) and len(w) >= 40:
                rank[i] = np.mean(w < vals[i])
        return pd.Series(np.where(rank >= 0.90, 1, 0), index=V.index)

    L = ["ROUND 13 - EXAM-only test (2025-01 to 2026-11) of two implied-volatility rules picked from round 12 CHECK",
         "$ = R x $33. Gate: pooled avg >= +0.10R, t >= 2, both coins > 0, >= half the months up.", ""]
    passes = []
    for name, make in (("C1 DVOL z >= 1.5, long, hold 7d", c1), ("C2 VRP rank >= 0.90, long, hold 7d", c2)):
        rows = {s: R12.simulate(s, data[s]["xm"], data[s]["D"], make(s), 7) for s in R12.COINS}
        st = R12.pstats(sorted(rows["BTCUSD"] + rows["ETHUSD"]), *EXAM)
        by = [R12.pstats(rows[s], *EXAM) for s in R12.COINS]
        ok = (st["n"] > 0 and st["avg"] >= 0.10 and st["t"] >= 2 and st["mo_up"] >= 0.5
              and all(c["n"] > 0 and c["avg"] > 0 for c in by))
        L.append(f"  {name}")
        L.append(f"    EXAM pooled {R12.fmt(st)} -> {'PASS' if ok else 'fail'}")
        for s, c in zip(R12.COINS, by):
            L.append(f"         {s[:3]}    {R12.fmt(c)}")
        if ok:
            passes.append(name)
    L.append("")
    L.append(f"PASSES: {len(passes)} -> {', '.join(passes) if passes else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
