"""Do the bot's own backtester and the round 110 research take the same trades? (no orders, no database writes)"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bot.backtest import run_backtest, load_csv_bars, load_econ
from bot.config import load_config
from bot.strategies import get_strategy
d = pd.read_pickle("results/round110/trades.pkl")
for c, st, sym in (("btc", "K4", "BTCUSD"), ("eth", "K4", "ETHUSD"), ("btc_add", "ADD", "BTCUSD"), ("eth_add", "ADD", "ETHUSD"), ("gold", "GB", "GOLD")):
    cfg = load_config(f"config_risk_{c}.yaml")
    cfg.capital.allocated = cfg.capital.hard_max = 1e6; cfg.risk.daily_loss_limit = 1e9; cfg.capital.compound = "bot"
    bars = load_csv_bars(cfg.backtest.data_csv)
    res = run_backtest(cfg, bars, load_econ(cfg.symbol), tracker=None, start_at=pd.Timestamp("2017-01-01"))
    b = pd.DataFrame(res.trade_log); b["R"] = b.pnl / b.risk_amount; b["open_time"] = pd.to_datetime(b.open_time)
    r = d[(d.stream == st) & (d.sym == sym) & (d.tin >= "2017-01-01") & (d.tin <= bars.index[-1])]
    rt = (r.tin + pd.Timedelta(hours=7)).to_numpy("datetime64[ns]"); bt = np.sort(b.open_time.to_numpy("datetime64[ns]"))
    near = lambda x, y: np.mean([np.abs(y - v).min() <= np.timedelta64(4, "h") for v in x]) * 100
    print(f"{c:8} bot {len(b):4d} trades avg {b.R.mean():+.2f}R | research {len(r):4d} avg {r.R.mean():+.2f}R | research trades the bot also takes "
          f"{near(rt, bt):.0f}%, bot trades also in research {near(bt, rt):.0f}%  (bars to {bars.index[-1]:%Y-%m-%d})")
    if st == "ADD":
        s = get_strategy("lt_kelt_add"); full = s.add_indicators(bars, cfg.strategy).lt_sig; need = s.warmup(cfg.strategy) + 50
        ix = np.r_[np.flatnonzero(full.to_numpy()[1000:]) + 1000, np.arange(1000, len(bars), 97)]
        same = sum(int(s.add_indicators(bars.iloc[i - need + 1:i + 1], cfg.strategy).lt_sig.iat[-1] == full.iat[i]) for i in ix)
        print(f"         live-size window ({need} bars) gives the same signal as full history: {same} of {len(ix)}")
