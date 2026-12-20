"""The 7 income-system strategies the dashboard can run and analyse.

Each entry points at the bot's own config file (the bot code is not changed).
min_capital: smallest account at which the broker's minimum lot still fits 2% risk
(from tools/income_system.py); below it the bot skips its trades.
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

STRATEGIES = [
    {
        "key": "gold_trend", "config": "config.yaml", "name": "Gold Trend Breakout",
        "symbol": "GOLD", "timeframe": "H1", "style": "Trend following", "status": "Strong",
        "min_capital": 1617,
        "rule": "Buys when gold breaks its highest high of the last 360 hours while above the 400-hour EMA "
                "(09:00-23:00 server time). Stop 3 x ATR, target 5 x ATR. Longs only.",
        "evidence": "Luck score 3.17, beats random entries; profit factor 1.6-2.15 over 25 years. "
                    "Profits come mostly from big gold rallies; no clean final exam.",
    },
    {
        "key": "spx_dip", "config": "config_us500_rsi2.yaml", "name": "S&P 500 Dip Buyer",
        "symbol": "US500Cash", "timeframe": "D1", "style": "Mean reversion", "status": "Proven",
        "min_capital": 828,
        "rule": "Buys when RSI(2) < 15. Exits on a close above the 3-day average, RSI(2) > 70 or after 10 days. "
                "3 x ATR disaster stop. Longs only.",
        "evidence": "Passed the one-try final exam on hidden 2023-09 to 2026-11 data (luck score 3.05). "
                    "73% winners.",
    },
    {
        "key": "jp225_pullback", "config": "config_jp225_pullback.yaml", "name": "Japan 225 Pullback",
        "symbol": "JP225Cash", "timeframe": "D1", "style": "Mean reversion", "status": "Passed",
        "min_capital": 99,
        "rule": "Buys when RSI(3) < 10 and price is above the 200-day EMA. Exits on a close above the 5-day "
                "average or after 20 days. 3 x ATR disaster stop.",
        "evidence": "Passed the final exam but on very few trades (11, luck score 1.27).",
    },
    {
        "key": "eth_keltner", "config": "config_eth_keltner.yaml", "name": "ETH Keltner Breakout",
        "symbol": "ETHUSD", "timeframe": "H4", "style": "Trend following", "status": "Passed",
        "min_capital": 75,
        "rule": "Buys at the next 4-hour open after a close above EMA(24) + 2 x ATR(24). Exits after a close "
                "below EMA(24). 3 x ATR backup stop. Longs only.",
        "evidence": "BTC + ETH: luck score 4.9, beats all random entries, survives double spread. "
                    "Weaker since 2021.",
    },
    {
        "key": "btc_keltner", "config": "config_btc_keltner.yaml", "name": "BTC Keltner Breakout",
        "symbol": "BTCUSD", "timeframe": "H4", "style": "Trend following", "status": "Passed",
        "min_capital": 841,
        "rule": "Buys at the next 4-hour open after a close above EMA(24) + 2 x ATR(24). Exits after a close "
                "below EMA(24). 3 x ATR backup stop. Longs only.",
        "evidence": "Same rule and evidence as ETH Keltner. Half the profit comes from the 10 best trades.",
    },
    {
        "key": "us100_vbo", "config": "config_nq_vbo.yaml", "name": "US100 Volatility Breakout",
        "symbol": "US100Cash", "timeframe": "M1", "style": "Intraday breakout", "status": "Passed",
        "min_capital": 400,
        "rule": "New York cash session: trades the first touch of 09:30 open +/- 0.5 x yesterday's session range. "
                "Stop at the 09:30 open, no target, flat at 15:55 NY. One trade a day.",
        "evidence": "XM 1-minute data 2017-2026: every year positive, luck score 4.4, survives double spread; "
                    "2025-26 exam (never tuned on) positive.",
    },
    {
        "key": "us500_vbo", "config": "config_spx_vbo.yaml", "name": "US500 Volatility Breakout",
        "symbol": "US500Cash", "timeframe": "M1", "style": "Intraday breakout", "status": "Passed",
        "min_capital": 250,
        "rule": "Same rule as the US100 breakout on the S&P 500 cash index.",
        "evidence": "Confirms the US100 result (luck score 3.1).",
    },
]

BY_KEY = {s["key"]: s for s in STRATEGIES}


def load_base_config(key: str) -> dict:
    with open(ROOT / BY_KEY[key]["config"], encoding="utf-8") as f:
        return yaml.safe_load(f)


def base_settings(key: str) -> dict:
    raw = load_base_config(key)
    return {
        "magic": int(raw["magic"]),
        "risk_pct": float(raw["risk"]["base_risk_pct"]),
        "allocated": float(raw["capital"]["allocated"]),
        "daily_loss_limit": float(raw["risk"]["daily_loss_limit"]),
    }


def backtest_csv(key: str) -> Path:
    return ROOT / "data" / "backtests" / (Path(BY_KEY[key]["config"]).stem + ".csv")
