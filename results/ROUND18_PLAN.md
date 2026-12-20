# Round 18 plan (written 2026-11-30, before any result)

Non-stop search, no questions (user). Improve the two in-scope edges that already pass (gold trend, crypto Keltner)
with exits nobody has tried on them yet. $ = R x $33; XM spread floor and swaps.

## A. New-data exits on the crypto Keltner bots (BTC + ETH, Binance funding / Deribit DVOL from round 12)
Each bot backtest trade (`data/backtests/config_btc_keltner.csv`, `config_eth_keltner.csv`) is replayed on XM 4-hour bars
from its entry; at every 4-hour close before the bot's own exit, if the condition holds the trade is closed at the next
bar's open (bid) instead:
- A1 funding rank (90 days, round 12 definition) >= 0.95 (longs crowded: take the money);
- A2 funding rank >= 0.90;
- A3 DVOL z (60 days, round 12) >= 2.0 (fear spike: get out).
Both versions are recomputed the same way: R = (exit - entry + swaps) / (entry - stop) from the trade's own prices.
Pass (portfolio of both bots): higher average R per trade AND more dollars a month at equal worst drawdown than the
unchanged bots in BUILD (2020-22 for A1 / A2, 2021-06 to 2022 for A3) AND CHECK 2023-24; EXAM 2025-26 must agree on
dollars a month.

## B. Trade management on the gold trend bot (H1: close above the prior 360-bar high and above EMA 400, long only)
Re-simulated on XM GOLD 1-hour bars (entry at the next bar's open + spread, stop 3 x ATR(14), stop first on ties,
cooldown 3 bars, one trade at a time). B0 = the bot's rule (take-profit 5 x ATR). Variants:
- B1 no take-profit, 3 x ATR chandelier trailing stop from the highest high;
- B2 take-profit 8 x ATR;
- B3 take-profit 5 x ATR and the stop moves to break-even after +2 x ATR;
- B4 B0 plus a time exit after 120 bars;
- B5 B0 plus an exit at the next open after a close below EMA 100.
Pass: more dollars a month at equal worst drawdown AND a higher monthly Sharpe than B0 in BUILD 2017-22 AND CHECK 2023-24;
EXAM 2025-26 must agree on dollars a month. (B0 is also checked against the bot's own backtest as a sanity test.)

Any pass gets the lot-size check at $1,650. Tool: `tools/round18.py` -> `results/round18/results.txt`.

## Result (2026-11-30, `results/round18/results.txt`): FAILED, 0 pass
- A new-data exits on the crypto bots: 0 of 3. Exiting when funding is crowded cuts the winners: BUILD $64.9 -> $26-30
  a month, CHECK $78.9 -> $46-59. The DVOL fear-spike exit is neutral in BUILD ($10.1 -> $11.9) and worse in CHECK
  ($78.9 -> $67.3). Funding helps as an ENTRY filter (round 12) but not as an exit.
- B gold bot trade management: 0 of 5. Chandelier / no target, 8-ATR target, break-even and EMA100 exits all earn less;
  the 120-bar time exit helped in BUILD ($5.1 -> $5.9) but changed nothing in CHECK. The bot's 5-ATR target stays.
  Sanity: my re-simulation matches the bot's backtest in CHECK ($23.6 vs $23.3 a month) but is lower in BUILD ($5.1 vs
  $12.2; the bot's spread cap and data handling differ); variants are compared with the re-simulated B0.
