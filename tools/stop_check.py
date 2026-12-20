"""Diagnostic (user question 2026-11-27: "maybe your stops are too narrow?"). Not a new search: the round-1 rule
families re-scored on the BUILD period (2017-22) with much wider stops, and with the spread set to zero, to show
whether stop width or costs explain the failures. Nothing here is picked as a strategy.

  python tools/stop_check.py [SYMBOL ...]  -> results/scalp/stop_check.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.scalp_search as S        # noqa: E402

STOPS_RR = [1, 2, 3, 5, 8]
STOPS_EXIT = [1.5, 2.5, 4, 6, 10]


def main():
    syms = sys.argv[1:] or ["GOLD", "US500Cash", "US100Cash", "GER40Cash", "EURUSD"]
    rows = []
    a, b = np.datetime64("2017-01-01"), np.datetime64("2023-01-01")
    for sym in syms:
        M = S.load(sym)
        sp_real = M["sp"].copy()
        for cost in ("real", "zero"):
            M["sp"] = sp_real if cost == "real" else np.zeros_like(sp_real)
            for fam, par, idx, dirs, Sd, xend, grid in S.families(M):
                if len(idx) == 0 or (grid and grid[0][0] == "own"):
                    continue
                if grid[0][1] is None:
                    g2 = [(k, None) for k in STOPS_EXIT]
                else:
                    g2 = [(k, tm) for k in STOPS_RR for tm in sorted({t for _, t in grid})]
                Rd, ent = S.paths(M, idx, dirs, xend, Sd, g2)
                dates = np.where(ent >= 0, M["t"][np.clip(ent, 0, None)], np.datetime64("NaT"))
                pm = (dates >= a) & (dates < b)
                for g, R in Rd.items():
                    st = S.stats(R[pm], dates[pm])
                    rows.append({"market": sym, "cost": cost, "family": fam, "params": par, "stop": g[0],
                                 "target": g[1], **{k: st.get(k) for k in ("n", "avg", "td", "win")}})
        print(sym, "done", flush=True)
    df = pd.DataFrame(rows)
    (ROOT / "results/scalp").mkdir(parents=True, exist_ok=True)
    df.to_csv(ROOT / "results/scalp/stop_check.csv", index=False)
    df = df[df.n >= 250]
    df["skind"] = np.where(df.target.isna(), "exit-rule", "stop/target")
    print(df.groupby(["cost", "skind", "stop"]).agg(configs=("avg", "size"), avg=("avg", "median"),
                                                   best=("avg", "max"), pos=("avg", lambda s: (s > 0).mean()),
                                                   t3=("td", lambda s: int((s >= 3).sum()))).round(3).to_string())


if __name__ == "__main__":
    main()
