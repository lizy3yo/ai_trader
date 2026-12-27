"""Do the bot's hours switch on the exact dates? python results/round144/hours.py"""
import inspect, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R)); sys.argv = ["x"]
import numpy as np, pandas as pd
from bot.strategies import ema_zone as Z
ix = pd.date_range("2026-12-20", "2028-04-01", freq="15min"); c = Z._ny_minutes(ix, "Europe/Athens") + 15     # server time of each candle's open -> New York minute of its close
ok = np.isin((c // 60) % 24, range(3, 10)); man = (ix.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert("Asia/Manila") + pd.Timedelta(minutes=15)).tz_localize(None)
T = pd.DataFrame(dict(m=man, ok=ok)).dropna(); T = T[T.ok & (T.m.dt.weekday < 5)]; T["day"] = T.m.dt.date; g = T.groupby("day").m.agg(["min", "max"]); g["h"] = g["min"].dt.strftime("%H:%M") + " to " + g["max"].dt.strftime("%H:%M")
ch = g.h.ne(g.h.shift()).cumsum()
for _, q in g.groupby(ch): print(pd.Timestamp(q.index[0]).strftime("%a %Y-%m-%d"), "to", pd.Timestamp(q.index[-1]).strftime("%a %Y-%m-%d"), "| entry candle closes", q.h.iloc[0], "Manila")
