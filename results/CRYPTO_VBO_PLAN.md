# Crypto volatility breakout, 24-hour day (written 2026-11-28, before any result)

Why: the volatility breakout is the only day trade that held up on XM (US100 +0.12 x risk, t 4.4; US500 t 3.2). It is
also a well-known Bitcoin day trade (the "Korean" k = 0.5 breakout). Crypto trades every day, has big daily ranges
compared with XM's spread, and XM lists ~60 crypto CFDs, so it could give many trades a month. It has never been tested
here on crypto (hunt batch 10 tested it on the Nasdaq only). US single-stock CFDs were checked first and dropped without
a test: XM's recorded spread is 0.6-0.8% of the price in regular hours (2025), about a third of a normal day's move.

## Rule (same as the US100 bot, only the day changes)
Day = XM server day, traded 00:15-23:45 server time (skips the rollover spread spike, flat before rollover: no swap).
Levels = the 00:15 open +/- k x yesterday's 00:15-23:45 range. First touch -> trade (one a day; touching both in the same
minute = skip). Stop at the open (never wider than 2 x unit, unit = 0.5 x the 14-day average range). No target.
Flat 23:45. XM 1-minute bars with the recorded spread on every fill. R = the real stop distance.

## Cost note (added before any result, after looking only at the spread column)
XM's recorded crypto spread was 5-20x wider in 2017-21 than now (BTC median $66-131 = 1-1.6% of the price in 2018-21,
$50-60 = ~0.06% in 2025-26; ETH ~1-1.4% then, ~0.16-0.23% now). Scoring 2017-22 with spreads nobody pays today would
judge the rule on a cost that no longer exists. So BUILD (the choice and gate 1) uses, every minute, the 2025-26 median
spread as a % of the price; the BUILD result with the recorded old spread is reported too, for information.
CHECK, EXAM, the altcoins and gate 3 use the recorded spread minute by minute, as everywhere else.

## Choice (BUILD 2017-22, BTCUSD + ETHUSD only)
Grid: k 0.3 / 0.5 / 0.7, sides both / long only (6 settings). Pick the one with the highest per-day luck score on BTC and
ETH pooled over BUILD. Nothing is changed after that.

## Gates
1. BUILD pooled: per-day t >= 3, >= 4 of 6 years positive.
2. CHECK 2023-24 and EXAM 2025-26 (BTC + ETH, unchanged): both positive, EXAM t >= 1.5.
3. Next-minute fill and double spread: both still positive over 2017-26.
4. Altcoins (fresh markets, never used for the choice): the chosen setting on every other XM crypto CFD whose median
   spread is under 10% of its median daily range, 2023-26 only, pooled per day: positive with t >= 2 to add the altcoins.
5. Information only: correlation of daily results with the ETH / BTC Keltner bots.
Passes 1-3 -> BTC/ETH bot on demo. Passes 4 as well -> altcoin basket bot.

## Result (2026-11-28, `tools/crypto_vbo.py` -> `results/daytrade/crypto_vbo.txt`): FAILED
BTC 2025-26 spread 0.061% of price vs a 2.9% day; ETH 0.176% vs 4.5%.
BUILD (today's spread): k 0.5-0.7 all t 3.4-3.9; chosen k 0.7 long only: +0.247 x risk, t 3.9, 5/6 years up -> gate 1 pass.
With the spread XM really charged in 2017-22 every setting loses heavily (t -7 to -15).
CHECK 2023-24 +0.028 (t 0.4), EXAM 2025-26 +0.013 (t 0.2; ETH -0.036) -> gate 2 FAIL: the edge is gone after 2022.
Next-minute fill 2023-26 +0.004, double spread 2023-26 -0.074 -> gate 3 FAIL.
Altcoins not tested (only run if BTC/ETH pass gates 1-3). Verdict: the crypto day breakout is a 2017-22 effect, not tradable now.
