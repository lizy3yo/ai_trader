# Round 63 plan (written 2026-12-01, before any result): cost and liquidity filters for the 30-minute crypto second leg

The 30-minute second leg's average trade is small (+0.13 to +0.36R), so the spread paid at entry matters. Two filters
based on cost / liquidity, chosen for a reason given before looking at their results:
- LOW-SPREAD: skip an entry when XM's spread at the entry minute is above its typical level (the median spread of the
  previous 30 days, from daily medians known before the entry day). Reason: on a small-edge trade a wide spread is a
  direct loss, and wide spreads mark thin markets.
- US-HOURS: keep only entries from Monday to Friday, 08:00-16:59 New York time (deepest crypto liquidity, the US session).
  Caveat stated before testing: round 62 already showed weekend entries were weak in 2023-26, so this filter is
  partly "seen"; it is judged on the same gates but flagged.
Own design, no questions. Trades: round 53 30-minute second leg (BTC + ETH, today's XM costs; 1.5 x spread run).

## Pass - as round 32, in BOTH 2023-24 and 2025-26
1. Kept trades average more R than removed trades.
2. Kept average beats >= 95% of 1,000 random filters keeping the same number of trades.
3. $/month at equal worst drop >= all trades' $/month.
4. Step 1 also holds at 1.5 x today's spread.
And in 2017-22 the kept trades must not average less than the removed ones.
Tool: `tools/round63.py` -> `results/round63/results.txt`.

## Result (2026-12-01, `results/round63/results.txt`): 0 of 2 pass - both near misses in 2023-26 (watch)
| Filter | 2017-22 kept vs removed | 2023-24 kept vs removed (beat) | 2025-26 kept vs removed (beat) | worst drop 2023-24 / 2025-26 |
|---|---|---|---|---|
| LOW-SPREAD (spread <= its 30-day typical) | +0.35R vs +0.37R | +0.30R vs -0.07R (98%) | +0.34R vs +0.03R (82%) | -$533 -> -$486 / -$871 -> -$511 |
| US-HOURS (Mon-Fri 08-17 NY) | +0.39R vs +0.33R | +0.34R vs -0.03R (97%) | +0.40R vs +0.03R (86%) | -$533 -> -$270 / -$871 -> -$518 |
- In plain words: since 2023, the second-leg trades taken when the market is thin (wide spread, nights, weekends) earn
  about nothing, while the rest earn +0.3 to +0.4R - keeping only the good-liquidity trades kept the money roughly the
  same with about half the worst drop. But 2025-26 alone is too short to prove it (82-86%, needs 95%), the spread filter
  did nothing in 2017-22, and US-HOURS was partly seen in round 62.
Status: FAILED (0 of 2), both = watch (consistent with the storm-score near miss of round 60). Live bots NOT changed.
