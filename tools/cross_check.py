"""Does the live gold crossover bot (config_cross_gold.yaml) take the same trades as the research (round 154: 1h 20/50 cross, 4h trend, 3 ATR, 1.5R)?
    python tools/cross_check.py        (needs results/round154/x_GOLD.pkl: python tools/round154x.py GOLD)
Also writes data/gold_long_h1.csv (1-hour candles on the XM server clock) and compares the bot's signals with only its live-size history."""
import dataclasses
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "results/round154")]
from bot.backtest import load_csv_bars, load_econ, run_backtest  # noqa: E402
from bot.config import load_config  # noqa: E402
from bot.strategies import ema_zone as Z  # noqa: E402

OUT, CFG = ROOT / "data/gold_long_h1.csv", ROOT / "config_cross_gold.yaml"


def candles():
    m = pd.read_csv(ROOT / "data/m1/gold_m1.csv", parse_dates=["time"]).drop_duplicates("time").set_index("time").sort_index()
    m.columns = [c.lower() for c in m.columns]
    g = m.groupby(m.index.floor("1h"))
    d = g.agg(dict(open="first", high="max", low="min", close="last", tick_volume="sum", spread="last"))
    d.index.name = "time"
    d[g.open.count() >= 20].to_csv(OUT)


def server(t):
    t = pd.DatetimeIndex(t)
    s = t.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None)
    return pd.DatetimeIndex(np.where(s.isna(), t + pd.Timedelta(hours=7), s))


def bot():
    c = load_config(CFG)
    c.capital.allocated = c.capital.hard_max = 1e7
    c.risk.daily_loss_limit, c.backtest.use_bar_spread = 1e9, False
    return pd.DataFrame(run_backtest(c, load_csv_bars(str(OUT)), dataclasses.replace(load_econ(c.symbol), volume_max=1e12), verbose=False).trade_log)


def live_size():
    """The live bot only loads its last warmup + 50 candles."""
    c, b = load_config(CFG).strategy, load_csv_bars(str(OUT))
    w, full = Z.warmup(c) + 50, Z.add_indicators(b, c)
    hit = (full.hours & ((full.buy & (full.trend == 1) & (full.lines == 1)) | (full.sell & (full.trend == -1) & (full.lines == -1)))).to_numpy()
    at = [i for i in np.flatnonzero(hit) if i >= w]
    n, at = len(at), at + np.random.default_rng(1).choice(np.arange(w, len(b)), 100, False).tolist()
    bad = 0
    for i in at:
        s, f = (Z.evaluate(x, c) for x in (Z.add_indicators(b.iloc[i - w + 1:i + 1], c), full.iloc[:i + 1]))
        bad += (s.direction, round(s.sl_distance, 1)) != (f.direction, round(f.sl_distance, 1))
    print(f"live-size history ({w} candles): {n} signal candles and 100 random ones, {bad} different")


if __name__ == "__main__":
    import cross as X
    candles()
    b = bot()
    r = X.run(pd.read_pickle(ROOT / "results/round154/x_GOLD.pkl"), g=1.5).copy()
    r["at"], r["R"] = server(r.t).floor("1h"), X.usd(r, g=1.5) / 750
    b["at"], b["B"] = pd.to_datetime(b.open_time), b.pnl / b.risk_amount
    r = r[r["at"] >= b["at"].min()]
    j = r[["at", "d", "R"]].merge(b[["at", "close_time", "direction", "B"]], on="at", how="outer", indicator=True)
    both = j[j._merge == "both"]
    print(f"research {len(r)} trades, ${750 * r.R.sum():,.0f} | bot {len(b)} trades, ${750 * b.B.sum():,.0f}, wins {100 * (b.B > 0).mean():.0f}%, drop ${X.dd(750 * b.B.to_numpy()):,.0f} at $750")
    print(f"same candle {len(both)}, same side {((both.d > 0) == (both.direction == 'LONG')).sum()}, result apart by more than 0.3R {((both.R - both.B).abs() > .3).sum()}")
    print(j[(j._merge != "both") | ((j.R - j.B).abs() > .3)].to_string())
    live_size()
