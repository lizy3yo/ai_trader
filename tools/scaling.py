"""Lot sizes and compounding of the report-card strategies (user request 2026-11-19).

Each strategy is replayed over its whole history with the LIVE sizing rules (bot/risk.py):
2% of the bot's equity per trade, profits and losses reinvested (compounding), lots rounded
down to the broker step, a trade skipped when even the minimum lot risks over 1.5 x 2%.
Starting accounts: $1,000 / $2,500 / $5,000 / $10,000 / $25,000. Real spreads and swaps.
The daily loss breaker is switched off so it does not distort the comparison.
Skipped trades = trades the same strategy takes on a $100,000 account minus trades taken here.

  python tools/scaling.py   -> results/scaling.json + printout
"""
from __future__ import annotations

import copy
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
from tools.trade_extremes import LEGS                             # noqa: E402

STARTS = [1000, 2500, 5000, 10000, 25000]
RISK = 2.0


def run(mk, strat, tf, p, start, capital):
    cfg = apply_params(_base(mk), strat, tf, p)
    cfg = copy.deepcopy(cfg)
    cfg.capital.allocated = cfg.capital.hard_max = float(capital)
    cfg.risk.base_risk_pct = cfg.risk.max_risk_pct = RISK
    cfg.risk.step_up_pct = 0.0
    cfg.risk.daily_loss_limit = 1e12
    cfg.risk.min_equity_stop = 0.0
    bars = load_csv_bars(f"data/{mk.lower()}_{tf.lower()}.csv")
    if start:
        bars = bars[bars.index >= start]
    res = run_backtest(cfg, bars, load_econ(mk), verbose=False)
    tl = pd.DataFrame(res.trade_log)
    yrs = (bars.index[-1] - bars.index[0]).days / 365.25
    return res, tl, yrs, bars.index[0], bars.index[-1]


def main() -> None:
    out = {}
    for key, (mk, strat, tf, p, start) in LEGS.items():
        _r, full, _y, _a, _b = run(mk, strat, tf, p, start, 100000)
        rows = []
        for cap in STARTS:
            res, tl, yrs, t0, t1 = run(mk, strat, tf, p, start, cap)
            if tl.empty:
                rows.append({"start": cap, "trades": 0, "skipped": len(full)})
                continue
            eq = np.r_[cap, cap + tl.pnl.cumsum().to_numpy()]
            peak = np.maximum.accumulate(eq)
            yr = pd.to_datetime(tl.close_time).dt.year
            rows.append({
                "start": cap, "final": round(float(res.end_equity)), "years": round(yrs, 1),
                "cagr_pct": round(100 * ((res.end_equity / cap) ** (1 / yrs) - 1), 1),
                "max_dd_pct": round(float(100 * ((peak - eq) / peak).max()), 1),
                "trades": int(len(tl)), "skipped": int(len(full) - len(tl)),
                "lots_first": float(tl.lots.iloc[:10].median()), "lots_last": float(tl.lots.iloc[-10:].median()),
                "lots_min": float(tl.lots.min()), "lots_max": float(tl.lots.max()),
                "risk_first": round(float(tl.risk_amount.iloc[:10].median()), 1) if "risk_amount" in tl else None,
                "risk_last": round(float(tl.risk_amount.iloc[-10:].median()), 1) if "risk_amount" in tl else None,
                "first_year": int(yr.iloc[0]), "last_year": int(yr.iloc[-1]),
            })
        out[key] = {"market": mk, "tf": tf, "from": f"{_a:%Y-%m}", "to": f"{_b:%Y-%m}", "rows": rows}
        print(key, json.dumps(rows, indent=0), flush=True)
    # Nasdaq lead: R sequence compounded at 2% (no lot rounding; 4 months only)
    t = pd.read_csv(ROOT / "results/video_usual/trades.csv")
    n = t[(t.rule == "GOLD_SCALP (Gold Scalping / Liquidity)") & (t.market == "US100Cash") & (t.k == 1.5) & (t.rr == 1.5)]
    rows = []
    for cap in STARTS:
        eq = cap * np.cumprod(1 + RISK / 100 * n.R.to_numpy())
        e2 = np.r_[cap, eq]
        peak = np.maximum.accumulate(e2)
        rows.append({"start": cap, "final": round(float(eq[-1])), "months": 4,
                     "max_dd_pct": round(float(100 * ((peak - e2) / peak).max()), 1), "trades": int(len(n))})
    out["nasdaq"] = {"market": "US100Cash", "tf": "M1/M15", "from": "2026-07", "to": "2026-11", "rows": rows}
    # index: lump sum and monthly
    d = pd.read_csv(ROOT / "data/us500cash_d1.csv", parse_dates=["time"]).set_index("time").close
    ratio = float(d.iloc[-1] / d.iloc[0])
    out["index"] = {"from": f"{d.index[0]:%Y-%m}", "to": f"{d.index[-1]:%Y-%m}",
                    "lump": {str(c): round(c * ratio) for c in STARTS}}
    (ROOT / "results/scaling.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out["nasdaq"], indent=0), json.dumps(out["index"], indent=0))


if __name__ == "__main__":
    main()
