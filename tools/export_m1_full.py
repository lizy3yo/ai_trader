"""Export the full 1-minute history the XM MT5 terminal serves (needs "Max bars in chart" raised; read-only).

  python tools/export_m1_full.py [SYMBOL ...]   -> data/m1/<symbol>_m1.csv  (time, OHLC, tick_volume, spread)

Pulls half-year chunks from 2015 to now with copy_rates_range and merges them. No orders, no account changes.
"""
from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bot import mt5_client as mc          # noqa: E402
from bot.config import load_config        # noqa: E402

UNIVERSE = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD",
            "GOLD", "BTCUSD", "ETHUSD", "US500Cash", "US100Cash", "US30Cash", "GER40Cash"]


def main() -> None:
    import MetaTrader5 as mt5
    syms = sys.argv[1:] or UNIVERSE
    out = ROOT / "data/m1"
    out.mkdir(parents=True, exist_ok=True)
    mc.connect(load_config().mt5)
    for s in syms:
        try:
            mc.ensure_symbol(s)
        except Exception as e:                       # symbol missing on this server
            print(f"{s}: skipped ({e})", flush=True)
            continue
        parts = []
        for y in range(2015, datetime.now().year + 1):
            for m0, m1 in ((1, 7), (7, 13)):
                a = datetime(y, m0, 1)
                b = datetime(y + (m1 == 13), 1 if m1 == 13 else m1, 1)
                r = None
                for _ in range(4):
                    r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, a, b)
                    if r is not None:
                        break
                    time.sleep(2)
                if r is not None and len(r) > 100:
                    parts.append(pd.DataFrame(r))
        if not parts:
            print(f"{s}: no 1-minute history", flush=True)
            continue
        d = pd.concat(parts).drop_duplicates("time").sort_values("time")
        d["time"] = pd.to_datetime(d["time"], unit="s")
        d[["time", "open", "high", "low", "close", "tick_volume", "spread"]].to_csv(out / f"{s.lower()}_m1.csv", index=False)
        print(f"{s}: {len(d):,} bars {d.time.iloc[0]} -> {d.time.iloc[-1]}", flush=True)
    mc.shutdown()


if __name__ == "__main__":
    main()
