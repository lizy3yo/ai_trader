"""The user's 20/50 pullback on the gold 15-minute chart with its two checks (round 136, entry CLOSE; research twin: tools/round136.py, checked by tools/zone_check.py).

Buy (a sell is the exact mirror), decided when a 15-minute candle has closed:
  1. The last FINISHED 4-hour candle (17:00 New York grid) closed above its 200 EMA, and its 20 EMA is above its 50 EMA (check 1).
  2. The 20 EMA crossed above the 50 EMA; since then no candle body went below the 50 and at least one whole body was above the 20.
  3. The previous candle is red and its body came back to the 20 or lower.
  4. This candle is green and closes above the red candle's high. It does not have to cover the red body.
  5. This candle closes from 03:00 to before 10:00 New York (check 2): 16:00-22:45 in Manila, 15:00-21:45 in the US summer.
Stop: this candle's low - 1 ATR (simple average of 14 true ranges, like MT5's own ATR). Target: 5 x the stop distance.
Out early at the first finished 4-hour candle on the other side of the 200 EMA; the 30-day cap is cfg.max_hold_bars.

With line_sma set (round 153, Bitcoin 1h; checked by tools/line_check.py) steps 2 and 3 use ONE line, the simple moving average of that length:
  2. At least one whole body was above the line; since then no body went more than line_slack_atr x ATR below it.
  3. The previous candle is red and its body came back to the line. Everything else is the same.

With entry: cross (round 154, gold 1h; checked by tools/cross_check.py) there is no pullback: the signal is the candle on which the fast EMA crosses the slow one,
the stop is stop_atr x ATR from the entry, and use_trend_exit: false leaves only the stop, the target and the day cap.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import TIMEFRAME_MINUTES, StrategyCfg
from ..strategy import LONG, SHORT, Signal, ema, flat, valid_atr

DEFAULTS = {
    "fast": 20, "slow": 50,          # the zone on the entry chart
    "htf_fast": 20, "htf_slow": 50, "htf_trend": 200,   # 4-hour lines
    "ny_from": 3, "ny_to": 10,       # hours in which the signal candle may close (New York)
    "stop_atr": 1.0, "min_stop_atr": 0.5, "target_r": 5.0,
    "entry": "pullback",             # or "cross": buy / sell on the crossover candle itself
    "use_trend_exit": True,          # out when a 4-hour candle closes on the other side of the 200 EMA
    "line_sma": 0,                   # 0 = the 20/50 zone; 50 = one line, the 50 simple moving average
    "line_slack_atr": 0.5,           # how far a body may go past that one line
    "server_tz": "Europe/Athens",    # XM server clock
}
NY, H4 = "America/New_York", 240


def _p(scfg: StrategyCfg) -> dict:
    return {**DEFAULTS, **scfg.params}


def warmup(scfg: StrategyCfg) -> int:
    return 12000 if scfg.timeframe == "M15" else 6000       # 6 months of 15-minute or 8 months of 1-hour crypto candles: settles the 4-hour 200 EMA


def _ny_minutes(index: pd.DatetimeIndex, tz: str) -> np.ndarray:
    """Candle open times as minutes on the New York clock (unclear clock-change hours: server - 7h)."""
    ny = index.tz_localize(tz, ambiguous="NaT", nonexistent="NaT").tz_convert(NY).tz_localize(None)
    ny = pd.DatetimeIndex(np.where(ny.isna(), index - pd.Timedelta(hours=7), ny))
    return ny.values.astype("datetime64[m]").astype("int64")


def _setups(o, h, c, f, s):
    """Signal candles of the buy side; a sell passes the negated prices."""
    n = np.arange(len(c))
    prev = lambda v: np.r_[v[0], v[:-1]]  # noqa: E731
    last = lambda v: np.maximum.accumulate(np.where(v, n, -1))  # noqa: E731
    body, up = np.minimum(o, c), f > s
    crossed = last(up & ~np.r_[True, up[:-1]])
    ended = last(~up | (body < s))
    away = last(body > f)
    fresh = (crossed >= 0) & (ended <= crossed) & (n - 1 > crossed) & (prev(prev(away)) >= crossed)
    red, green = prev(c) < prev(o), c > o
    return fresh & (prev(body) <= prev(f)) & red & green & (c > prev(h))


def _line_setups(o, h, c, f, slack):
    """The same signal on one line f; slack is how far a body may go past it."""
    n = np.arange(len(c))
    prev = lambda v: np.r_[v[0], v[:-1]]  # noqa: E731
    last = lambda v: np.maximum.accumulate(np.where(v, n, -1))  # noqa: E731
    body = np.minimum(o, c)
    with np.errstate(invalid="ignore"):
        broken = last((body < f - slack) | ~np.isfinite(f - slack))
        fresh = prev(prev(last(body > f))) > broken
        return fresh & (prev(body) <= prev(f)) & (prev(c) < prev(o)) & (c > o) & (c > prev(h))


def add_indicators(df: pd.DataFrame, scfg: StrategyCfg) -> pd.DataFrame:
    p, out, tf = _p(scfg), df.copy(), TIMEFRAME_MINUTES[scfg.timeframe]
    o, h, lo, c = (out[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[np.nan, c[:-1]]
    out["atr"] = pd.Series(np.fmax(h, pc) - np.fmin(lo, pc), index=out.index).rolling(scfg.atr_period).mean()
    f, s = (ema(out["close"], int(p[k])).to_numpy() for k in ("fast", "slow"))
    mins = _ny_minutes(out.index, p["server_tz"])
    closes = mins + tf

    # 4-hour candles on the 17:00 New York grid; a stub of less than 2 hours is no candle
    key = (mins + 7 * 60) // H4
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    end = np.r_[cut[1:], len(key)]
    full = (end - cut) * tf >= H4 // 2
    cut, end = cut[full], end[full]
    hc = pd.Series(c[end - 1])
    e1, e2, e3 = (ema(hc, int(p[k])).to_numpy() for k in ("htf_fast", "htf_slow", "htf_trend"))
    done = np.searchsorted((key[cut] + 1) * H4 - 7 * 60, closes, "right") - 1      # last one finished when this candle closes
    k = np.maximum(done, 0)
    out["trend"] = np.where(done >= 0, np.sign(hc.to_numpy() - e3)[k], 0) if len(hc) else 0
    out["lines"] = np.where(done >= 0, np.sign(e1 - e2)[k], 0) if len(hc) else 0
    hour = (closes // 60) % 24
    a, z = int(p["ny_from"]), int(p["ny_to"])
    out["hours"] = (hour >= a) & (hour < z) if a < z else (hour >= a) | (hour < z)         # from 17 to 11 runs over midnight
    if p["entry"] == "cross":
        up = f > s
        was = np.r_[up[:1], up[:-1]]
        out["buy"], out["sell"] = up & ~was, ~up & was
        return out
    if int(p["line_sma"]):
        f, s = out["close"].rolling(int(p["line_sma"])).mean().to_numpy(), float(p["line_slack_atr"]) * out["atr"].to_numpy()
        out["buy"], out["sell"] = _line_setups(o, h, c, f, s), _line_setups(-o, -lo, -c, -f, s)
        return out
    out["buy"] = _setups(o, h, c, f, s)
    out["sell"] = _setups(-o, -lo, -c, -f, -s)
    return out


def evaluate(ind_window: pd.DataFrame, scfg: StrategyCfg) -> Signal:
    if len(ind_window) < warmup(scfg) // 2:
        return flat("not enough candles for the 4-hour 200 EMA")
    p, last = _p(scfg), ind_window.iloc[-1]
    if not valid_atr(last):
        return flat("bad ATR")
    a, c = float(last["atr"]), float(last["close"])
    for d, side, far in ((LONG, "buy", "low"), (SHORT, "sell", "high")):
        if bool(last[side]) and last["trend"] == d and last["lines"] == d and bool(last["hours"]):
            dist = max((c - float(last[far])) * d + float(p["stop_atr"]) * a, float(p["min_stop_atr"]) * a)
            if p["entry"] == "cross":
                dist = float(p["stop_atr"]) * a
                return Signal(d, c, dist, float(p["target_r"]) * dist, a, f"{int(p['fast'])}/{int(p['slow'])} cross {side}")
            return Signal(d, c, dist, float(p["target_r"]) * dist, a, f"{int(p['line_sma'])} line {side}" if int(p["line_sma"]) else f"20/50 zone {side}")
    return flat("no setup")


def exit_signal(ind_window: pd.DataFrame, scfg: StrategyCfg, direction: int, bars_held: int) -> bool:
    """Out once a finished 4-hour candle is no longer on the trade's side of the 200 EMA."""
    return bool(_p(scfg)["use_trend_exit"]) and int(ind_window.iloc[-1]["trend"]) != direction
