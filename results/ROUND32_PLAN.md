# Round 32 plan (written 2026-12-01, before any result): let the "storm is coming" signal choose when trend bots enter

The user: "do it" (round 31 follow-up). Round 31's timing model predicts, every hour, the chance of a 1-daily-range move
(either way) within 8 hours; on unseen years its top-tenth hours had such a move 18-23% of the time vs 4-7% normally.
Direction stays with price: the trend system decides buy or sell, the storm score only decides whether to take it.
Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD. Storm scores: round 31
(`results/round31/scores.pkl`, TIMING) - learnt on 2017-22 for 2023-24 and on 2017-24 for 2025-26.

## Trend systems
- **KELTNER-4H** (the crypto bots' rule) on all 10 markets, both directions: 4-hour bars (NY clock); middle = EMA(24) of
  closes, ATR(24); buy when a close crosses above middle + 2 ATR, sell when it crosses below middle - 2 ATR; exit at the
  next bar's open after a close back through the middle; stop 3 ATR. One position per market.
- **DONCHIAN-1H** (the gold bot's rule) on all 10 markets, both directions: buy on the first 1-hour close above the prior
  360 bars' high with the close above EMA(400) (sell mirror); stop 3 x ATR(14), target 5 x ATR(14). One position per market.
- **LIVE BOTS**: the gold trend bot, BTC Keltner and ETH Keltner trades from their own backtests
  (`data/backtests/config*.csv`, R = profit / risk), times converted from server time to New York.
Fills, costs and swaps as rounds 29-31 (minute data, today's XM spread, stop wins ties).

## Filters (storm score at the hour the trade is decided)
- **STORM-ONLY**: take the trade only if the score is in the market's top 30% of hours.
- **NOT-CALM**: skip the trade if the score is in the market's calmest 30% of hours.
Cut-offs per market from earlier hours only: 2017-22 scores for 2023-24; 2017-24 scores for 2025-26.
3 systems x 2 filters = 6 candidates. Trades without a score (no valid hour) are left out of the comparison.

## Pass (each candidate) - in BOTH 2023-24 and 2025-26
1. Kept trades average more R than the removed trades.
2. The kept trades' average beats >= 95% of 1,000 random filters that keep the same number of trades.
3. Money at equal pain: kept $/month x (all trades' worst drop / kept trades' worst drop) >= all trades' $/month.
4. KELTNER-4H and DONCHIAN-1H: step 1 also holds at 1.5 x today's spread.
Shown: average R by storm third (calm / middle / storm) for every system and period, and each live bot before / after.
2017-22 uses in-sample scores (reference only). Tool: `tools/round32.py` -> `results/round32/results.txt`.

## Result (2026-12-01, `results/round32/results.txt`): 0 of 6 pass - one near miss, one consistent hint
Engine: entries/exits use the round 30-31 functions (checked minute by minute there). Cross-check: the research DONCHIAN-1H
gold longs share the entry hour with 136 of the gold bot's 185 backtest trades since 2017 (bars on NY clock vs server
clock differ), so the LIVE BOTS line uses the bots' own backtest trades.

**Hint (consistent): trend entries in CALM hours do worse.** Average R per trade on the unseen years:
| System | 2023-24 calm / middle / storm third | 2025-26 calm / middle / storm third |
|---|---|---|
| KELTNER-4H (10 markets) | -0.10 / -0.04 / +0.04 | -0.16 / +0.07 / +0.07 |
| DONCHIAN-1H (10 markets) | -0.04 / -0.15 / -0.03 | -0.19 / -0.02 / +0.04 |
| LIVE BOTS (gold, BTC, ETH) | +0.30 (7 trades) / -0.20 / +0.67 | +0.26 (3) / -0.09 / +0.31 |

**Near miss: KELTNER-4H STORM-ONLY** - kept trades +0.04R vs removed -0.06R (2023-24) and +0.08R vs -0.04R (2025-26);
$/month at equal drop -$18 -> +$41 and +$20 -> +$71; but it beats random filters only 85% / 88% (needs 95%) -> fail.
**Live bots:** STORM-ONLY made 2023-24 better (+0.73R vs +0.53R a trade, beats random 99%) but not 2025-26 (69%; BTC
$2 -> $0 a month, gold $28 -> $19 a month). Most live-bot entries are already in storm hours (77-80%), so a filter has
little to remove. NOT-CALM removes too few trades to matter.
Status: FAILED (pre-registered gate). Watch: "skip trend entries in the calmest third of hours". No bot written, live
bots NOT changed.
