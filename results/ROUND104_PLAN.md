# Round 104 plan (written 2026-12-10, before any result of this round): the video trader's EMA rejection + trailing stops

The user sent a short video (85 s, a female day trader short Apple via puts, live with a streamer; transcribed with
faster-whisper, frames checked) and asked: "check more on confluence and what about a trailing stop loss, and check
every ema, check also this in the video on how she trades".

## What she does (from the video)
- Intraday chart, one moving average (green line, "the 9 MA"); price below it and falling.
- Entry after weakness: "that green candle, a very long wick above it ... a lot of bearish pressure"; short.
- First stop "at this lower high"; then trails: "my new stop-loss is going to be this high", "move my stop to ...
  where consolidation was". Notes a psychological level (225) and "volume imbalance". No fixed target or
  reward-to-risk ("I don't really look at ... any risk to reward"). Exits when price slows and turns back up.
She trades Apple; Apple is outside the standard test universe, so the method is tested on GOLD, 7 FX majors, BTC, ETH.

## Rules (sell side; buy side is the mirror)
- Trend: close below EMA(n), EMA falling over the last 5 bars.
- Setup candle: its high reaches the EMA (high >= EMA) but it closes below it; upper wick >= 50% of the candle's
  range (any colour); its high is below the highest high of the previous 20 bars (a lower high). No signal if one fired
  in the previous 3 bars. Sell at the next bar's open.
- Stop 0.1 ATR(14) above the setup candle's high. Stops under 3 spreads skipped. Out after 300 bars at most.
- EMA lengths ("every EMA"): 5, 8, 9, 10, 13, 20, 21, 34, 50, 89, 100, 200. Bars: 5-minute, 15-minute, 1-hour.
- Exits:
  - T1 swing trail (hers): after each new swing high below the stop (2-bar fractal, known 2 bars later), move the
    stop to 0.1 ATR above it.
  - T2: out at the next open after a close back above the EMA (stop unchanged).
  - T3: ATR trail (chandelier): lowest low since entry + 3 ATR.
  - T4: fixed 2R target, no trail (for comparison).
  - T5: stop to break-even at +1R, then the swing trail.
- Confluences (filters on the same trades): Q0 none; Q1 psychological level (setup high within 0.3 ATR of a round
  number: gold 10, FX 0.0050 / JPY 0.50, BTC 1,000, ETH 50); Q2 EMA200 side; Q3 London + New York hours (03:00-12:00
  New York); Q4 Q2 + Q3.
- Trades may overlap (every signal is taken), so a confluence is a pure filter on the same trades.
Tries: 12 EMAs x 3 bar sizes x 5 exits x 5 confluences = 900 per group (FX / GOLD / CRYPTO), 2,700 in all.

## Costs, gate (same as rounds 99-103)
Today's XM spread + 1.5 x check; swaps; minute-path stops. $ = R x $33 a trade (x 0.30 for the $500 x 2% account).
BUILD 2017-22: n >= 100, avg > 0, t >= 2; CHECK 2023-24 > 0; EXAM 2025-26 > 0; > 0 at 1.5 x spread in all three; beats
random entries >= 90%; a crypto pass must also add money on top of the Keltner bots. Also reported: by EMA length, by
exit (does trailing help?), by confluence, by bar size.
Tool: `tools/round104.py` -> `results/round104/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-10, `results/round104/results.txt`, `extra.txt`): FAILED - 0 of 2,700 pass
- Coding check: recent GOLD 15m EMA 9 signals and their 5 exits checked (`results/round104/examples.txt`). Example:
  the 24 Nov 2026 23:45 sell made +4.2R with her swing trail vs +2R fixed.
- 1.4 million signals. **Gate passes 0.** Positive in all three periods: FX 0 of 900, gold 15, crypto 2.
- **Trailing stops do not rescue it.** $ a trade, B / C / E:
  - FX: her swing trail -$8.15 / -$8.08 / -$9.23 vs fixed 2R -$8.48 / -$7.77 / -$9.24.
  - Gold: swing trail -$6.15 / -$5.59 / -$2.31; break-even + trail -$6.05 / -$5.31 / -$2.23 (best).
  - Crypto: swing trail -$5.26 / -$6.75 / -$8.40.
  - Trailing raises the big winners (+4R) but wins only 15-21% of trades.
- **Every EMA length loses** (5 to 200). FX -$7.5 to -$9.8 a trade, gold -$2.7 to -$7.6, crypto -$4.0 to -$9.7. The
  mid lengths (34-100) lose a bit less; the 9 EMA is no better than the others.
- **Confluences:** London+NY and EMA200 side cut losses by $1-2 a trade, never to a profit. The psychological level
  helps nothing.
- **Why:** the stop (just past the rejection candle) is only ~0.8-1.0 ATR, so the spread is a big part of every
  trade. Even with NO spread it is about break-even or negative: FX -$1 to -$4.4 a trade; gold -$4.27 to +$2.56;
  crypto 1h +$0.53 to +$7.10 but the other bar sizes are negative. So it is a coin flip plus costs.
- Best spot: gold 1h, -$0.66 / -$5.38 / +$0.06 a trade with her trail.
Status: FAILED (backtest). Her trade in the video was a real winner, but the rule loses over 10 years. Live bots
untouched. `results/round104/trades.pkl` not for git.
