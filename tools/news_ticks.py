"""Second-by-second news test on real XM ticks (2026-11-22). 7 US releases inside the tick window
(Jul-Nov 2026) whose actual vs forecast is known (CPI core m/m from investing.com; NFP from investing.com /
tradingeconomics). Entry in the surprise's direction at 08:30:00 + delay at the real ask (buy) / bid (sell),
exit at 08:45 at the real bid / ask. P&L as a share of the 15-minute high-low range.
Result (2026-11-22): <= 1 s: 91-94% winners, +52% of the range; 1.5 s: 70%, +10%; >= 2 s: coin flip.
XM's own quotes jump 1.0-1.75 s after 08:30:00 (forex), up to ~3 s on gold.

  python tools/news_ticks.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_deep import ticks        # noqa: E402

EVS = [("2026-07-02", "NFP", -1), ("2026-07-14", "CPI", -1), ("2026-09-11", "CPI", 1), ("2026-10-02", "NFP", -1),
       ("2026-10-14", "CPI", 1), ("2026-11-06", "NFP", 1), ("2026-11-10", "CPI", 1)]
SIDE = {"EURUSD": -1, "GBPUSD": -1, "USDJPY": 1, "GOLD": -1, "US500Cash": -1, "US100Cash": -1}
DELAYS = [0.2, 1.0, 1.5, 2.0, 3.0, 5.0, 30.0, 60.0, 300.0]


def main():
    rows, jumps = [], []
    for m, s in SIDE.items():
        d, _ = ticks(m)
        d = d.set_index("ny").sort_index()
        for day, ev, usd in EVS:
            if ev == "NFP" and m.startswith("US"):
                continue                                   # good jobs can be good or bad for stocks
            t0 = pd.Timestamp(day + " 08:30:00")
            w = d.loc[t0 - pd.Timedelta(minutes=2):t0 + pd.Timedelta(minutes=20)]
            if len(w) < 50:
                continue
            side = usd * s
            ex = w.loc[:t0 + pd.Timedelta(minutes=15)].iloc[-1]
            rng = w.bid.loc[:t0 + pd.Timedelta(minutes=15)].max() - w.bid.loc[:t0 + pd.Timedelta(minutes=15)].min()
            b = w.bid.loc[t0 - pd.Timedelta(seconds=30):t0 + pd.Timedelta(seconds=60)].resample("250ms").last().ffill()
            jumps.append((m, (b.diff().abs().idxmax() - t0).total_seconds()))
            for dl in DELAYS:
                e = w.loc[t0 + pd.Timedelta(seconds=dl):].iloc[0]
                ent = e.ask if side > 0 else e.bid
                out = ex.bid if side > 0 else ex.ask
                rows.append((dl, (out - ent) * side / rng, (out - ent) * side > 0))
    R = pd.DataFrame(rows, columns=["delay_s", "pnl_share", "win"])
    print(R.groupby("delay_s").agg(cases=("win", "size"), win_pct=("win", lambda x: 100 * x.mean()),
                                   avg_pnl_share=("pnl_share", "mean")).round(3).to_string())
    J = pd.DataFrame(jumps, columns=["m", "jump_s"])
    print("\nSeconds after 08:30:00 when XM's quote jumps (median per market):")
    print(J.groupby("m").jump_s.median().to_string())


if __name__ == "__main__":
    main()
