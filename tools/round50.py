"""Round 50: 200-day bear-market guard on the gold bot's own backtest trades (2013-2026).

Plan (written before any result): results/ROUND50_PLAN.md
    python tools/round50.py   -> results/round50/results.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round28 as R28  # noqa: E402

OUT = ROOT / "results/round50"
PERS = {"2013-16": ("2013-06-01", "2017-01-01"), "2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"),
        "2025-26": ("2025-01-01", "2026-12-01"), "2017-26": ("2017-01-01", "2026-12-01")}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    h = pd.read_csv(ROOT / "data/gold_h1.csv", parse_dates=["time"])
    h = h[h.time >= "2012-01-01"].sort_values("time")
    d = h.groupby(h.time.dt.normalize())["close"].last()
    sma = d.rolling(200).mean()
    above = (d > sma)
    t = pd.read_csv(ROOT / "data/backtests/config.csv", parse_dates=["open_time"])
    t = t[(t["mode"] == "backtest") & (t.risk_amount > 0)].sort_values("open_time").reset_index(drop=True)
    t["R"] = t.pnl / t.risk_amount
    day = t.open_time.dt.normalize() - pd.Timedelta(days=1)
    idx = above.index.searchsorted(day.to_numpy(), side="right") - 1          # latest completed day before the open
    keep = np.where(idx >= 0, above.to_numpy()[np.maximum(idx, 0)] & sma.notna().to_numpy()[np.maximum(idx, 0)], False)
    t["keep"] = keep
    T = t.open_time.to_numpy().astype("datetime64[ns]")
    R = t.R.to_numpy()
    L = ["Round 50: 200-day bear-market guard on the gold bot (plan: results/ROUND50_PLAN.md). Bot backtest trades; $ = R x $33.", ""]
    res = {}
    for p, (a, b) in PERS.items():
        mk = (T >= np.datetime64(a)) & (T < np.datetime64(b))
        sa = R28.pst(T[mk], R[mk], a, b)
        sk = R28.pst(T[mk & keep], R[mk & keep], a, b)
        rem = R[mk & ~keep]
        scaled = sk.get("usd_mo", 0) * (sa["dd"] / sk["dd"]) if sk.get("dd", 0) < 0 else np.inf
        res[p] = (sa, sk, scaled)
        L.append(f"   {p}: all {sa['n']} trades {sa['avg']:+.3f}R ${sa['usd_mo']:+.1f}/month drop ${sa['dd']:,.0f} | guarded "
                 f"{sk.get('n', 0)} trades {sk.get('avg', np.nan):+.3f}R ${sk.get('usd_mo', 0):+.1f}/month drop ${sk.get('dd', 0):,.0f} "
                 f"(at equal drop ${scaled:+.1f}) | removed {len(rem)} trades, {int((rem > 0).sum())} winners, sum {rem.sum():+.1f}R")
    sa, sk, _ = res["2013-16"]
    c1 = sk["usd_mo"] >= sa["usd_mo"] and sk["dd"] > sa["dd"]
    sa2, sk2, sc2 = res["2017-26"]
    c2 = sc2 >= sa2["usd_mo"] and sk2["usd_mo"] >= 0.8 * sa2["usd_mo"]
    L.append("")
    L.append(f"Gate: 2013-16 better and smaller drop: {c1}; 2017-26 money at equal drop not worse and >= 80% kept: {c2} -> "
             f"{'PASS' if c1 and c2 else 'fail'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
