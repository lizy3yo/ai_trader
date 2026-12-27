"""Backtest trade lists for the dashboard's bot sets -> data/backtests/<config>.csv (not for git), and the smallest account each bot can trade.
    python tools/dashboard_set_backtests.py
Uses each bot's own live code at today's XM spread in every year. The US100 / US500 breakout bots have the same rules in every set, so their long lists are copied."""
import dataclasses
import shutil
import sys
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bot.backtest import load_csv_bars, load_econ, run_backtest  # noqa: E402
from bot.config import load_config  # noqa: E402
from dashboard import registry  # noqa: E402
OUT = ROOT / "data/backtests"
SAME = {"US100Cash": "config_nq_vbo.csv", "US500Cash": "config_spx_vbo.csv"}


def job(s):
    c, dst = load_config(ROOT / s["config"]), registry.backtest_csv(s["key"])
    e, pct = load_econ(c.symbol), c.risk.base_risk_pct
    if c.strategy.name == "nq_vbo":
        shutil.copyfile(OUT / SAME[c.symbol], dst)
        t = pd.read_csv(dst)
    else:
        c.capital.allocated = c.capital.hard_max = 1e7                          # no lot rounding: R is exact
        c.risk.daily_loss_limit, c.backtest.use_bar_spread = 1e9, False
        t = pd.DataFrame(run_backtest(c, load_csv_bars(str(ROOT / c.backtest.data_csv)), dataclasses.replace(e, volume_max=1e12), verbose=False).trade_log)
        t["mode"] = "backtest"
        t.to_csv(dst, index=False)
    r = t[pd.to_datetime(t.close_time) >= "2025-11-01"]
    r = r if len(r) >= 5 else t.tail(5)
    small = (r.risk_amount / r.lots).median() * e.volume_min
    R = t[pd.to_datetime(t.close_time) >= "2017"]
    return f"{s['key']:20} min lot risks ${small:6.1f} -> min_capital {small / 1.5 / pct * 100:6.0f} (set {s['min_capital']}) | {len(R)} trades, {(R.pnl / R.risk_amount).sum():.1f}R"


if __name__ == "__main__":
    todo = [s for s in registry.STRATEGIES if s["set"] != "income"]
    with Pool(6) as p:
        print("\n".join(p.map(job, todo, chunksize=1)))
