"""Does the live First push bot (config_push_us100.yaml) take the same trades as the research (round 157, entry E0, 5m)?
    python tools/push_check.py make    writes data/us100cash_long_m5.csv (5-minute candles on the XM server clock)
    python tools/push_check.py         compares signals and results, also with only the history the live bot loads"""
import dataclasses
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bot.backtest import load_csv_bars, load_econ, run_backtest  # noqa: E402
from bot.config import load_config  # noqa: E402
from bot.strategies import first_push as F  # noqa: E402
OUT = ROOT / "data/us100cash_long_m5.csv"


def make():
    d = pd.read_csv(ROOT / "data/m1/us100cash_m1.csv", parse_dates=["time"])
    d = d[d.time >= "2016-10-01"].drop_duplicates("time").set_index("time")
    b = d.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum", "spread": "median"}).dropna()
    b.round(2).to_csv(OUT)
    print(len(b), b.index[0], b.index[-1])


def main():
    c = load_config(ROOT / "config_push_us100.yaml")
    b = load_csv_bars(str(OUT))
    s = c.strategy
    ind = F.add_indicators(b, s)
    ny = pd.DatetimeIndex(b.index).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York").tz_localize(None)
    T = pd.read_pickle(ROOT / "results/round157/US100Cash.pkl")
    T = T[(T.tf == 5) & (T.p == .35) & (T.kind == "E0")].assign(day=lambda q: pd.to_datetime(q.day, unit="D")).set_index("day")
    k = np.flatnonzero(ind.push_sig)
    mine = pd.DataFrame(dict(d=ind.push_sig.to_numpy()[k], sl=2 * ind.atr.to_numpy()[k]), index=ny[k].normalize())
    j = T[["d", "DS2", "S2 5"]].join(mine, how="outer", rsuffix="_bot")
    both = j.dropna()
    print(f"research {len(T)} | bot {len(mine)} | both {len(both)}, same side {(both.d == both.d_bot).sum()}, stop within 2% {((both.DS2 / both.sl - 1).abs() < .02).sum()}")
    print("only research", [str(x.date()) for x in j.index[j.d_bot.isna()]][:40])
    print("only bot", [str(x.date()) for x in j.index[j.d.isna()]][:40])
    bad = 0
    for i in np.linspace(9000, len(b) - 1, 150).astype(int).tolist() + k[::60].tolist():          # what the live bot sees
        if i < 7100:
            continue
        w = F.add_indicators(b.iloc[i + 1 - 7010:i + 1], s)
        bad += int(w.push_sig.iloc[-1] != ind.push_sig.iloc[i]) + int(abs(w.atr.iloc[-1] / ind.atr.iloc[i] - 1) > .001)
    print("live-size history, different answers:", bad)
    c.capital.allocated = c.capital.hard_max = 1e7
    c.risk.daily_loss_limit, c.backtest.use_bar_spread = 1e9, False
    t = pd.DataFrame(run_backtest(c, b, dataclasses.replace(load_econ(c.symbol), volume_max=1e12), verbose=False).trade_log)
    r = t.pnl / t.risk_amount
    y = pd.to_datetime(t.open_time).dt.year
    print(f"bot backtest: {len(t)} trades, {100 * (r > 0).mean():.0f}% won, ${750 * r.sum():,.0f} at $750 | research ${750 * T['S2 5'].sum():,.0f}")
    print({int(k): round(750 * v) for k, v in r.groupby(y).sum().items()}, "\n", t.exit.value_counts().to_dict(), "held over midnight New York:", int((pd.to_datetime(t.close_time) - pd.to_datetime(t.open_time) > pd.Timedelta(hours=7)).sum()))


if __name__ == "__main__":
    make() if sys.argv[1:] == ["make"] else main()
