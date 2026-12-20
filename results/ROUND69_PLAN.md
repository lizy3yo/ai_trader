# Round 69 plan (written 2026-12-03, before any result): the gold "EMA fan" staircase run (user's chart)

The user showed two GOLD M1 charts with three moving averages (yellow fast, green middle, dark red slow, plus a long
black average) and said: "i much prefer if we can get this type of moves". The pattern: a flat, tangled patch, then the
three averages fan out in order (fast above middle above slow), and price climbs in a staircase above the fast line for
dozens of candles. Question: entering when the fan opens and riding it until it breaks - does that make money on XM
after costs, and on which bar size? The exact periods on the user's chart are not known, so a common ribbon is used:
EMA 8 / 13 / 21 plus EMA 200 as the black line. Own design, no questions.
EMA ribbons / stacks and 1-5 minute scalping failed before (failed families), but never this exact "fan opens after a
flat patch, ride until the slow line breaks" rule on gold's 1-minute chart.

## Rule (long; short = mirror)
- Fan opens at a bar close: close > EMA8 > EMA13 > EMA21, all three rising, close > EMA200, and the three were NOT in
  that order on any of the previous 10 bars (the flat patch).
- Hours: signals 03:00-11:59 New York (London open to New York midday: gold's busiest, tightest-spread hours; rounds
  63 / 68 showed thin hours are costly).
- Entry at the next bar's open. Safety stop 2 x ATR14 (bar size) from entry. Exit at the next open after a close
  below EMA21 (the red line), or the stop, or after 240 bars at most. One position at a time.
- FAN-RUN variant: the same fan, but enter only once the fan has held on every bar and a close is >= 2 ATR above the
  fan-opening close (join the staircase once it is proven, like the crypto second leg); same exits.
1R = the 2-ATR stop; $ = R x $33.

## Candidates (4): FAN on 1-minute, 5-minute and 15-minute bars; FAN-RUN on 1-minute bars. Long and short pooled.
## Pass (each candidate) - as round 52 for a single market
1. BUILD 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, beats >= 95% of 200 random-timing
   draws (same side, same stop as a share of price, held as long, random day within +-60 days at the same clock time).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Also shown: the result with NO costs (is the pattern real before the spread?), long vs short, the typical size of the
run after entry in $ per 1 ounce vs the typical spread, and how long trades last.
Tool: `tools/round69.py` -> `results/round69/results.txt`.

## Result (2026-12-03, `results/round69/results.txt`): 0 of 4 pass - loses even with zero costs
| Candidate | 2017-22 | 2023-24 | 2025-26 | No costs (2017-22 / 23-24 / 25-26) | Hold |
|---|---|---|---|---|---|
| FAN 1-minute | 13,454 trades (9 a day), win 22%, -0.25R | -0.24R | -0.18R ($-1,117/mo at $33) | -0.04 / -0.05 / -0.05R | 7 min |
| FAN 5-minute | 2,700 (2 a day), win 26%, -0.10R | -0.07R | -0.08R ($-98/mo) | -0.01 / 0.00 / -0.02R | 35-40 min |
| FAN 15-minute | 960, win 29%, -0.03R | -0.15R | -0.11R ($-44/mo) | +0.02 / -0.11 / -0.08R | 90-120 min |
| FAN-RUN 1-minute (join at +2 ATR) | 4,125, win 23%, -0.28R | -0.24R | -0.23R | -0.08 / -0.07 / -0.10R | 8-10 min |
- The staircase in the user's pictures is real but rare: about 1 in 8-9 fan-openings becomes a big run (>= 5 ATR); those
  earn about +2.4R each, but the other 7-8 fizzle and lose about -0.5R each, so the total loses - even before the spread.
- On 1-minute bars the typical run after entry ($0.33 in 2017-22, $1.50 in 2025-26 per ounce = per 0.01 lot) is only
  about 2-3 spreads ($0.16 / $0.47), so XM's spread turns a small loss into a big one.
- Entering when the fan opens is WORSE than random entry on 1-minute bars (beat 0%): by the time the three lines line up,
  the short burst is usually over.
Status: FAILED (0 of 4). Live bots NOT changed.
