"""Write hunt batch 7 verdicts: tracker documents (results/yt_hunt/seed_b7/<id>.json) + registry statuses.

  python tools/yt_batch7_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 7 verdicts (results/yt_hunt/batch7_results.txt)
 "3fJviYYwibU": ("Day trading", "46% win at 2R, about +45% in 6 months (112 trades, 1% risk)", "Nasdaq, NY session: EMA10 below EMA34, Momentum(10) pops above zero during a pullback to EMA34 while Momentum(34) stays below zero, then crosses back -> enter; swing stop, 2R; one trade a day",
                 "EMA 10/34 + momentum zero-line re-cross", "Fail", "tested", {"avgR": 0.09, "t": 0.5, "win": 48, "mkts": "1/1", "trades": 50},
                 "US100 M5 (2025-26): +0.09R per trade, t 0.5 (noise); M1 -0.40R; 11 markets M5 -0.35R"),
 "5fnRfgDgcHI": ("Investing", "About 7%/yr with a 21% worst drop (S&P 2008: -51%)", "40% long bonds, 30% stocks, 15% intermediate bonds, 7.5% gold, 7.5% commodities; rebalance yearly",
                 "All-Weather static allocation", "Fail", "tested", {},
                 "2006-2026: 6.4%/yr, worst drop -23%, Sharpe 0.81 vs SPY 10.6%/yr, -55%, 0.74. Much calmer, but gives up 4%/yr (our bar needs return within 1%/yr); quarterly rebalance the same. Video's numbers confirmed"),
 "LX1dEz_ax7Q": ("Swing", "13.9%/yr 1995-2021 on Russell 1000 stocks, 56% win", "Stock closes above Bollinger(200, 4) while the index is above its 300-day SMA -> buy; sell after a close below Bollinger(200, 0.5) lower band; 10 positions, rank by 300-day rate of change",
                 "Bollinger 200/4 trend breakout on stocks", "Inconclusive", "tested", {"trades": 8},
                 "Only 8 signals in 14 years on the 54 US stocks we have (the rule is rare: ~1 per 1,000 stocks a month), so no verdict: it needs a ~1,000-stock universe"),
 "2GAAK_JhNW0": ("Scalping", "More wins than losses in 100 trades (no numbers)", "EURUSD 1-min, London-NY: after a break of structure, buy limit at the 0.618 retracement of the impulse, stop beyond the swing, target the swing high (1:1.6)",
                 "Fibonacci 0.618 retracement entry", "Fail", "tested", {"avgR": -0.935, "t": -76.9, "win": 3, "mkts": "0/1", "trades": 1100},
                 "On 1-min EURUSD the spread is usually bigger than the whole stop (median 1.4x), so 97% lose; M5 on 11 markets still -0.55R per trade"),
 "iHHEL_x5g1k": ("Scalping", "85.5% win rate in 100 trades (title only)", "1-min: close breaks the Ichimoku cloud, Hull Suite (60 x 3) green and price above it -> enter; stop at the swing, 1.5R",
                 "Ichimoku cloud break + Hull MA", "Fail", "tested", {"avgR": -0.62, "t": -75.5, "win": 15, "mkts": "0/11", "trades": 12199},
                 "Loses on every market on M1 (-0.62R) and M5 (-0.41R); win rate 15-24%, nowhere near 85%"),
 "0tU2gfUhPN4": ("Day trading", "One 4R example trade (no totals)", "GBPUSD 1h: in a 20-bar consolidation, price breaks the range low -> buy stop at the 5-bar high back inside (cancel 10% of range beyond), stop 0.3%, target 4R (mirror upthrust)",
                 "Wyckoff spring / upthrust (false range break)", "Fail", "tested", {"avgR": -0.13, "t": -1.8, "win": 18, "mkts": "0/1", "trades": 712},
                 "GBPUSD H1 -0.13R per trade; 11 markets H1 -0.26R, H4 -0.63R; another false-breakout fade that fails like Turtle Soup"),
 "FC1nbtIp-jM": ("Day trading", "70% win rate over 200 trades claimed; coder got 40% win", "MACD cross below zero + above EMA200 + Parabolic SAR below price (mirror)",
                 "MACD + 200 EMA", "Duplicate", "duplicate", {}, "MACD + 200 EMA family already tested (fails); the Parabolic SAR side filter and unspecified exits add nothing testable"),
 "dRrNRc_aUS4": ("Swing", "+$284,520 on 1 NQ contract 2010-2026, 72% win", "Daily RSI(2) crosses below 30 -> buy next open, 2 ATR stop, sell when RSI(2) crosses above 70",
                 "RSI(2) index mean reversion", "Duplicate", "duplicate", {}, "RSI(2) / deep-pullback index family already tested; 30/70 crosses and a 2 ATR stop are small variations"),
 "pdPUxxqg9aQ": ("Day trading", "95% win rate over 1,000 tests (title only)", "First 15-min candle range on NQ; enter on the second break after price re-enters the box",
                 "First candle / opening range", "Duplicate", "duplicate", {}, "First-candle / opening-range family already tested; no stop or target given (paid course)"),
 "k3pUVQMHsP8": ("Investing", "Beat the Nifty 50 over 5 years (no numbers)", "Indian stocks at a new 52-week high, top 20 by 6-month momentum, equal weight, monthly rebalance", None,
                 "Not testable", "not_testable", {}, "Needs an Indian single-stock universe with market caps; no results quoted"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b7"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 7",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 7", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
