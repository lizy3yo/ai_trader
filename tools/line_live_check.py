"""The live bot only sees its last warmup + 50 candles. Does it give the same signals then as with the full history? python tools/line_live_check.py"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bot.backtest import load_csv_bars  # noqa: E402
from bot.config import load_config  # noqa: E402
from bot.strategies import ema_zone as Z  # noqa: E402

c = load_config(ROOT / "config_zone_btc.yaml").strategy
b = load_csv_bars(str(ROOT / "data/btc_long_h1.csv"))
w, full = Z.warmup(c) + 50, Z.add_indicators(b, c)
hit = ((full.buy & (full.trend == 1) & (full.lines == 1)) | (full.sell & (full.trend == -1) & (full.lines == -1))).to_numpy()
at = [i for i in np.flatnonzero(hit) if i >= w]
n, at = len(at), at + np.random.default_rng(1).choice(np.arange(w, len(b)), 150, False).tolist()
bad = 0
for i in at:
    s, f = (Z.evaluate(x, c) for x in (Z.add_indicators(b.iloc[i - w + 1:i + 1], c), full.iloc[:i + 1]))
    bad += (s.direction, round(s.sl_distance, 1)) != (f.direction, round(f.sl_distance, 1))
print(f"{n} signal candles and 150 random ones, seen with the last {w} candles only: {bad} different")
