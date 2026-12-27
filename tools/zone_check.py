"""Does the live 20/50 gold bot (bot/strategies/ema_zone.py) take the same trades as the research (round 136, CLOSE, both checks, 5R)?
    python tools/zone_check.py
Also writes data/gold_long_m15.csv: 15-minute candles on the XM server clock (Europe/Athens), from the 1-minute history."""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "data/gold_long_m15.csv"


def server(t):
    t = pd.DatetimeIndex(t)
    s = t.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None)
    return pd.DatetimeIndex(np.where(s.isna(), t + pd.Timedelta(hours=7), s))


def candles():
    import round136 as Z
    m = Z.E.U.World("GOLD").m
    d = pd.DataFrame(dict(open=m.o, high=m.h, low=m.l, close=m.c, tick_volume=1, spread=np.round(m.sp / .01)), index=server(m.t))
    d = d.groupby(d.index.floor("15min")).agg(dict(open="first", high="max", low="min", close="last", tick_volume="sum", spread="last"))
    d.index.name = "time"
    d.to_csv(OUT)


def research(k):
    import round136 as Z
    return Z.job(("GOLD", "15m", k, 1))


def bot(_):
    import dataclasses
    from bot.backtest import load_csv_bars, load_econ, run_backtest
    from bot.config import load_config
    c = load_config(ROOT / "config_zone_gold.yaml")
    c.capital.allocated = c.capital.hard_max = 1e7
    c.risk.daily_loss_limit, c.backtest.use_bar_spread = 1e9, False
    return pd.DataFrame(run_backtest(c, load_csv_bars(str(OUT)), dataclasses.replace(load_econ(c.symbol), volume_max=1e12), verbose=False).trade_log)


if __name__ == "__main__":
    candles()
    with Pool(3) as p:
        b, r = p.map_async(bot, [0]), p.map_async(research, range(2), chunksize=1)
        b, r = b.get()[0], r.get()
    import round136 as Z
    t, s = Z.E.gather(r)["GOLD", "15m", 1]
    t["chk"] &= pd.DatetimeIndex(t.tin).hour < 10
    r = Z.E.book(t, s["Z", "CLOSE"], 5, True).sort_values("j")
    r["at"] = server(r.tin).floor("15min")
    b["at"], b["R"] = pd.to_datetime(b.open_time), b.pnl / b.risk_amount
    b = b[(b["at"] >= "2017") & (b["at"] < r["at"].max() + pd.Timedelta(days=1))]
    j = r[["at", "d", "r5"]].merge(b[["at", "direction", "R"]], on="at", how="outer", indicator=True)
    both = j[j._merge == "both"]
    print(f"research {len(r)} trades, {33 * r.r5.sum():.0f}$ | bot {len(b)} trades, {33 * b.R.sum():.0f}$, wins {100 * (b.R > 0).mean():.0f}% | same candle {len(both)}, same side {((both.d > 0) == (both.direction == 'LONG')).sum()}, result apart by more than 0.3R {((both.r5 - both.R).abs() > .3).sum()}")
    print(j[(j._merge != "both") | ((j.r5 - j.R).abs() > .3)].to_string())
