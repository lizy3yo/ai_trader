"""Round 110: the five built configs month by month (closed trades, % of the balance at the start of the month)."""
import sys, heapq
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from bot.backtest import run_backtest, load_csv_bars, load_econ
from bot.config import load_config
rows = []
for c in ("btc", "eth", "btc_add", "eth_add", "gold"):
    cfg = load_config(f"config_risk_{c}.yaml")
    cfg.capital.allocated = cfg.capital.hard_max = 1e6; cfg.risk.daily_loss_limit = 1e9; cfg.capital.compound = "bot"
    for t in run_backtest(cfg, load_csv_bars(cfg.backtest.data_csv), load_econ(cfg.symbol), tracker=None, start_at=pd.Timestamp("2017-01-01")).trade_log:
        rows.append((pd.Timestamp(t["open_time"]), pd.Timestamp(t["close_time"]), t["pnl"] / t["risk_amount"]))
rows.sort()
out = ["Five risk-taker configs, month by month. $ = on a $1,650 balance at the start of the month. Exact sizing (no lot rounding)."]
for rk in (0.02, 0.05, 0.10):
    bal, op, ev = 1.0, [], []
    for a, b, r in rows + [(pd.Timestamp("2099-01-01"),) * 2 + (0.0,)]:
        while op and op[0][0] <= a:
            x, p = heapq.heappop(op); bal += p; ev.append((x, bal))
        heapq.heappush(op, (b, r * rk * bal))
    s = pd.Series([v for _, v in ev], index=[t for t, _ in ev])
    m = s.resample("ME").last().ffill(); ret = (m / m.shift(1).fillna(1.0) - 1)
    for nm, q in (("2017-22", ret["2017":"2022"]), ("2023-24", ret["2023":"2024"]), ("2025-26", ret["2025":"2026-10"]), ("2023-26", ret["2023":"2026-10"])):
        run = best = 0
        for v in q: run = run + 1 if v <= 0 else 0; best = max(best, run)
        d = q * 1650
        out.append(f"  {rk:.0%} {nm}: {len(q)} months, up {100*(q>0).mean():.0f}%, middle ${d.median():+.0f} ({q.median():+.1%}), usual range ${d.quantile(.25):+.0f} to ${d.quantile(.75):+.0f}, "
                   f"best ${d.max():+.0f}, worst ${d.min():+.0f} ({q.min():.0%}), months with +50%: {(q>=.5).sum()}, doubled: {(q>=1).sum()}, longest run without a winning month {best}")
    if rk == 0.05:
        out.append("     2025-26 by month: " + " ".join(f"{i:%b%y} {v:+.0%}" for i, v in ret["2025":"2026-10"].items()))
txt = "\n".join(out); (ROOT / "results/round110/monthly.txt").write_text(txt, encoding="utf-8"); print(txt)
