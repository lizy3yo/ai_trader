"""Title screen for the rest of the hunt (2026-11-26): sort the unwatched videos with a promising title (triage score >= 5)
into (a) families already tested -> 'duplicate_title' (no transcript needed: the user asked not to re-analyse duplicates)
and (b) new families -> the candidate pool for the next batches.

  python tools/yt_family_screen.py [--apply]   -> results/yt_hunt/pool.csv (+ registry statuses with --apply)

A title is a duplicate only when it names a tested family AND no untested idea. Anything unclear stays in the pool.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H        # noqa: E402
import tools.yt_triage as T      # noqa: E402

# families tested in rounds 16-25 and hunt batches 1-17 (results/WHAT_WORKS.md); pattern -> family label
TESTED = [
    (r"\brsi\b|relative strength index|connors|rsi ?2\b|rsi\(2\)", "RSI family (tested many times)"),
    (r"\bmacd\b", "MACD family"),
    (r"bollinger|\bbb\b|%b\b", "Bollinger family"),
    (r"super ?trend", "SuperTrend family"),
    (r"\bema\b|\bsma\b|moving average|\bma\b|golden cross|death cross|\d+ ?(day|period) (ma|average)|200 ?day|hull|\bhma\b|kama|t3\b|dema|tema", "Moving-average family"),
    (r"ichimoku|kijun|tenkan", "Ichimoku family"),
    (r"stoch", "Stochastic family"),
    (r"parabolic|\bsar\b", "Parabolic SAR family"),
    (r"heikin|heiken", "Heikin Ashi family"),
    (r"\bict\b|smart money|\bsmc\b|order ?block|fair value gap|\bfvg\b|liquidity|silver bullet|\bcrt\b|candle range theory|turtle soup|wyckoff|market structure|\bbos\b|choch|inducement|premium.{0,10}discount|\bamd\b|power of 3|judas", "ICT / SMC / liquidity family"),
    (r"supply (and|&) demand|support (and|&) resistance|\bs ?(&|and) ?r\b|key levels?", "Supply-demand / support-resistance family"),
    (r"fibonacci|\bfib\b|golden (zone|ratio|pocket)|0\.618|61\.8", "Fibonacci family"),
    (r"elliott", "Elliott Wave"),
    (r"opening range|\borb\b|first (5|15|30)[- ]?min|first candle|first hour|9[:.]?30|new york open|ny open|market open", "Opening-range / first-candle family"),
    (r"london (breakout|open|session)|asian (range|session)|asia (range|session)|session (breakout|range)", "Session-range breakout family"),
    (r"vwap", "VWAP family"),
    (r"donchian|turtle|channel breakout|(20|55)[- ]day (high|breakout)", "Donchian / Turtle family"),
    (r"keltner", "Keltner family"),
    (r"\badx\b|\bdmi\b", "ADX family"),
    (r"williams ?%? ?r\b|%r\b", "Williams %R"),
    (r"\bcci\b", "CCI family"),
    (r"squeeze|ttm", "Squeeze family"),
    (r"inside bar|outside bar|engulfing|hammer|doji|pin ?bar|candlestick pattern|marubozu|morning star", "Candlestick-pattern family"),
    (r"head (and|&) shoulders|double (top|bottom)|triangle|flag pattern|wedge|cup (and|&) handle|chart pattern", "Chart-pattern family"),
    (r"pivot", "Pivot points"),
    (r"darvas|livermore|52[- ]week", "52-week-high / box breakout"),
    (r"grid|martingale", "Grid / martingale"),
    (r"\bdca\b|dollar[- ]cost|lump sum|buy the dip", "DCA vs dip vs lump sum"),
    (r"60 ?/ ?40|all[- ]weather|permanent portfolio|golden butterfly|three[- ]fund|3[- ]fund|boglehead|90 ?/ ?10|risk parity|portfolio backtest", "Static allocation portfolios"),
    (r"sell in may|santa|turn of (the )?month|end of (the )?month|seasonal|halloween|january effect|day of (the )?week|monday|tuesday|friday|opex|options expiration|holiday|fomc", "Calendar / seasonal family"),
    (r"momentum (strategy|investing|rotation)|dual momentum|relative strength rotation|sector rotation|etf rotation", "Momentum / rotation family"),
    (r"pairs? trad|cointegrat|statistical arbitrage|stat arb", "Pairs trading"),
    (r"gap (fill|fade|and go|up)|overnight", "Gap / overnight family"),
    (r"alligator|fractal|awesome oscillator", "Bill Williams family"),
    (r"\bnr7\b|narrow range|inside day", "Narrow-range breakout"),
    (r"ssl|ut ?bot|qqe|chandelier|waddah|laguerre|follow line|choppiness|range filter", "TradingView indicator combo family"),
    (r"volume profile|order flow|footprint|delta|cvd|market profile|point of control|\bpoc\b", "Volume profile / order flow family"),
    (r"renko|z[- ]?score", "Renko / z-score mean reversion"),
    (r"leveraged etf|tqqq|upro|sso\b|3x", "Leveraged ETF family"),
    (r"swing failure|\bsfp\b", "Swing failure pattern"),
    (r"break (and|&) retest|retest", "Break and retest family"),
    (r"larry williams|volatility breakout", "Larry Williams volatility breakout"),
    # hunt batches 18-28 (added for search round 5)
    (r"gann|square of 9", "Gann"),
    (r"coppock", "Coppock Curve"),
    (r"minervini|vcp|trend template", "Minervini trend template / VCP"),
    (r"moon|lunar", "Moon phases"),
    (r"the strat|timeframe continuity", "The Strat"),
    (r"trend ?line", "Trendline breaks"),
    (r"zig ?zag", "ZigZag channel"),
    (r"mfi|market facilitation", "MFI"),
    (r"halving", "Bitcoin halving cycle (watch)"),
    (r"triple screen|force index|elder.?s? impulse", "Elder Triple Screen / Force Index"),
]
NEW_HINT = re.compile(r"\b(natural gas|nat ?gas|carry|funding rate|basis trade|vix|volatility (risk premium|target\w*)|"
                      r"trend following|cta|managed futures|time series|machine learning|neural|ai|chatgpt|lstm|regime|correlation|"
                      r"breadth|advance.?decline|cot|commitment of traders|sentiment|fear (and|&) greed|news|cpi|nfp|on.?chain|mvrv|"
                      r"weekend|kelly|position sizing|stop loss|trailing stop|take profit|exit rules?)\b", re.I)


# not a strategy (tutorials about backtesting itself) or not testable with our data (options, binary options,
# fundamentals screens, single-country stock markets we have no data for)
NOT_STRATEGY = re.compile(r"how to (backtest|use|read|code|build|create|make|set ?up|automate)|backtesting (mistake|tutorial|session|software|tool|course|explained|for beginners)|"
                          r"tutorial|course|lesson\b|\bep\.? ?\d|episode|pine ?script|\bpython\b|\bmql[45]?\b|\bea builder|strategy ?quant|"
                          r"no ?code|walk.?forward (matrix|analysis explained)|monte carlo|profit factor|understand|explained|"
                          r"mistakes?\b|why (most|you|your)|journal|replay|prop firm (challenge|rules)|funded", re.I)
NOT_TESTABLE = re.compile(r"option|0 ?dte|iron condor|wheel|covered call|straddle|strangle|credit spread|calendar spread|leaps|"
                          r"binary|pocket option|quotex|iq option|deriv|volatility ind|boom|crash \d|"
                          r"f[- ]?score|piotroski|garp|p/?e\b|price[- ]to|book value|earnings yield|roe\b|debt|cash quality|"
                          r"fundamental|value[- ]momentum|quality factor|small[- ]cap (growth|value)|dividend|insider|13f|congress|"
                          r"fcf|free cash flow|yield|earnings|kalshi|polymarket|prediction market|investar|nifty|bank ?nifty|sensex|reliance|psx|kse|jse|\bnse\b|\bbse\b|tadawul|indian stock", re.I)


def classify(title: str):
    t = title.lower()
    fams = [lab for pat, lab in TESTED if re.search(pat, t)]
    newish = bool(NEW_HINT.search(t))
    return fams, newish


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--min-score", type=int, default=5)
    a = ap.parse_args()
    reg = H.load_reg()
    pool, dup = [], Counter()
    for r in reg.values():
        if r["status"] != "new":
            continue
        sc = T.score(r["title"])
        if sc < a.min_score:
            continue
        if NOT_STRATEGY.search(r["title"]):
            dup["Not a strategy (tutorial / about backtesting itself)"] += 1
            if a.apply:
                r.update(status="skipped", note="title: tutorial or about backtesting itself, no strategy")
            continue
        if NOT_TESTABLE.search(r["title"]):
            dup["Not testable here (options, binary options, fundamentals, Indian/other stock markets)"] += 1
            if a.apply:
                r.update(status="not_testable_title", note="title: options / binary / fundamentals / market we have no data for")
            continue
        fams, newish = classify(r["title"])
        if fams and not newish:
            dup[fams[0]] += 1
            if a.apply:
                r.update(status="duplicate_title", family=fams[0], note="title names a family already tested; not transcribed")
            continue
        pool.append({"id": r["id"], "score": sc, "fams": "; ".join(fams), "views": r.get("views", ""),
                     "channel": r["channel"], "title": r["title"], "query": r.get("query", "")})
    pool.sort(key=lambda x: (-x["score"], x["title"]))
    with (ROOT / "results/yt_hunt/pool.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pool[0]))
        w.writeheader()
        w.writerows(pool)
    if a.apply:
        H.save_reg(reg)
    print(f"duplicates by title: {sum(dup.values())}; pool (new or unclear family): {len(pool)}")
    for k, v in dup.most_common():
        print(f"  {v:5d}  {k}")


if __name__ == "__main__":
    main()
