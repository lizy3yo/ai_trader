# Round 82 plan (written 2026-12-03, before any result): more day-trading streams for the $30-a-day goal

The user: "find strategy build your own / i am fine in 10% risk in a 1000 dollar account as long as it is good and
lose small / tailor it / use your full capabilities". Round 81: everything that passed makes $13-14 a trading day at
$33 a trade; the goal needs more unrelated streams. Round 83 will build the $1,000 / 10% risk engine on top of every
stream that passes. This round builds new streams from the ideas that worked (joining a move under way; a model that
picks pullbacks), on markets / speeds / sides not yet tried. Own design, no questions. Standard universe (gold, BTC,
ETH), XM minute data, New-York-clock bars, today's XM costs and swaps. 1R = the trade's own stop; $ = R x $33.

## Candidates (5)
1. CRYPTO-SECOND-15M: round 53's second leg on 15-minute bars (base: close crosses above EMA24 + 2 ATR24; add once a
   close is >= base entry + 2 ATR; own 3-ATR stop; exit with the base trade when a close falls below EMA24). BTC + ETH.
2. CRYPTO-SECOND-30M-SHORT: the exact mirror for selling on 30-minute bars (cross below EMA24 - 2 ATR, add at -2 ATR,
   3-ATR stop above, exit on a close above EMA24). BTC + ETH.
3. CRYPTO-SECOND-1H-SHORT: the same mirror on 1-hour bars.
4. GOLD-SECOND-30M: the second leg (both directions) on gold 30-minute bars (round 52 only tried 2- / 4-hour).
5. CRYPTO-PULLBACK-MODEL-30M: round 80's gold model recipe on BTC + ETH 30-minute bars (wave 3 ATR, pullback
   23.6-50%, 2-bar turn, both sides, any hour, staircase stop; 12 entry-time measures; trees trained on 2017-22 only,
   label +3R before the stop; trade the top 20% of 2017-22 scores; one position at a time per coin and side).

## Pass - candidates 1-4 (as round 53)
1. 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both markets (gold: both sides)
   positive, beats >= 95% of 200 random-timing draws.
2. 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the 2017-22 and 2023-24 averages stay > 0.
3. 2025-26: average > 0 and $ a month > 0.
## Pass - candidate 5 (its 2017-22 numbers are fitted, so the test is 2023-26, never seen for crypto)
2023-24 average > 0 with monthly t >= 1.0; 2025-26 average > 0 and $ a month > 0; its 2023-26 trades beat >= 90% of
200 random-timing draws; 1.5 x spread 2023-24 and 2025-26 > 0.
Tool: `tools/round82.py` -> `results/round82/results.txt`. Live bots NOT touched.

## Result (2026-12-03, `results/round82/results.txt`): 0 of 5 pass
Engine check: the 30-minute BTC second leg matched round 53 exactly (620 trades).
| Candidate | 2017-22 $/mo | 2023-24 $/mo | 2025-26 $/mo | Why it failed |
|---|---|---|---|---|
| Crypto second leg 15-min | +$70 (t 2.07) | +$21 | **-$64** | 3 of 6 years up; ETH weak; loses since 2025 |
| Crypto second leg 30-min SHORT | +$16 | -$50 | -$1 | ETH negative, t 0.79 |
| Crypto second leg 1-hour SHORT | +$10 | +$24 | +$10 | t 0.69, beats random only 84% |
| Gold second leg 30-min (both ways) | +$8 | -$2 | +$68 | only the 2025-26 rally; sells lose |
| Crypto pullback model 30-min | +$460 (fitted: 53% wins = memorised) | +$7 (t 0.10) | +$87 | 2023-24 t far below 1.0; 1.5x spread negative |
- Joining a crypto move works on 30-minute bars and slower, not at 15 minutes (costs and noise); the mirror for selling
  does not work; the model recipe that helped gold overfits crypto badly.
Status: FAILED (0 of 5). Live bots NOT changed.
