"""Monthly dollars of the recommended demo set: crypto Keltner (BTC + ETH) + gold trend bot, bot's own backtester, fixed $33 a trade."""
import contextlib, io, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "results/round112"))
import asbuilt as B
NAMES = {"btc_keltner": "config_btc_keltner.yaml", "eth_keltner": "config_eth_keltner.yaml", "gold": "config.yaml"}
from bot.backtest import run_backtest, load_csv_bars, load_econ
from bot.config import load_config


def one(n):
    with contextlib.redirect_stdout(io.StringIO()):
        cfg = load_config(str(ROOT / NAMES[n]))
    cfg.capital.allocated = cfg.capital.hard_max = 1e6; cfg.risk.daily_loss_limit = 1e9; cfg.capital.compound = "bot"
    tl = run_backtest(cfg, load_csv_bars(cfg.backtest.data_csv), load_econ(cfg.symbol), tracker=None, start_at=pd.Timestamp("2017-01-01")).trade_log
    return n, pd.Series([33 * t["pnl"] / t["risk_amount"] for t in tl], index=pd.DatetimeIndex([t["close_time"] for t in tl])), cfg.backtest.data_csv


if __name__ == "__main__":
    with Pool(3) as p:
        got = p.map(one, NAMES)
    S = {n: s for n, s, _ in got}
    P = {"crypto": ["btc_keltner", "eth_keltner"], "gold": ["gold"], "both": list(NAMES)}
    print({n: (len(s), str(s.index.max())[:10]) for n, s in S.items()})
    out = []
    for k, v in P.items():
        x = pd.concat([S[n] for n in v]).sort_index()
        for a, b in (("2017-01", "2022-12"), ("2023-01", "2024-12"), ("2025-01", "2026-10"), ("2023-01", "2026-10")):
            m = x.resample("ME").sum().reindex(pd.date_range(a, pd.Period(b).end_time.normalize(), freq="ME"), fill_value=0)
            y = x[a:b]; eq = y.cumsum(); dd = (eq - eq.cummax().clip(lower=0)).min()
            run = mx = 0
            for q in m: run = run + 1 if q <= 0 else 0; mx = max(mx, run)
            out.append(f"{k:7} {a}..{b} avg ${m.mean():+.0f} middle ${m.median():+.0f} up {100 * (m > 0).mean():.0f}% usual ${m.quantile(.25):+.0f}..${m.quantile(.75):+.0f} best ${m.max():+.0f} worst ${m.min():+.0f} drop ${dd:.0f} dry {mx} trades/mo {len(y) / len(m):.1f}")
    g, c = (pd.concat([S[n] for n in P[k]]).resample("ME").sum() for k in ("gold", "crypto"))
    i = g.index.union(c.index); out.append(f"monthly correlation gold/crypto {np.corrcoef(g.reindex(i, fill_value=0), c.reindex(i, fill_value=0))[0, 1]:+.2f}")
    t = "\n".join(out); print(t); (ROOT / "results/round113/combo.txt").write_text(t, encoding="utf-8")
