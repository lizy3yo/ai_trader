# Round 74 plan (written 2026-12-03, before any result): catch the NEXT wave after a pullback (user's request)

User: "properly implement it tho / what i meant is get those catch properly / when the price fallback / and then we
should tailor something that can get the next wave of that fallback". So: a wave (impulse) runs, price falls back
(pullback), and the strategy enters when the pullback ends to catch the next wave. Rounds 58 / 70 used loose
moving-average touches; this round builds it from the price swings themselves, the way a trader marks them on the chart.
Own design, no questions. XM minute data, New-York clock, today's XM costs and swaps.

## The wave rules (long; short = mirror), checked at each bar close using only past bars
1. Wave 1: from the lowest low since the last reset (L0) price rises to a high H1 with H1 - L0 >= IMP x ATR14.
2. Pullback: after H1 price falls back at least RMIN x (H1 - L0); the pullback low PL is tracked. If the pullback goes
   deeper than RMAX x (H1 - L0) the wave is void (start again from PL). If price makes a new high above H1 first, wave 1
   simply extends.
3. Pullback over: a bar CLOSES above the highest high of the 3 bars before it (price turns back up), while the pullback
   depth is between RMIN and RMAX and the close is still below H1 -> buy at the next bar's open.
4. Stop: 0.25 ATR below PL (at least 0.5 ATR from entry). After a trade, the next wave is measured from PL, so a
   staircase can be traded wave after wave. One position at a time.
5. Exits (variants): MM - target PL + (H1 - L0) (the next wave as big as the first); R2 - target 2 x the risk;
   T21 - ride until a close below EMA21. All with the stop and at most 240 bars.
1R = entry - stop; $ = R x $33.

## Versions (96 per market group): bar size 15 / 30 / 60 / 120 minutes x wave size IMP 3 / 5 ATR x pullback depth
SHALLOW (RMIN 0.236, RMAX 0.5) / DEEP (RMIN 0.382, RMAX 0.786) x exits MM / R2 / T21 x sides BOTH / LONG.
Groups: GOLD (the user's market; signals at any hour except bars closing 16:00-18:59 New York) and CRYPTO (BTC + ETH
pooled, all hours).

## Selection - on 2017-22 ONLY, per group
Qualifies if in 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 3.0 (192 versions tried), >= 4 of 6 years up
(crypto: both coins positive). Top 3 per group by t are the finalists. Shown: how many versions are positive.
## Finalists' one try (cannot be redone)
Beats >= 95% of 200 random-timing draws in 2017-22 (same side, stop and target as shares of price, same hold time,
random day +-60 days, same clock); 2023-24 average > 0 and t >= 1.0; 1.5 x spread 2017-22 and 2023-24 > 0; 2025-26
average > 0 and $/month > 0. Passing finalists get a lot check and a correlation check with the crypto second leg.
Tool: `tools/round74.py` -> `results/round74/results.txt`.

## Result (2026-12-03, `results/round74/results.txt`): 0 pass - gold no; crypto a weak near miss
| Group | 2017-22 versions positive | qualified | finalists' one try |
|---|---|---|---|
| GOLD | 23 of 96 | 0 (best t 1.28: 2-hour, 3-ATR wave, shallow pullback, 2R target, long, $11 a month) | - |
| CRYPTO | 38 of 96 | 2 | both still positive in 2023-26 but too weak |

| Crypto finalist (chosen on 2017-22) | 2017-22 | 2023-24 | 2025-26 |
|---|---|---|---|
| 2-hour, 3-ATR wave, shallow pullback, ride EMA21, long | 353 trades, +0.62R, $99/mo, t 3.28, beats random 100% | +0.05R, $10/mo, t 0.30 | +0.15R, $25/mo, t 0.53 |
| 2-hour, 5-ATR wave, shallow pullback, ride EMA21, long | 338, +0.60R, $93/mo, t 3.12, 6 of 6 years up | 0.00R, $0/mo | +0.08R, $14/mo |
- In plain words: on gold, buying the next wave after a pullback is no better than chance (fewer versions positive than
  luck would give). On crypto it keeps making a little money after 2022 ($0-25 a month at $33 a trade), but far less
  than in 2017-22 and not enough to prove it (needs t 1.0 in 2023-24; at 1.5 x spread 2023-24 is ~0).
- Across all 96 crypto versions: 9 positive in 2023-24, 23 in 2025-26 - most early-entry crypto rules faded after 2022.
Status: FAILED (0 pass). Crypto 2-hour shallow-pullback EMA21-ride long = watch. Live bots NOT changed.
