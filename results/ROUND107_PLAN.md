# Round 107 plan (written 2026-12-11, before any result of this round): call the news direction BEFORE the release

User: "do it before that upcoming news, so at least we have an edge to where that news will go".
Earlier news rounds traded after the release (spike, 15-minute move, next days), the straddle, Fed wording and
round 106's weekly surprise momentum - none predicted the surprise itself in advance. This round asks: using only
what is known the evening before, can we guess whether the number will beat or miss the forecast, and does the
price follow?

## Predictors (known by 17:00 New York the day before the release)
- P1 persistence: the sign of the same event's previous surprise (forecasters adjust slowly).
- P2 data flow: sum of the same currency's surprises over the 7 days before (leading data: ADP / claims before NFP,
  PPI before CPI, flash PMIs ...).
- P3 forecast vs previous: sign of (previous - forecast); the actual often lands nearer the previous than forecasters
  expect.
- P4 price lean, follow: the pair's 5-day move into the release (the market already "knows").
- P5 price lean, fade: the opposite of P4 ("buy the rumour, sell the fact").
- P6 vote: P1 + P2 + P3 together (trade the sign of the sum).

## Trade
ForexFactory High-impact events with actual + forecast + previous, USD EUR GBP JPY CHF CAD AUD NZD, 2016 ->
2025-04-07, plus USD NFP / CPI / core CPI / Fed rate 2025-26 from `data/forecasts/usd_surprises.csv`. (FF times are
unreliable, release DATES are right.) Per release day, currency score = sum of its events' predictions; pair score =
base - quote (gold = - USD). Enter at the open of the release day's daily bar (17:00 New York the evening before),
exit at its close (17:00 New York on the release day); 3 x daily ATR(14) stop on the minute path.
Markets: the 7 FX majors (all USD events hit all 7) and gold. Groups FX / GOLD.
First, a predictability check: how often each of P1-P3 gets the surprise sign right (50% = coin).

## Gate
Today's XM spread + 1.5 x check; swaps. $ = R x $33 a trade (x 0.30 for the $500 x 2% account).
BUILD 2017-22: n >= 100, avg > 0, t >= 2; CHECK 2023-24 > 0; > 0 at 1.5 x spread; beats random entries (same side,
1-day hold, +-60 days) >= 90%. EXAM 2025-26: only US NFP / CPI / Fed data exist for 2025-26 (P1 / P3 / P4 / P5 / P6
partly); reported for what is there. 12 tries (6 predictors x FX / GOLD).
Tool: `tools/round107.py` -> `results/round107/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-11, `results/round107/results.txt`): FAILED - 0 of 12 pass
- 9,759 high-impact releases (2007 -> 2026-11; 2025-26 = US NFP / CPI / Fed only).
- **Nobody can guess the surprise beforehand:** hit rate on the beat / miss sign: last surprise repeats 48-51%,
  7-day data flow 52-53% in 2017-24 (t 1.6-1.7) but 48% in 2025-26, forecast vs previous 49-50% (41% in 2025-26).
  A coin is 50%.
- **The price does not follow the guess either:** FX loses $1.1-3.1 a trade in every period for every predictor
  (t -4 to -12; the spread of a 1-day hold); before costs the move in the guessed direction is ~0 (-0.13 to +0.03
  daily ATR). Gold: -$1.16 to +$0.64 a trade, nothing near the gate. Following or fading the price lean into the
  release: both ~0 before costs.
Status: FAILED. The consensus forecast already uses everything public, so the surprise is a coin flip, and the
evening-before price has no lean. Live bots untouched. `results/round107/trades.pkl` not for git.
