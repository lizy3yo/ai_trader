# Round 66 plan (written 2026-12-01, before any result): small stop, big target - but only once the move is under way

The user's idea from the start: a small stop and a huge target. Rounds 28-31 showed it fails when the direction is a
guess (tiny stops lose to noise and spread). The second leg is the one place where the direction is already "known"
(the crypto move is 2 ATR under way). Does a TIGHT stop work there? Round 54 / 55 showed a 2-ATR stop is fine; this goes
much tighter and adds big fixed targets. Own design, no questions. BTCUSD + ETHUSD, long only, New-York-clock bars,
today's XM costs and swaps.

## Candidates (4): the round 53 / 51 second-leg entries (Keltner EMA24 + 2 ATR base, join at +2 ATR) with
- TIGHT-30M-5R: 30-minute bars, stop 0.75 x ATR(30-minute) below entry, target 5R (= 3.75 ATR), else exit with the base.
- TIGHT-30M-RUN: 30-minute bars, stop 0.75 ATR, no target, exit with the base.
- TIGHT-2H-5R: 2-hour bars, stop 0.75 ATR(2-hour), target 5R, else exit with the base.
- TIGHT-2H-RUN: 2-hour bars, stop 0.75 ATR, exit with the base.
1R = the tight stop; $ = R x $33 (so each trade risks the same $33 but buys ~4 x more size than the 3-ATR version).

## Pass (each candidate) - as round 53
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both coins positive, beats >= 95%
   of 200 random-timing draws (same tight stop as a share of price, held as long).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Also shown: lot check (risk of a 0.01 lot at the tight stop must allow $33 a trade on BTC).
Tool: `tools/round66.py` -> `results/round66/results.txt`.

## Result (2026-12-01, `results/round66/results.txt`): 0 of 4 pass - a tight stop fails even when the move is under way
| Candidate | 2017-22 | 2023-24 | 2025-26 | worst drop 2025-26 |
|---|---|---|---|---|
| 30-minute, 0.75-ATR stop, 5R target | -0.02R, $-5/mo (win 18%) | -0.14R, $-54/mo | -0.21R, $-74/mo | -$2,821 |
| 30-minute, 0.75-ATR stop, run | +0.36R, $108/mo, t 1.56 (win 16%) | +0.19R, $73/mo | +0.27R, $93/mo | -$2,370 |
| 2-hour, 0.75-ATR stop, 5R target | +0.26R, $24/mo, t 1.22 | +0.07R | -0.15R | -$793 |
| 2-hour, 0.75-ATR stop, run | +1.37R, $129/mo, t 2.54 | +0.59R, $67/mo, t 0.95 | +0.31R, $28/mo | -$1,087 |
- In plain words: with a small stop, 4 out of 5 trades get knocked out by normal wiggles (win rate 13-22%), so the
  dollar swings become huge (losing streaks wipe out more than the whole $1,650 account at $33 a trade). The money per
  month is about the same as with the normal 3-ATR stop, but far bumpier and not provable. The user's "small stop, big
  target" idea does not work even in the one place where the direction is known; the wide stop is what makes the
  second leg tradeable.
- Lot sizes would be fine (BTC 0.01 lot at the tight stop risks ~$3-5), the problem is the swings, not the size.
Status: FAILED (0 of 4; 2-hour RUN passes step 1 only). Live bots NOT changed.
