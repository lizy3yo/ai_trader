"""Export real MT5 ticks (bid/ask) day by day to data/ticks/<symbol>_<yyyymmdd>.npz.
Small daily requests: one big copy_ticks_range call can crash the terminal link.

Usage: python tools/export_ticks.py --symbols GOLD,BTCUSD --from 2026-06-29 --to 2026-07-07
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import MetaTrader5 as mt5   # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", required=True)
    ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--to", dest="end", required=True)
    a = ap.parse_args()
    out = Path("data/ticks")
    out.mkdir(parents=True, exist_ok=True)
    if not mt5.initialize():
        raise SystemExit(f"MT5 init failed {mt5.last_error()}")
    d0, d1 = dt.date.fromisoformat(a.start), dt.date.fromisoformat(a.end)
    for sym in a.symbols.split(","):
        mt5.symbol_select(sym, True)
        d = d0
        while d < d1:
            p = out / f"{sym.lower()}_{d:%Y%m%d}.npz"
            if not p.exists() and (d.weekday() < 5 or sym.startswith("BTC")):
                a0 = dt.datetime(d.year, d.month, d.day)
                t = mt5.copy_ticks_range(sym, a0, a0 + dt.timedelta(days=1), mt5.COPY_TICKS_ALL)
                if t is None:
                    print(sym, d, "error", mt5.last_error(), flush=True)
                elif len(t):
                    np.savez_compressed(p, time_msc=t["time_msc"], bid=t["bid"], ask=t["ask"])
                    print(sym, d, len(t), "ticks, median spread", round(float(np.median(t["ask"] - t["bid"])), 5), flush=True)
                else:
                    print(sym, d, "0 ticks", flush=True)
            d += dt.timedelta(days=1)
    mt5.shutdown()


if __name__ == "__main__":
    main()
