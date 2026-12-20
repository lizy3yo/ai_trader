"""Build tracker records for videos tested before the hunt (rounds up to 25) from
results/yt_hunt/backfill_full.json -> results/yt_hunt/seed/<id>.json (one document each, for ArtifactData).

  python tools/yt_tracker_seed.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/yt_hunt/seed"

# rule tested, the video's own claim, style  (rounds 23-25: the rules written in the round protocols)
R = {
 # round 25
 "BEST MACD Trading Strategy 86 Win Rate": ("MACD cross below zero + price above EMA200, stop past EMA200, 1.5R", "86% win rate", "Swing", "R25", "Real win rate 23-43%; loses on every chart"),
 "Bollinger Band RSI Trading Strategy That Actually Works": ("Bollinger(30,2) + RSI(13) 25/75 mean reversion, target the middle band (+ narrow-band filter, + divergence)", "Actually works", "Swing", "R25", "Loses on every chart and session"),
 "EASY Scalping Strategy For Day Trading High Win Rate Strategy": ("SMA 20/50/100 aligned + pullback + Williams fractal, 1.5R", "High win rate", "Scalping", "R25", "-0.62R per trade on 1-minute; +0.04 to +0.11R before the spread"),
 "The Heikin Ashi Trading Strategy Simple Effective": ("Heikin Ashi doji + 2 confirming candles (+ Stochastic), 1.5R", "Simple, effective", "Swing", "R25", "Loses on every chart"),
 "Four Price Action Secrets The Ultimate Guide To Price Action": ("Marubozu level retest; 3-ATR mean reversion to SMA50; weak vs strong pullbacks", "Top 5% secrets", "Swing", "R25", "All three rules lose"),
 "How To Identify Trends in Markets Never Guess Again": ("3 SuperTrends agree / SuperTrend + EMA200 / SuperTrend + Ichimoku cloud", "Never guess again", "Trend", "R25", "Closest to break-even, still negative after costs"),
 "How to Avoid False Breakouts My Secret Technique": ("Momentum-candle breakout of a 2-touch range, half at 1.5R, Chandelier trail", "Secret technique", "Swing", "R25", "Loses (-0.39R on 15-minute)"),
 # round 24
 "Highly Profitable DEMA SuperTrend Trading Strategy": ("DEMA200 + SuperTrend(12,3) flip, exit on the opposite flip", "+130% in 100 trades, 60% wins", "Day trading", "R24", "Loses on every chart"),
 "How To Double Your Account Size Within 30 Days": ("SSL(20) + Chaikin Money Flow + volatility oscillator, exit on opposite SSL", "+280%, 60% wins", "Day trading", "R24", "Loses"),
 "I Tested This Strategy And It Profited 1040": ("Fibonacci 0.5-0.618 box, retest, limit at 0.88, target the high", "+1040%, 62% wins", "Swing", "R24", "Wins only 10-15%; loses"),
 "I Tested A CRAZY RSI Scalping Strategy 100 Times": ("Chandelier Exit + RSI(25) over SMA150 + EMA200, 4 partial targets", "Did pretty good", "Scalping", "R24", "Loses"),
 "The Strategy That Made Him 1.1 Million In 12 Months": ("Donchian 96 touch + Large Trade Index + volume, 2R (5-minute)", "Larry Williams $1.1M", "Day trading", "R24", "Loses"),
 "How I Made 70536 Day Trading in 60 Days": ("09:30-11:00 sweep of the prior day high/low + structure shift + FVG", "$70,536 in 60 days", "Day trading", "R24", "Loses badly (-0.54R)"),
 "I Found an UPGRADED Version of The Heiken Ashi": ("Smoothed Heikin Ashi flip + pullback, half at 1.5R", "2x more profitable", "Swing", "R24", "Loses; tight stop makes the spread 0.2-0.36R"),
 "This Indicator Predicts The Future": ("Pattern projection + SSL McGinley 200 + volume oscillator", "Spot on", "Swing", "R24", "Wins 51-59% but loses money"),
 "The Trading Strategy That Made Him 82 Million": ("Kullamagi momentum base breakout on 54 US stocks", "100-300% moves", "Swing", "R24", "Median trade -1R; average rides on one +200R trade"),
 "The Trading Strategy That Made Him 153 Million": ("BNF: 20% below the 25-day average + RSI<30 + MACD turn", "$13k to $153M", "Swing", "R24", "Almost never triggers outside crashes; no edge on stocks"),
 "If Your Chart Does This... BUY": ("3 shrinking drops + RSI divergence + EMA50/pivot/level break", "Easy reversal", "Swing", "R24", "Loses"),
 "Best Finviz Screener Settings Find Stocks Before They EXPLODE": ("Technical parts of 3 Finviz presets on 54 US stocks", "Stocks before they explode", "Swing", "R24", "None beat random picks"),
 "How To Know Where to Set Your Stop Loss": ("Stop at swing low vs swing low - 1 ATR on the same entries", "Stops hit less often", "Education", "R24", "True (76% -> 64% stopped) but still loses"),
 "Warren Buffet How To Invest in 2022": ("Monthly index buying vs waiting in cash when the market looks expensive", "Index fund + patience", "Investing", "R24", "Monthly index buying works; waiting in cash adds nothing (2.63x vs 2.64x)"),
 "The ULTIMATE Fibonacci Retracement Tool Guide - Best Tips Tricks": ("Respected Fibonacci level + confirmation, half at the swing high", "Best tips", "Swing", "R24", "Loses"),
 "I Found The 4 BEST Confirmation Indicators": ("SuperTrend / EMA cross with and without Donchian ribbon or all-green filters", "Fewer false signals", "Swing", "R24", "Filters cut trades; the rest still lose"),
 "I Tested The MACD - Does It Actually Make Money": ("MACD long-only / short-only vs buy-and-hold; 2/60/2 'best settings'", "Gold long-only beats holding", "Trend", "R24", "Trails buy-and-hold (4.7%/yr vs 12.5%)"),
 "The ONLY Candlestick Pattern Guide Youll EVER NEED": ("7 candlestick patterns at 2-touch support/resistance", "Know where price goes", "Swing", "R24", "All lose"),
 "How To Find Stocks To Day Trade": ("Low float + news catalysts", "Big gainers", "Day trading", "R24", "Needs float and news data we do not have"),
 "Secret Formula For Drawing Support Resistances": ("H1 zones + lower-chart break, target the next level", "35% in 30 minutes", "Day trading", "R24", "Loses"),
 "How Hedge Funds Manipulate The Stock Market": ("Volume spike on a small candle -> long", "Spot manipulation", "Education", "R24", "Loses"),
 "How To Get AMAZING Entries My Secret Technique": ("Supply/demand limit at the zone middle after a break of structure", "15:1 reward", "Swing", "R24", "Loses"),
 "The Most Powerful Strategy Ive Found Yet...": ("False breakout + 2 lower lows + limit at the FVG middle", "Succeeds most of the time", "Day trading", "R24", "Loses"),
 "Triangle Trading Pattern Tips My Secret Strategy": ("Triangle breakout, measured-move target", "Hits target with ease", "Swing", "R24", "Loses"),
 "I Tested Divergences - Do They Actually Make Money": ("Close at an N-day low while RSI is not; exit above the prior high", "81% wins, PF 4.93", "Swing", "R24", "82% wins reproduced, but only 22 trades; longer versions lose"),
 "I Created An Indicator To Copy Hedge Funds": ("Order block first touch + confirmation candle", "Copy hedge funds", "Swing", "R24", "Loses (a look-ahead bug was fixed first)"),
 "How To Start Trading Stocks As A Complete Beginner - Ep.4": ("Long lower wick -> up", "Wicks predict direction", "Education", "R24", "Loses"),
 "I Reveal My Reversal Strategy AMAZING": ("Liquidity grab of a pivot + break of the grab candle", "Amazing reversals", "Swing", "R24", "Loses"),
 "The ULTIMATE Supply Demand Guide My Secrets": ("First return to a zone with an aggressive move + BOS (+FVG)", "3x more accurate zones", "Swing", "R24", "Loses"),
 "Get PERFECT Entries Using Fibonacci Retracement": ("Williams fractals leg, limit at 0.382, stop below 0.618", "Perfect entries", "Swing", "R24", "Loses"),
 # round 23
 "How She Made MILLIONS Using The MACD": ("MACD 3/10/16 'Anti' pullback (Linda Raschke)", "Made millions", "Swing", "R23", "Wins 53-55% but loses (target closer than stop)"),
 "Youre Using The RSI WRONG...": ("RSI 80/20 on 3 charts + 2-bar break; RSI pullback to 50", "Use RSI right", "Swing", "R23", "First rule almost never triggers; second loses"),
 "How I Avoid False Breakouts New Technique": ("Equal-lows sweep into a higher-chart FVG", "Avoid false breakouts", "Day trading", "R23", "Loses"),
 "I Found A Secret To Fair Value Gaps": ("FVG with 6 factors vs plain FVG retests", "Secret to FVGs", "Day trading", "R23", "Both lose"),
}
SPECIAL = {
 "BEST Gold Scalping Strategy Beginner to PRO": ("1h + 15m structure, 15m zone, 1m sweep + close back; usual exits", "Beginner to PRO", "Scalping", "R16-R22",
     "Loses on 10 of 11 markets; on the Nasdaq +0.15R per trade (best of 1,782 tries, per-day luck score 2.3) -> demo forward test", "Watch"),
}


def style_of(t: str) -> str:
    s = t.lower()
    if "scalp" in s:
        return "Scalping"
    if any(k in s for k in ("invest", "politician", "buffet")):
        return "Investing"
    if any(k in s for k in ("first candle", "silver bullet", "day trad", "1.4 million")):
        return "Day trading"
    if any(k in s for k in ("learn to trade", "become more profitable", "grow a small", "technical analysis", "claude")):
        return "Education"
    return "Swing"


def main() -> None:
    rows = json.loads((ROOT / "results/yt_hunt/backfill_full.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for r in rows:
        if r.get("missing"):
            continue
        key = Path(r["file"]).stem
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": r.get("views") or None, "subs": r.get("subs") or None, "uploaded": r.get("upload_date", ""),
               "family": None, "verdict": "Fail", "round": "R16-R22"}
        if key in R:
            rule, claim, style, rnd, note = R[key]
            doc.update(rule=rule, claim=claim, style=style, round=rnd, note=note, family=rule)
            if key == "How To Find Stocks To Day Trade":
                doc["verdict"], doc["family"] = "Not testable", None
            if key == "Warren Buffet How To Invest in 2022":
                doc["verdict"] = "Pass"
        elif key in SPECIAL:
            rule, claim, style, rnd, note, verdict = SPECIAL[key]
            doc.update(rule=rule, claim=claim, style=style, round=rnd, note=note, verdict=verdict,
                       family="Gold-scalping sweep entry (Nasdaq lead)", avgR=0.152, t=2.3, mkts="1/11", trades=952,
                       best_session="Asia 19-03 NY")
        else:
            doc.update(rule="Rules from the video, tested in rounds 16-22", claim="", style=style_of(key),
                       note="Tested before the hunt; every rule lost after real costs (results/WHAT_WORKS.md)",
                       family=None)
            if key == "I Copied Politicians Trades For a Month":
                doc.update(verdict="Not testable", note="Needs politicians' trade records, which we do not have")
            if key == "Investing For Beginners Start With Just 100":
                doc.update(verdict="Pass", note="Monthly index investing: $200/month -> about 2.8x the money paid in (2011-2026)")
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (OUT / f"{r['id']}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        n += 1
    print(n, "records written to", OUT)


if __name__ == "__main__":
    main()
