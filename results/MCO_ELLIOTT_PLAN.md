# More Crypto Online's Elliott "one-two setup" (written 2026-11-28, before any result)

User: "look at the Elliott Wave analysis of More Crypto Online (youtube.com/@morecryptoonline) and check if we can take
over his strategy." 14 of his videos were transcribed (tutorial, trading rules, grid-bot method, analyses: ids in
`results/yt_hunt/pool_mco_ids.txt`) and read by a helper. He publishes no track record. The textbook Elliott test of
2026-11-08 (`results/ew_rules.md`, 456 configs) found nothing; his method differs in two codeable ways:
(1) wave 1 must itself be a 5-wave impulse on a lower degree ("when we have these five waves, I will add support for
wave two"); (2) wave 2 must be a 3-wave correction into a 50-78.6% box, and he buys inside it on a break of the B-high
(our old test bought late, at a break of the wave-1 high, and accepted any swing as wave 1).

## Rule (long; short = mirror)
Bars: 1-hour (main) and 4-hour, XM 1-minute data turned into bars on New York time. Two causal ATR(14) ZigZags:
major k = 3, minor k = 1 (a pivot exists only from the bar that confirms it; it never moves).
1. Wave 1: a confirmed major low L0 and major high H; between them the minor pivots are exactly high p1, low p2, high p3,
   low p4 with p2 > L0, p3 > p1, p4 > p1 (no overlap), H >= p3, and minor wave 3 (p3 - p2) not the shortest of
   (p1 - L0, p3 - p2, H - p4). W1 = H - L0.
2. Wave 2: after H the next minor pivots are low A, high B (< H), low C; retracement (H - C) / W1 between 0.50 and 0.786.
3. Trigger: after C is confirmed, the first close above B -> buy at the next bar's open. The setup is dropped if any close
   falls below the 78.6% level first, if price makes a new high above H first, or after 100 bars.
4. Stop: the 78.6% level - 0.1 ATR. Targets: half at C + 1.0 x W1, half at C + 1.618 x W1. Skip the trade if the
   1.618 target is less than 2 x the stop distance away (his "reward:risk at least 2:1"). Out after 30 days at most.
5. Trend filter (his "trade with the trend", made mechanical): longs only when the last daily close > 200-day SMA,
   shorts only when below.
Choices not stated by him: the k values, the exact-5-leg count, the close-based trigger, the stop offset, the 50/50
split, the 30-day cap, the 200-day filter.

## Markets and costs
BTCUSD, ETHUSD (his markets), GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, US500Cash, US100Cash.
Recorded spread at entry (buy at ask, short exits pay the spread); XM's current swap for each 17:00 NY rollover held
(FX in points; gold, crypto and indices scaled to the price at the time, as the bot does for gold). R = profit / stop.

## Pass
Default (1-hour, k 3 / 1, long + short), pooled over the 12 markets: per-day t >= 3 over 2017-26; positive in BUILD
2017-22, CHECK 2023-24 and EXAM 2025-26; positive with double spread; and better than RANDOM entries that use each
trade's own stop / target geometry at random times in the same market, period and direction (20 seeds).
Also reported: each market, the 4-hour version, k 4 / 1.5, long only, and the result with zero costs.
A single market that is positive in all three periods with t >= 2.5 is only a watch item (12 markets x 8 variants).

Coding note (added before the results were read): a trade is also skipped when the first target (C + 1.0 x W1) is
already at or below the entry price (no first half to take). Half 1 closes at T1, half 2 at T2; a stop before T1 closes
both halves; after T1 the stop stays where it was (he does not say to move it).

## First result (2026-11-28, `results/mco_elliott.txt`): too few trades to judge
Default: only 33 trades in 2017-26 over 12 markets (the exact-5-leg wave-1 test is rare), +0.457R a trade, t 1.8;
build +0.416 / check +0.375 / exam +0.584; double spread +0.457; zero costs +0.558; random entries with the same
geometry -0.121R (beats random in every period). FAIL on t (< 3) only. 4-hour: 14 trades; k 4/1.5: 27 trades, +0.311R,
check -0.260; long only: 19 trades.

## Amendment 1 (written before running it): same logic, bigger sample
Goal: enough trades to judge the default rule, without changing its logic. Variants fixed now:
minor k 0.5 / 0.75 / 1.0 x major k 2.5 / 3.0 x bars 15-min / 1-hour = 12 variants, long + short.
Markets: the 12 above + the 10 other XM indices with 1-minute data (US30, US2000, GER40, UK100, FRA40, EU50, JP225,
HK50, AUS200, CA60) = 22. A variant passes if pooled over the 22 markets: >= 150 trades, per-day t >= 3, positive in
BUILD, CHECK and EXAM, positive with double spread, and better than random same-geometry entries in every period.
12 variants: about 0.02 would pass all of this by chance.

## Amendment 1 result (`results/mco_elliott_wide.txt`): FAILED, 0 of 12 variants pass
22 markets. 15-minute versions get 222-320 trades but all lose after costs (-0.04R to -0.21R; zero-cost -0.06 to +0.09R,
i.e. no edge even before costs). 1-hour versions stay rare (52-70 trades in 10 years) and are positive on average
(+0.11R to +0.32R) but NEGATIVE in CHECK 2023-24 in all six (-0.09R to -0.91R), and none reaches t 2 (best k 3/0.75:
+0.316R, t 1.7). The default rule on the bigger universe (1h k 3/1): 56 trades, +0.148R, t 0.8 (the first run's +0.457R
on 33 trades did not hold up). Verdict: his one-two setup, coded as he teaches it, has no reliable edge; on the 1-hour
chart it is too rare and inconsistent to trade.
