"""Round 90 test 5: does the bot (bot/strategies/gold_playbook.py through bot/backtest.py) copy the research trades?

    python tools/round90.py bot     -> appends to results/round90/results.txt
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bot.backtest import load_econ, run_backtest  # noqa: E402
from bot.config import load_config  # noqa: E402

OUT = ROOT / "results/round90"
CFG = ROOT / "config_gold_playbook.yaml"
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def m30_from_m1():
    """30-minute bars on the server clock from XM minute data (spread = the bar's first minute, in points)."""
    d = pd.read_csv(ROOT / "data/m1/gold_m1.csv", parse_dates=["time"])
    d = d[d.time >= "2016-10-01"].set_index("time").sort_index()
    g = d.resample("30min")
    b = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(),
                      "spread": g.spread.first()}).dropna()
    return b


def to_ny(ts):
    t = pd.DatetimeIndex(ts).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York")
    return t.tz_localize(None)


def run(cfg, bars, start):
    r = run_backtest(cfg, bars, load_econ("GOLD"), verbose=False, start_at=pd.Timestamp(start))
    t = pd.DataFrame(r.trade_log)
    return r, t


def main():
    bars = m30_from_m1()
    V = pickle.load(open(OUT / "trades.pkl", "rb"))["bot"]
    # 1) big account so lot rounding does not distort R; no breaker; R = $ / planned risk
    cfg = load_config(CFG)
    cfg.capital.allocated = cfg.capital.hard_max = 1_000_000.0
    cfg.risk.base_risk_pct = cfg.risk.max_risk_pct = 0.5
    cfg.risk.daily_loss_limit = 1e12
    cfg.risk.min_equity_stop = 0.0
    cfg.backtest.use_bar_spread = False          # today's spread (scaled to the price), as the research
    r, t = run(cfg, bars, "2016-12-01")
    t["R"] = t.pnl / t.risk_amount
    t["ny"] = to_ny(t.open_time)
    a, b = pd.Timestamp("2017-02-01"), t["ny"].max()
    t = t[(t.ny >= a) & (t.ny <= b)]
    v = V[(V["T"] >= a) & (V["T"] <= b)].copy()
    v["bar"] = v["T"].dt.floor("30min")
    got = set(t.ny.dt.floor("30min"))
    match = float(v.bar.isin(got).mean())
    extra = int((~t.ny.dt.floor("30min").isin(set(v.bar))).sum())
    rr, rb = float(v.R.sum()), float(t.R.sum())
    ok5 = match >= 0.85 and abs(rb - rr) <= 0.25 * abs(rr)
    say("")
    say("D. Test 5 - the bot's own backtester (bot/strategies/gold_playbook.py, M30 bars from XM minute data, server clock):")
    say(f"   research trades {len(v)}, bot trades {len(t)}; research trades the bot also takes (same 30-min bar): {match:.0%}; "
        f"bot-only trades {extra}")
    say(f"   total R 2017-02..{b:%Y-%m}: research {rr:+.1f}R, bot {rb:+.1f}R ({(rb / rr - 1) if rr else np.nan:+.0%})")
    for lab, lo, hi in (("2017-22", "2017-02-01", "2023-01-01"), ("2023-24", "2023-01-01", "2025-01-01"), ("2025-26", "2025-01-01", "2027-01-01")):
        g = t[(t.ny >= lo) & (t.ny < hi)]
        h = v[(v["T"] >= lo) & (v["T"] < hi)]
        say(f"   {lab}: bot {len(g)} tr {g.R.mean():+.3f}R win {np.mean(g.R > 0):.0%} | research {len(h)} tr {h.R.mean():+.3f}R")
    say(f"   exits: " + ", ".join(f"{k} {v_}" for k, v_ in t.exit.value_counts().items()))
    say(f"   -> test 5 {'yes' if ok5 else 'NO'} (both at today's spread)")
    cfg.backtest.use_bar_spread = True
    _, tr_ = run(cfg, bars, "2016-12-01")
    tr_["R"] = tr_.pnl / tr_.risk_amount
    tr_["ny"] = to_ny(tr_.open_time)
    say("   (info) the bot with each year's RECORDED spreads (2017-22 about 2 x today's, relative to the price): " + " | ".join(
        f"{lab} {tr_[(tr_.ny >= lo) & (tr_.ny < hi)].R.mean():+.3f}R" for lab, lo, hi in
        (("2017-22", "2017-02-01", "2023-01-01"), ("2023-24", "2023-01-01", "2025-01-01"), ("2025-26", "2025-01-01", "2027-01-01"))))
    # 2) the real settings: $1,000, 2% a trade, $100 daily stop
    cfg2 = load_config(CFG)
    cfg2.backtest.use_bar_spread = False
    r2, t2 = run(cfg2, bars, "2017-01-01")
    t2["ny"] = to_ny(t2.open_time)
    say("")
    say("E. The bot as configured ($1,000, 2% a trade compounding, $100 daily stop, 0.01-lot minimum), 2017-2026, today's spread:")
    for lab, lo, hi in (("2017-22", "2017-01-01", "2023-01-01"), ("2023-24", "2023-01-01", "2025-01-01"), ("2025-26", "2025-01-01", "2027-01-01")):
        g = t2[(t2.ny >= lo) & (t2.ny < hi)]
        nd = len(pd.bdate_range(lo, min(pd.Timestamp(hi), pd.Timestamp("2026-11-27")) - pd.Timedelta(days=1)))
        say(f"   {lab}: {len(g)} trades, ${g.pnl.sum():+,.0f} = ${g.pnl.sum() / nd:+.2f} a trading day, "
            f"average risk ${g.risk_amount.mean():.0f} a trade")
    eq = pd.Series([e for _, e in r2.equity_curve], index=[x for x, _ in r2.equity_curve])
    say(f"   $1,000 -> ${r2.end_equity:,.0f}; worst drop ${r2.max_drawdown:,.0f} (floating included); "
        f"lowest balance ${eq.min():,.0f}; breaker days {r2.breaker_days}")
    yr = t2.groupby(t2.ny.dt.year).pnl.sum()
    say("   $ a year: " + ", ".join(f"{y} {p:+,.0f}" for y, p in yr.items()))
    with open(OUT / "results.txt", "a", encoding="utf-8") as f:
        f.write("\n" + "\n".join(L))


if __name__ == "__main__":
    main()
