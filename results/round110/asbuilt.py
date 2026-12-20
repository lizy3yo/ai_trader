"""Round 110 check: the odds again, from the trades the five built configs take in the bot's own backtester."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import round110 as Y
from bot.backtest import run_backtest, load_csv_bars, load_econ
from bot.config import load_config

def main():
    z0, rows, out = pd.Timestamp("2017-01-01"), [], []
    for c in ("btc", "eth", "btc_add", "eth_add", "gold"):
        cfg = load_config(f"config_risk_{c}.yaml")
        cfg.capital.allocated = cfg.capital.hard_max = 1e6; cfg.risk.daily_loss_limit = 1e9; cfg.capital.compound = "bot"
        bars, ec = load_csv_bars(cfg.backtest.data_csv), load_econ(cfg.symbol)
        log = run_backtest(cfg, bars, ec, tracker=None, start_at=z0).trade_log
        per, vmin, step = Y.econ(cfg.symbol); last = bars.close.iloc[-1]
        for t in log:
            a, b = (pd.Timestamp(t[k]) for k in ("open_time", "close_time"))
            ratio = t["risk_amount"] / t["lots"] / per / bars.open[a]
            rows.append(((a - z0) / pd.Timedelta(days=1), (b - z0) / pd.Timedelta(days=1), t["pnl"] / t["risk_amount"], ratio * last * per, vmin, step, c, a))
    rows.sort(key=lambda r: r[0])
    d = pd.DataFrame(rows, columns=["a", "b", "R", "lot", "vmin", "step", "bot", "t"])
    d["per"] = d.t.map(Y.R.per_of)
    for c, g in d.groupby("bot"):
        out.append(f"  {c:8} avg R " + " / ".join(f"{g[g.per == p].R.mean():+.2f} (n {(g.per == p).sum()})" for p in Y.R.PER))
    day = lambda x: (pd.Timestamp(x) - z0) / pd.Timedelta(days=1)
    tr = [r[:6] for r in rows]; end = day("2026-11-06")
    pools = {"2017-22": (0.0, day("2023-01-01")), "2023-26": (day("2023-01-01"), end)}
    with Pool(2) as p:
        res = dict(zip(pools, p.map(Y.year_odds, [([x for x in tr if u <= x[0] < v], u, v, 1190 + i) for i, (u, v) in enumerate(pools.values())])))
    for s in Y.STARTS:
        for rk in Y.RISKS:
            rp = [Y.play([x for x in tr if x[0] >= day(y)], s, rk / 100) for y in ("2023-01-01", "2025-01-01")]
            out.append(f"  ${s:,.0f} {rk:2d}% | " + " | ".join(f"{k} ${v[0]:,.0f} x2 {100*v[1]:.0f}% down {100*v[2]:.0f}% bust {100*v[3]:.0f}% drop {100*v[4]:.0f}%"
                       for k, v in ((k, res[k][(s, rk)]) for k in pools)) + f" | replay 2023-> ${rp[0][0]:,.0f} (drop {100*rp[0][1]:.0f}%) 2025-> ${rp[1][0]:,.0f} (drop {100*rp[1][1]:.0f}%)")
    txt = "As built: five risk-taker configs, trades from bot/backtest.py (to 6 Nov 2026)\n" + "\n".join(out)
    (ROOT / "results/round110/asbuilt.txt").write_text(txt, encoding="utf-8"); print(txt)

if __name__ == "__main__":
    main()
