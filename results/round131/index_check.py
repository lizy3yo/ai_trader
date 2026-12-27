"""Do the three index bots of the team take the tested trades? Bot code on the last ~6 months of 1-minute bars (breakouts) and on all daily bars (dip-buyer).
Also: is $33 enough for the smallest lot today? python results/round131/index_check.py us100 | us500 | dip | lots"""
import dataclasses, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from bot.backtest import load_csv_bars, load_econ, run_backtest  # noqa: E402
from bot.config import load_config  # noqa: E402
from bot.strategies import get_strategy  # noqa: E402
w = sys.argv[1]


def run(name, bars=None, start=None, big=True):
    c = load_config(ROOT / f"config_team_{name}.yaml")
    e = load_econ(c.symbol)
    if big:
        c.capital.allocated = c.capital.hard_max = 1e7
        c.risk.daily_loss_limit, e = 1e9, dataclasses.replace(e, volume_max=1e12)
    b = load_csv_bars(str(ROOT / c.backtest.data_csv)) if bars is None else bars
    t = pd.DataFrame(run_backtest(c, b, e, verbose=False, start_at=start).trade_log)
    t["R"] = t.pnl / t.risk_amount
    return t, c, e, b


if w in ("us100", "us500"):
    c = load_config(ROOT / f"config_team_{w}.yaml")
    b = load_csv_bars(str(ROOT / c.backtest.data_csv))
    b = b[b.index >= b.index[-1] - pd.Timedelta(days=230)]
    start = b.index[0] + pd.Timedelta(days=50)
    t = run(w, b, start)[0]
    T = pickle.load(open(ROOT / "results/round128/paths.pkl", "rb"))[0]
    G0 = pd.date_range("2017-01-01", "2026-12-01", freq="h")
    a = pd.DataFrame([(G0[x[3]].normalize(), "LONG" if x[2] > 0 else "SHORT", x[7]) for x in T if x[0] == w.upper() + " breakout"], columns=["day", "d", "R"])
    t["day"] = pd.to_datetime(t.open_time).dt.normalize()
    lo, hi = max(t.day.min(), a.day.min()), min(t.day.max(), a.day.max())
    j = t[t.day.between(lo, hi)].merge(a[a.day.between(lo, hi)], on="day", how="outer", suffixes=("_bot", "_test"))
    k = j.dropna()
    print(f"{w}: {lo:%Y-%m-%d} to {hi:%Y-%m-%d}: bot {j.R_bot.notna().sum()} trades, test {j.R_test.notna().sum()}, same day {len(k)}, same direction {(k.direction == k.d).sum()}, result within 0.1R {(abs(k.R_bot - k.R_test) < .1).sum()} | sum bot {j.R_bot.sum():.1f}R, test {j.R_test.sum():.1f}R")
elif w == "dip":
    t = run("us500_dip", start=pd.Timestamp("2017-01-01"))[0]
    T = pickle.load(open(ROOT / "results/round128/paths.pkl", "rb"))[0]
    a = [x[7] for x in T if x[0] == "S&P 500 dip-buyer"]
    print(f"dip-buyer: bot {len(t)} trades {t.R.sum():.1f}R, test {len(a)} trades {sum(a):.1f}R")
else:
    for n in ("gold", "btc", "eth", "us500_dip"):                                  # stop sizes of the last year against the smallest lot
        c = load_config(ROOT / f"config_team_{n}.yaml")
        e, b, S = load_econ(c.symbol), load_csv_bars(str(ROOT / c.backtest.data_csv)), get_strategy(c.strategy.name)
        i = S.add_indicators(b, c.strategy)
        i = i[i.index >= i.index[-1] - pd.Timedelta(days=182)]
        r = i.atr * c.strategy.atr_sl_mult * e.money_per_price_unit_per_lot() * e.volume_min
        print(f"{n}: smallest lot {e.volume_min} risks ${r.median():.0f} (middle of the last 6 months), 90% under ${r.quantile(.9):.0f}, highest ${r.max():.0f}; "
              + "; ".join(f"at a ${q:,.0f} balance (2% = ${.02 * q:.0f}, limit ${.03 * q:.0f}) too big {100 * (r > .03 * q).mean():.0f}% of the time" for q in (1650, 1400, 1000)))
