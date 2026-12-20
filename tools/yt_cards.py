"""Report cards for every strategy that passed (tracker artifact, collection "cards").

  python tools/yt_cards.py    -> results/yt_hunt/cards/<id>.json (then uploaded to the tracker's "cards" collection)

Numbers come from results/WHAT_WORKS.md and the batch result files named on each card. Grades: A strong, B good with
caveats, C weak, D poor or not practical. "Fits your account" = the $294 XM demo account (2026-11-26).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Y = "https://www.youtube.com/watch?v="


def sc(k, g, note):
    return {"k": k, "g": g, "note": note}


def fig(label, value):
    return {"label": label, "value": value}


CARDS = {
 "sp500_dip": dict(order=1, kind="Trading", grade="A", name="S&P 500 RSI(2) dip-buyer", market="US500 daily", status="Bot built, on demo",
  verdict_line="The only strategy that passed every check, including the one-try final exam on hidden recent data. Several hunt videos repeat it (Turnaround Tuesday, QS pullback, Volume RSI).",
  entry="Buy when RSI(2) drops below 15 on the US500 daily chart.", exit="Close above the 3-day average, RSI(2) above 70, or after 10 days.",
  stop="3 x ATR disaster stop. Longs only.",
  numbers=[fig("trades 2011-26", "292"), fig("winners", "73%"), fig("profit factor", "1.88"), fig("max drop at 1% risk", "-4.9%"),
           fig("final exam, 65 trades", "+0.11R, t 3.05")],
  scores=[sc("Evidence", "A", "292 trades, and it passed the hidden 2023-26 exam."),
          sc("Robustness", "B", "Works only on the US S&P 500; failed on 10 other indices."),
          sc("Recent years", "B", "Exam years passed; 2018 lost, 2020 and 2022 flat."),
          sc("Fits your account", "A", "US500 minimum lot fits; 1-2 trades a month.")],
  weak=["Only the US S&P 500.", "Small edge per trade: it needs many trades to show.", "Losing year 2018."],
  next="Keep it as the core trading strategy on the demo.", video_title="Earlier research rounds (config_us500_rsi2.yaml)", video_url="", channel=""),
 "crypto_keltner": dict(order=2, kind="Trading", grade="B+", name="Crypto Keltner breakout", market="BTC + ETH, 4-hour", status="Demo bot built, not started",
  verdict_line="The strongest crypto find and the one the demo bot uses. Only Ethereum can trade at the current $294 account size.",
  entry="A 4-hour close above EMA(24) + 2 x ATR(24): buy at the next open.", exit="Next open after a close below the EMA(24) middle line.",
  stop="The bot adds a 3 x ATR backup stop (the video uses none; the edge holds with it).",
  numbers=[fig("trades", "412"), fig("per trade (R = 2 ATR)", "+1.10R"), fig("luck score", "t 4.9"), fig("winners", "41%"),
           fig("bot backtest profit factor", "ETH 2.04 · BTC 2.00")],
  scores=[sc("Evidence", "A", "412 trades, t 4.9; beats all 200 random long entries."),
          sc("Robustness", "A", "Holds with length 12/36, band x1/x3, double spread, 8h bars and a late fill."),
          sc("Recent years", "C", "Since 2021 +0.45R per trade (t 2.4); 2025-26 weak."),
          sc("Fits your account", "B", "ETH fits now; BTC needs about $1,400.")],
  weak=["Crypto only: flat on the other 9 markets.", "Half the profit came from the 10 best trades.",
        "Same edge as the Bollinger + Force Index card (+0.74 correlation): run one."],
  next="Start run_crypto_keltner.bat on the demo and judge it after a few months.",
  video_title="Backtesting Keltner Channel Strategy on Bitcoin", video_url=Y + "DhnwMO6bjQg", channel="Roman - AlgoTrading Strategies"),
 "crypto_bbforce": dict(order=3, kind="Trading", grade="B", name="Crypto Bollinger breakout + Force Index exit", market="BTC + ETH, 4-hour", status="Backtest only",
  verdict_line="Passes every check, but it is the same crypto-trend edge as the Keltner card. Treat it as the backup, not a second strategy.",
  entry="Close above the Bollinger(40, 2.5) upper band while above EMA(200): buy at the next open.",
  exit="Next open after the EMA(55) of the Force Index crosses below 0.", stop="2 x ATR backup stop. Longs only.",
  numbers=[fig("trades", "243"), fig("per trade", "+1.47R"), fig("luck score", "t 4.8"), fig("winners", "42%"), fig("at 1% risk, 2016-26", "37.9%/yr, -18%")],
  scores=[sc("Evidence", "A", "243 trades, t 4.8; both coins and both halves positive."),
          sc("Robustness", "A", "Holds with stop 1.5/3 ATR, no EMA filter, a late fill, double spread and 8h bars."),
          sc("Recent years", "C", "2025-26 made only a small gain."),
          sc("Fits your account", "B", "ETH fits; BTC needs about $560 at 2% risk.")],
  weak=["55% of the profit came from the 10 best trades.", "A 9-loss streak in the test.", "Overlaps 45% of the Keltner trades."],
  next="Keep as the backup to the Keltner bot; no separate bot needed.",
  video_title="I Tested a Bollinger Bands + Force Index Strategy for 6 Years", video_url=Y + "85aAcgxpiJU", channel="Quant Tactics"),
 "tlt_eom": dict(order=4, kind="Trading", grade="B-", name="TLT end-of-month long", market="Long-term Treasuries (TLT), daily", status="Needs an ETF or bond-futures broker",
  verdict_line="A small, steady bond seasonal that is unrelated to stocks and crypto. A second video from the same channel confirms it.",
  entry="Buy TLT at the close of the 4th-last trading day of the month (the 7th-last also works).", exit="Sell at the month's last close.",
  stop="None. Long side only: the short half is fragile.",
  numbers=[fig("trades 2002-26", "292"), fig("per trade", "+0.30%"), fig("luck score", "t 3.8"), fig("per year, invested 14% of the time", "3.5%"),
           fig("worst drop (holding TLT -48%)", "-13%")],
  scores=[sc("Evidence", "B", "292 trades, t 3.8; a second video agrees."),
          sc("Robustness", "A", "3rd/5th/7th-last day and IEF (t 4.2) all hold; beats 99.9% of random windows."),
          sc("Recent years", "C", "2023-26: -1%, 0%, +8%, -2%."),
          sc("Fits your account", "D", "No TLT on XM, and the return is small.")],
  weak=["Small return.", "Flat in the last few years.", "Needs a different broker."],
  next="A small add-on for an ETF account; skip it on XM.", video_title="4 Bond Trading Strategies (Backtested)", video_url=Y + "pgZaqAC7_ks",
  channel="Quantified Strategies", also=[{"title": "4 Bond Trading Strategies (Rules and Backtest)", "url": Y + "N7PnyY132fk"}]),
 "index_monthly": dict(order=5, kind="Investing", grade="A", name="Monthly S&P 500 index investing", market="S&P 500 index fund, monthly", status="Any index-fund broker",
  verdict_line="The simplest and best-supported way to build S&P wealth. No timing rule tested in the hunt beat it.",
  entry="Put the same amount into an S&P 500 index fund every month.", exit="Never sell; keep buying through drops.", stop="None.",
  numbers=[fig("$200/month, 2011-26", "$36.8k -> ~$102k"), fig("index price growth 2011-26", "13.2%/yr"), fig("long-run history", "~10%/yr"),
           fig("worst drop on the way", "-34%")],
  scores=[sc("Evidence", "A", "Decades of market history behind it."), sc("Robustness", "A", "No settings to fit; lump sum and DCA both work."),
          sc("Recent years", "A", "Strong 2011-26."), sc("Fits your account", "B", "Best in an index-fund account; an XM US500 CFD charges overnight fees.")],
  weak=["Drops of 30-55% happen (2008: -55%) and must be sat through.", "Depends on the US market."],
  next="For the S&P wealth goal, automate a monthly buy in a low-cost index fund.", video_title="Investing For Beginners (Start With Just $100)",
  video_url=Y + "J5Gy_nYIO1o", channel="TradingLab", also=[{"title": "Warren Buffett: How You Need To Invest in 2024", "url": Y + "PNjf8_f5nZE"}]),
 "risk_parity_vt": dict(order=6, kind="Investing", grade="B", name="Risk parity with a volatility target", market="SPY / TLT / GLD, monthly", status="Needs an ETF broker with margin",
  verdict_line="About the S&P's return with well under half its worst drop. A close cousin of the max-Sharpe portfolio.",
  entry="Each month, weight SPY, TLT and GLD inverse to their 60-day volatility.", exit="Scale the whole portfolio to 10% yearly volatility (up to 2x), rebalanced monthly.",
  stop="None. The volatility target cuts exposure when markets get rough.",
  numbers=[fig("per year 2007-26", "10.8%"), fig("worst drop (SPY -55%)", "-21%"), fig("Sharpe (SPY 0.73)", "0.95"), fig("robustness checks", "7 of 10")],
  scores=[sc("Evidence", "B", "19 years of monthly data; beats SPY and 60/40 on risk."),
          sc("Robustness", "B", "Holds with a 12% target, 20-day window, 1.5x cap, +1.5% borrowing cost and no gold."),
          sc("Recent years", "C", "2017-26: 10.3%/yr vs SPY 14.1%."), sc("Fits your account", "D", "Not possible on XM; needs ETFs and margin.")],
  weak=["Uses leverage up to 2x.", "Trails stocks in strong bull markets."],
  next="For an ETF account, choose this or the max-Sharpe portfolio, not both.",
  video_title="I Backtested Ray Dalio's Strategy. Here's Why Hedge Funds Love It.", video_url=Y + "AQV4B8jR9Rw", channel="Perspicium Analytics"),
 "max_sharpe": dict(order=7, kind="Investing", grade="B", name="Walk-forward max-Sharpe portfolio", market="QQQ / SPY / GLD / VNQ / TLT, yearly", status="Needs an ETF broker",
  verdict_line="The S&P's return with a much smaller worst drop. Most of the gain comes from holding some gold.",
  entry="Each January, pick the max-Sharpe weights from the past 3 years only, at most 35% per fund.", exit="Hold for the year, then pick again.", stop="None.",
  numbers=[fig("per year 2008-26", "10.8%"), fig("worst drop (SPY -52%)", "-29%"), fig("Sharpe (SPY 0.76)", "0.94"), fig("settings that pass", "26 of 32")],
  scores=[sc("Evidence", "B", "18 years, but only one decision a year."), sc("Robustness", "B", "Passes in 26 of 32 settings and in both halves on risk."),
          sc("Recent years", "B", "Still ahead on risk in the second half."), sc("Fits your account", "D", "Needs an ETF broker, not XM.")],
  weak=["Mostly a gold-diversification effect.", "The video's own weights looked into the future; our test fixed that."],
  next="ETF account option, the same idea as risk parity.", video_title="I Backtested Harry Markowitz's Portfolio Math vs. Classic 60/40",
  video_url=Y + "yJAKpqx0kvg", channel="AlgoVantages"),
 "ninety_ten": dict(order=8, kind="Investing", grade="C", name="90/10 stocks and short bonds", market="S&P 500 + short-term bonds, yearly", status="Needs an ETF broker",
  verdict_line="Passes the investing bar by a hair. It behaves almost exactly like holding the index.",
  entry="Hold 90% S&P 500 index and 10% short-term bonds.", exit="Rebalance once a year.", stop="None.",
  numbers=[fig("per year 2007-26 (SPY 10.2%)", "9.5%"), fig("worst drop (SPY -55%)", "-50%"), fig("Sharpe (SPY 0.72)", "0.74")],
  scores=[sc("Evidence", "C", "Barely different from holding the index."), sc("Robustness", "B", "Simple, nothing to fit."),
          sc("Recent years", "B", "Tracks the index."), sc("Fits your account", "C", "Needs an ETF broker.")],
  weak=["Almost the same as the index, with a little less return."], next="Only if you want a slightly calmer index portfolio.",
  video_title="Best Portfolio for Long-Term Investing: Backtested Results", video_url=Y + "FYCmh00SHGA", channel="GeneZ Finance"),
}


def main() -> None:
    out = ROOT / "results/yt_hunt/cards"
    out.mkdir(parents=True, exist_ok=True)
    for k, c in CARDS.items():
        (out / f"{k}.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    print(len(CARDS), "cards written")


if __name__ == "__main__":
    main()
