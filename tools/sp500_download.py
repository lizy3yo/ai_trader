"""Download daily prices (dividend/split adjusted) for the current S&P 500 members (yfinance).

  python tools/sp500_download.py   -> data/sp500/prices.pkl (dict of DataFrames: Open, Close, High, Low)
Used by the YouTube hunt (Rayner Teo Bollinger 200/4 test). Current members only = survivorship bias.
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
        part = syms[k:k + 50]
        d = yf.download(part, start="1994-01-01", auto_adjust=True, progress=False, group_by="column", threads=True)
        frames.append(d)
        print(k + len(part), "done", file=sys.stderr)
    full = pd.concat(frames, axis=1)
    out = {f: full[f].astype("float32") for f in ("Open", "High", "Low", "Close")}
    pd.to_pickle(out, ROOT / "data/sp500/prices.pkl", compression="gzip")
    c = out["Close"]
    print(f"{c.shape[1]} tickers, {c.index[0].date()} -> {c.index[-1].date()}, with data: {int(c.notna().any().sum())}")


if __name__ == "__main__":
    main()
