"""Biggest win, biggest loss and worst stretch of every strategy on the report card
(real costs, whole history, 1 R = the amount risked on the trade).

  python tools/trade_extremes.py      -> results/trade_extremes.json + printout
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bot.backtest import load_csv_bars, load_econ, run_backtest   # noqa: E402
from tools.factory import _base                                   # noqa: E402
from tools.research import apply_params                           # noqa: E402

LEGS = {
    "sp500": ("US500Cash", "lm_meanrev", "D1", {"mode": "rsi2", "rsi_th": 15.0, "exit_ma": 3, "exit_rsi": 70.0, "max_hold": 10,
              "side": "long", "trend": 0, "cfg.atr_sl_mult": 3.0, "cfg.atr_tp_mult": 20.0, "cfg.cooldown_bars": 0, "cfg.ema_trend": 200}, None),
    "gold": ("GOLD", "trend_donchian", "H1", {"lookback": 360, "long_only": 1, "cfg.ema_trend": 400, "cfg.atr_sl_mult": 3.0,
             "cfg.atr_tp_mult": 5.0, "session.window": "09:00-23:00"}, "2013-06-01"),
    "jp225": ("JP225Cash", "lt_pullback", "D1", {"trig": "rsi", "n": 3, "thr": 10, "side": "long", "exit": "rec", "exit_n": 5,
              "cfg.ema_trend": 200, "cfg.atr_sl_mult": 3.0, "cfg.atr_tp_mult": 20.0, "cfg.max_hold_bars": 20, "cfg.cooldown_bars": 0}, None),
}


def summarize(R: pd.Series, when: pd.Series) -> dict:
    R = R.reset_index(drop=True)
    when = pd.to_datetime(when).reset_index(drop=True)
    eq = R.cumsum()
    dd = (eq.cummax().clip(lower=0) - eq)
    streak = best_streak = 0
    for r in R:
        streak = streak + 1 if r < 0 else 0
        best_streak = max(best_streak, streak)
    m = R.groupby(when.dt.to_period("M")).sum()
    y = R.groupby(when.dt.year).sum()
    return {"trades": int(len(R)), "best_R": round(float(R.max()), 2), "best_when": f"{when[R.idxmax()]:%Y-%m-%d}",
            "worst_R": round(float(R.min()), 2), "worst_when": f"{when[R.idxmin()]:%Y-%m-%d}",
            "avg_win_R": round(float(R[R > 0].mean()), 2), "avg_loss_R": round(float(R[R <= 0].mean()), 2),
            "max_dd_R": round(float(dd.max()), 1), "loss_streak": int(best_streak),
            "best_month_R": round(float(m.max()), 1), "worst_month_R": round(float(m.min()), 1),
            "best_year": f"{int(y.idxmax())} {y.max():+.1f}R", "worst_year": f"{int(y.idxmin())} {y.min():+.1f}R"}


def main() -> None:
    out = {}
    for key, (mk, strat, tf, p, start) in LEGS.items():
        cfg = apply_params(_base(mk), strat, tf, p)
        bars = load_csv_bars(f"data/{mk.lower()}_{tf.lower()}.csv")
        if start:
            bars = bars[bars.index >= start]
        tl = pd.DataFrame(run_backtest(cfg, bars, load_econ(mk), verbose=False).trade_log)
        out[key] = summarize(tl.pnl / tl.risk_amount, tl.close_time)
    t = pd.read_csv(ROOT / "results/video_usual/trades.csv")
    n = t[(t.rule == "GOLD_SCALP (Gold Scalping / Liquidity)") & (t.market == "US100Cash") & (t.k == 1.5) & (t.rr == 1.5)]
    out["nasdaq"] = summarize(n.R, n.ny)
    # index investing: monthly and yearly price changes of US500
    d = pd.read_csv(ROOT / "data/us500cash_d1.csv", parse_dates=["time"]).set_index("time").close
    mo, yr = d.resample("ME").last().pct_change().dropna(), d.resample("YE").last().pct_change().dropna()
    out["index"] = {"best_month": f"{mo.idxmax():%Y-%m} {100*mo.max():+.1f}%", "worst_month": f"{mo.idxmin():%Y-%m} {100*mo.min():+.1f}%",
                    "best_year": f"{yr.idxmax():%Y} {100*yr.max():+.1f}%", "worst_year": f"{yr.idxmin():%Y} {100*yr.min():+.1f}%",
                    "max_dd_pct": round(float(100 * (1 - d / d.cummax()).max()), 1)}
    (ROOT / "results/trade_extremes.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
