"""Round 75: round 74's next-wave-after-pullback rules on 3h / 4h / 6h crypto bars (chosen on 2017-22, finalists tried once).

Plan (written before any result): results/ROUND75_PLAN.md
    python tools/round75.py     -> results/round75/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round74 as R74  # noqa: E402

OUT = ROOT / "results/round75"
SYMS = ["BTCUSD", "ETHUSD"]


def monthly(T, R):
    s = pd.Series(R, index=pd.DatetimeIndex(T))
    return s.groupby(s.index.to_period("M")).sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0.0)


def extra():
    keep = pickle.load(open(OUT / "passed_trades.pkl", "rb"))
    if not keep:
        return []
    refs = {}
    k46 = pickle.load(open(ROOT / "results/round46/today/trades.pkl", "rb"))
    refs["live-rule 4h Keltner"] = sum(([(np.datetime64(x[0], "ns"), x[3]) for x in k46[s]["res"][4]] for s in SYMS), [])
    refs["30m second leg"] = sum(([(np.datetime64(x[0], "ns"), x[3]) for x in
                                   pickle.load(open(ROOT / f"results/round53/today/sl_{s}.pkl", "rb"))["res"]["SECOND-30M"]] for s in SYMS), [])
    refs = {k: monthly(np.array([x[0] for x in v]), np.array([x[1] for x in v])) for k, v in refs.items()}
    hz = {s: pickle.load(open(ROOT / f"results/round31/hourly_{s}.pkl", "rb")) for s in SYMS}
    L = ["", "D. Passing finalists: correlation and lot check"]
    for key, trs in keep.items():
        allt = sum(trs.values(), [])
        mt = monthly(np.array([np.datetime64(x[0], "ns") for x in allt]), np.array([x[3] for x in allt]))
        cs = []
        for rn, rv in refs.items():
            c = [np.corrcoef(mt[(mt.index >= pd.Period(a, "M")) & (mt.index < pd.Period(b, "M"))],
                             rv[(rv.index >= pd.Period(a, "M")) & (rv.index < pd.Period(b, "M"))])[0, 1] for a, b in R74.PER.values()]
            cs.append(f"{rn} {c[0]:.2f} / {c[1]:.2f} / {c[2]:.2f}")
        lots = []
        for s in SYMS:
            tc, bc = np.asarray(hz[s]["tc"]), np.asarray(hz[s]["bc"])
            xs = [x for x in trs[s] if np.datetime64(x[0], "ns") >= np.datetime64("2025-01-01")]
            rk = np.array([0.01 * x[5] * bc[max(int(np.searchsorted(tc, np.datetime64(x[1], "ns"))) - 1, 0)] for x in xs])
            lots.append(f"{s[:3]} 0.01 lot risks ~${np.median(rk):.2f} (max ${rk.max():.2f})" if len(rk) else f"{s[:3]} -")
        L.append(f"   {key}: monthly corr " + "; ".join(cs) + " | " + "; ".join(lots))
    return L


def main():
    R74.OUT = OUT
    R74.GROUPS = {"CRYPTO": SYMS}
    R74.TFS = (180, 240, 360)
    R74.EXITS = ("T21", "MM")
    R74.main()
    txt = (OUT / "results.txt").read_text(encoding="utf-8").replace(
        "Round 74: catch the next wave after a pullback (plan: results/ROUND74_PLAN.md).",
        "Round 75: the next wave after a pullback on 3h / 4h / 6h crypto bars (plan: results/ROUND75_PLAN.md).")
    txt += "\n".join(extra())
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print("\n".join(extra()))


if __name__ == "__main__":
    main()
