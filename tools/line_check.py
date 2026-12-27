"""Does the live Bitcoin 1h bot (config_zone_btc.yaml) take the same trades as the research (round 153: 50 SMA, 4h trend, all day, 5R)?
    python tools/line_check.py        (needs results/round153/BTCUSD.pkl: python tools/round153.py BTCUSD)
Also writes data/btc_long_h1.csv: 1-hour candles on the XM server clock (Europe/Athens), from the 1-minute history."""
import dataclasses
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "results/round153")]
OUT = ROOT / "data/btc_long_h1.csv"


def candles():
    m = pd.read_csv(ROOT / "data/m1/btcusd_m1.csv", parse_dates=["time"]).drop_duplicates("time").set_index("time").sort_index()
    m.columns = [c.lower() for c in m.columns]
    g = m.groupby(m.index.floor("1h"))
    d = g.agg(dict(open="first", high="max", low="min", close="last", tick_volume="sum", spread="last"))
    d.index.name = "time"
    d[g.open.count() >= 20].to_csv(OUT)                                                   # as the research: a candle with under 20 minutes is no candle


def server(t):
    t = pd.DatetimeIndex(t)
    s = t.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None)
    return pd.DatetimeIndex(np.where(s.isna(), t + pd.Timedelta(hours=7), s))


def bot():
    from bot.backtest import load_csv_bars, load_econ, run_backtest
    from bot.config import load_config
    c = load_config(ROOT / "config_zone_btc.yaml")
    c.capital.allocated = c.capital.hard_max = 1e7
    c.risk.daily_loss_limit, c.backtest.use_bar_spread = 1e9, False
    return pd.DataFrame(run_backtest(c, load_csv_bars(str(OUT)), dataclasses.replace(load_econ(c.symbol), volume_max=1e12), verbose=False).trade_log)


if __name__ == "__main__":
    import btc as X
    candles()
    b = bot()
    r = X.run(pd.read_pickle(ROOT / "results/round153/BTCUSD.pkl"), "SMA 50").copy()
    r["at"], r["r5"] = server(r.t).floor("1h"), r.r5.clip(upper=5)
    b["at"], b["R"] = pd.to_datetime(b.open_time), b.pnl / b.risk_amount
    r = r[r["at"] >= b["at"].min()]
    j = r[["at", "d", "r5"]].merge(b[["at", "close_time", "direction", "R"]], on="at", how="outer", indicator=True)
    both = j[j._merge == "both"]
    print(f"research {len(r)} trades, ${750 * r.r5.sum():,.0f} | bot {len(b)} trades, ${750 * b.R.sum():,.0f}, wins {100 * (b.R > 0).mean():.0f}%, drop ${X.dd(750 * b.R.to_numpy()):,.0f} at $750")
    print(f"same candle {len(both)}, same side {((both.d > 0) == (both.direction == 'LONG')).sum()}, result apart by more than 0.3R {((both.r5 - both.R).abs() > .3).sum()}")
    print(j[(j._merge != "both") | ((j.r5 - j.R).abs() > .3)].to_string())
