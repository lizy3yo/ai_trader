# Round 157: my own day trading strategy (2026-12-26, written before any result)

User: "can you develop yourself a strategy how you will trade, much prefer if it's a scalping method or day trading".

## Why this design
What 156 rounds say about trades that open and close the same day:
- 1- and 5-minute scalps lose to the spread on every market. The US indices and gold are the only cheap ones.
- The only day trade that held up is the US index breakout from the New York open (bots US100 / US500). Its money comes from a few trend days, targets and trailing stops only cut it, and other sessions and markets fail.
- The user's entry (pullback candle, then a close past its wick) is the best entry found by hand.
So: only trade days that already show a direction, join them the user's way, hold until the close.

## A. "Trend day pullback" (buy; sells are the mirror)
1. Day open = price at the session start (9:30 New York for indices; 3:00, 8:00 or 9:30 for gold, FX, Bitcoin). ADR = average range of the last 14 sessions.
2. Push: the first candle that closes p x ADR above the day open (p .25 / .35 / .5) sets the side for the day.
3. Pullback: a red candle that closes at or below the 20 EMA. A close below the day open ends the day.
4. Entry: E1 = first candle that closes above the wick of the latest pullback candle. E2 = first candle after a pullback that closes above the day's high so far. E0 (control) = straight at the push candle's close, no pullback.
5. Stop: S1 = .5 ATR under the lowest low since the pullback began (E0: under the push candle), S2 = 2 ATR, S3 = the day open. Never closer than .5 ATR.
6. Target 1 / 2 / 3 / 5 R or none; everything closed at 3:55 PM New York. Last entry 2:30 PM. One trade a day.
Candles 2m (scalp), 5m, 15m. Trend filter: none, or only with the 4h trend (200 EMA + 20/50).

## B. "Late push" (control family, known from the literature)
At 1:30 / 2:00 / 2:30 / 3:00 PM, when price is q x ADR (.25 / .5 / .75) from the day open, join it; stop .25 / .5 ADR; out 3:55 PM. Same trend filter.

## Judging
US100, US500, US30, gold, Bitcoin, EURUSD, GBPUSD, 1-minute XM prices 2016/17 to Nov 2026, XM spreads scaled to today's level, gold extra $0.07.
- Pick on 2017-22 only: best luck score (t) with 100+ trades. 2023-24 and 2025-26 are then read once for the pick.
- Pass: money made in all 3 periods, t >= 3 overall, luck (sign-flipped days over the whole grid) under 5%, 2x spread still up, neighbours up, shifted candles up, better than E0 / random entries in the same days, second calculation in separate code agrees.
- Warning written in advance: the US100 / US500 breakout is already known to have worked in all these years and E0 is its cousin, so the later years are not truly unseen. The new part to prove is the pullback, and whether it adds anything next to the breakout bots.

## Result (2026-12-26)
**PASS on US100 only, and not with my pullback idea: the control E0 won.** "First push": from 9:35 to 2:30 PM New York the first 5-minute candle that closes .35 x ADR (14 sessions) away from the 9:30 open gives the side; enter at once, stop 2 ATR(14) of the 5m chart, target 5R, out 3:55 PM, one trade a day.
- Picked on 2017-22 as planned: 2,084 trades, 35% wins, $327,409 at $750, worst drop $20,157, 11 of 11 years up (2016 is 2 months), t 5.1. 2017-22 $255,196 / 2023-24 $46,768 / 2025-26 $25,445. A month: $1,536 from 2023, $1,106 from 2025. Longest losing run 16. Worst drop is recent: 2026-03-26 to 2026-09-18.
- Pullback entries: E1 median $14,616, t 2.4 at best; E2 t 2.4. They add nothing over the push.
- Luck over the 960 US100 versions 0.0% (95% mark t 3.6; all 7 markets 99.9% mark 5.1). Neighbours: 113 of 135 up in all periods. Shifted candles +1 to +4 min: $299,319 to $348,937, up in all periods. 2x spread $281,231. Stop filled 4 points worse $166,857, still up in all periods.
- Second calculation in own code from the raw CSV: 2,084 of 2,084 trades the same, $326,659.
- Simulator check on 8 coin-flip markets (each minute mirrored at random): average about -$64,000, cost only is about -$46,000 -> not biased upward.
- Random entries: random side at the same minute averages $100,447, random minute with the side of the move $245,696; the real one beats 100% / 98%. So most of the edge is "Nasdaq trends within the day + small stop + hold", not the exact push.
Against it: earns less each period; entered 5 minutes late 2025-26 is -$2,057; US500 weaker (t 3.0, luck 26%), US30, gold, Bitcoin, EURUSD, GBPUSD do not pass; correlation .55 with the running US100 breakout bot, and from 2023 that bot made $62,440 with a smaller drop ($11,613), half / half $67,327 with $14,083.
Verdict: real, same family as the US100 breakout. CANDIDATE for demo, next to or instead of that bot. Bot and by-hand tab built the same day, see below.

## Bot and Trade by hand tab (2026-12-26, asked by the user)
- `bot/strategies/first_push.py`, `config_push_us100.yaml` (US100Cash M5, magic 620170, 2%, demo only), dashboard set "First Push Nasdaq" (beside the others, needs $290). Not started; the user starts it.
- `tools/push_check.py`: 2,080 of 2,084 research trades with the same side and stop, live-size history gives the same answers, bot backtest 2,076 trades, 34%, $303,312 at $750, drop $20,251, nothing held overnight. No trades on US holidays, half days and December 31 (XM closes early, two test trades had been stuck over New Year).
- By hand (`results/round157/hand.py`, `page.py`): push = 30% of yesterday's D1 ATR(14), stop = 2 x MT5's 5m ATR(14): 2,014 trades, 37%, $286,455, drop $17,910, 11 of 11 years up, $1,379 a month since 2025. 25% gives $282,105, 35% $214,826. Tab "First push, Nasdaq 5m", hours box made ready for nights that run past midnight.
## On a GFT $100K account (2026-12-26, user: "can that strat be used in a prop firm or not?")
`results/round157/prop.py`, bot backtest, First push alone, flat every night, rules as read 2026-12-22 to 25 (not re-read), indices $0 commission. Starts every month, 24 months from buying, 2 Step fee $261.
| 2 Step, risk | Starts | Passed | Months to pass | Funded, a month to the user | Funded accounts lost | Kept |
|---|---|---|---|---|---|---|
| $375 | 2017-22 / 2023-24 | 100 / 100% | 8.1 / 16.5 | $1,129 / $530 | 0 / 0% | $16,478 / $3,707 |
| **$500** | 2017-22 / 2023-24 | 97 / 100% | 5.9 / 12.5 | $1,308 / $755 | 16 / 9% | $22,431 / $8,812 |
| $750 | 2017-22 / 2023-24 | 85 / 74% | 3.4 / 6.2 | $1,421 / $347 | 77 / 100% | $23,925 / $4,105 |
- $500 with losers 0.05R worse: 100 / 87% pass, $1,253 / $525; 0.15R worse: 78 / 0% pass. An account started in December 2025 fails at $375 and $500 (drop of 27R, March to September 2026).
- 1 Step (6% total loss) is worse: at $375 48% of the 2023-24 funded accounts are lost, at $500 100%.
- Fits the rules (one trade a day, no consistency rule on the 2 Step GOAT, no overnight), but weak alone. Next to the Breakout team not tested; both can hold US100 in opposite directions, which GFT bans as hedging.
