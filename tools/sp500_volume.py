"""Download daily volume for the same S&P 500 tickers as data/sp500/prices.pkl (yfinance).

  python tools/sp500_volume.py   -> data/sp500/volume.pkl (DataFrame, dates x tickers)
Used by the hunt re-test of the Minervini volume contraction pattern (batch 28).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    syms = pd.read_csv(ROOT / "data/sp500_members.csv").Symbol.str.replace(".", "-", regex=False).tolist()
    frames = []
    for k in range(0, len(syms), 50):
        d = yf.download(syms[k:k + 50], start="1994-01-01", auto_adjust=True, progress=False, group_by="column", threads=True)
        frames.append(d["Volume"])
        print(k + 50, "done", file=sys.stderr)
    v = pd.concat(frames, axis=1).astype("float64")
    v.to_pickle(ROOT / "data/sp500/volume.pkl", compression="gzip")
    print(f"{v.shape[1]} tickers, {v.index[0].date()} -> {v.index[-1].date()}")


if __name__ == "__main__":
    main()
