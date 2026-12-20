"""Doubling-after-loss sizing test (user idea 2026-11-27; plan: results/SCALP_SEARCH_R3_PLAN.md, "Money and the doubling
test"). Stake $10 on the first trade; after a loss double it ($20, $40, $80 ...); after a win back to $10. The stake is
the amount lost if the stop is hit. If the next stake is more than the account holds, the account is wiped out.

  python tools/martingale_test.py   -> results/martingale.txt

Trade lists (outcome per trade in multiples of the amount risked, losses ~ -1):
  A  S&P 500 dip-buyer (bot backtest log, 2011-2026, 73% wins)
  B  Gold trend breakout (bot backtest log, 2013-2026, 48% wins)
  C  Crypto Keltner ETH (bot backtest log, 2016-2026, 41% wins)
  D  US100 volatility breakout watch item (k 0.5, stop at open; day-trade search, 2017-2026)
Each compared with flat sizing ($10 every trade = 2% of $500). Starting points every 20 trades give the chance of a
wipe-out within 1 month / 3 months / 12 months of trading.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def bot_log(db):
    d = pd.read_sql("select * from trades where mode='backtest'", sqlite3.connect(ROOT / db))
    d["t"] = pd.to_datetime(d.open_time)
    return d.sort_values("t")[["t"]].assign(m=(d.pnl / d.risk_amount).to_numpy()).reset_index(drop=True)


def vbo_list():
    import tools.daytrade_search as D
    days, atr, prev, sigma, L = D.load("US100Cash")
    tr = D.vbo(days, atr, prev, 0.5, True)
    t = pd.DataFrame(tr, columns=["t", "d", "R"])
    # R is in units of 0.5 x daily ATR with a 2-unit disaster stop; the stop at the open is usually nearer, so
    # measure risk as 2 units (conservative for the doubling: losses never exceed -1)
    t["m"] = t.R / 2.0
    return t[t.t >= "2017-01-01"][["t", "m"]].reset_index(drop=True)


def run(m, start=500.0, base=10.0, mart=True):
    eq, stake, peak, dd, maxstake, streak, worst = start, base, start, 0.0, base, 0, 0
    for x in m:
        if stake > eq:
            return {"final": eq, "wiped": True, "dd": 1.0, "maxstake": maxstake, "streak": worst}
        eq += stake * x
        peak = max(peak, eq)
        dd = max(dd, 1 - eq / peak)
        if x < 0:
            streak += 1
            worst = max(worst, streak)
            stake = stake * 2 if mart else base
        else:
            streak = 0
            stake = base
        maxstake = max(maxstake, stake)
        if eq <= 0:
            return {"final": 0.0, "wiped": True, "dd": 1.0, "maxstake": maxstake, "streak": worst}
    return {"final": eq, "wiped": False, "dd": dd, "maxstake": maxstake, "streak": worst}


def main():
    lists = {"A S&P 500 dip-buyer": bot_log("data/trades_us500_rsi2.db"),
             "B Gold trend breakout": bot_log("data/trades.db"),
             "C Crypto Keltner ETH": bot_log("data/trades_eth_keltner.db"),
             "D US100 volatility breakout (watch)": vbo_list()}
    lines = ["DOUBLING AFTER A LOSS vs FLAT $10 (start $500; stake = amount lost at the stop)", ""]
    for name, t in lists.items():
        m = t.m.to_numpy()
        per_month = len(m) / max(1, (t.t.iloc[-1] - t.t.iloc[0]).days / 30.4)
        lines.append(f"{name}: {len(m)} trades {t.t.iloc[0]:%Y-%m} -> {t.t.iloc[-1]:%Y-%m}, {per_month:.1f} a month, "
                     f"win {100 * (m > 0).mean():.0f}%, avg {m.mean():+.3f} x risk")
        for mart in (False, True):
            r = run(m, mart=mart)
            lines.append(f"   {'doubling' if mart else 'flat $10'}: final ${r['final']:,.0f}{'  WIPED OUT' if r['wiped'] else ''}, "
                         f"worst drop {100 * r['dd']:.0f}%, biggest stake ${r['maxstake']:,.0f}, longest losing streak {r['streak']}")
        # chance of a wipe-out from many starting points
        for horizon_m in (1, 3, 12):
            n = max(1, int(round(per_month * horizon_m)))
            starts = range(0, max(1, len(m) - n), 20)
            wiped = [run(m[s:s + n], mart=True)["wiped"] for s in starts]
            lines.append(f"   doubling, chance of being wiped out within {horizon_m:2d} month(s) of trading: "
                         f"{100 * np.mean(wiped):.0f}% ({len(wiped)} starting points)")
        lines.append("")
    txt = "\n".join(lines)
    (ROOT / "results/martingale.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
