# Round 90 plan (written 2026-12-04, before any result of this round): "my gold playbook" - rules I would trade, as a bot

The user (after rounds 84-89): "for gold ... trade gold yourself to get at least 30-100 dollar a day", then "tailor
something for me then / set rules like how you trade and create a bot". I cannot place trades myself, so this round
writes down the rules I would trade gold by, tests them, and builds them into a bot the user can start on the demo.
Own design, no questions. GOLD only, XM data, New York clock, today's XM costs. $ = R x $33 unless said otherwise.

## Why these rules (what 10 years of gold tests taught)
- Gold pays when it trends; most profit comes from a few big moves (round 79: big moves pay, false starts cost more).
- Tight stops, scalps and 1-5 minute charts die on the spread; 30-minute bars keep the spread at 2-4% of the stop.
- Fixed targets cut the big winners short; a stop that climbs under each new pullback ("the staircase") keeps them.
- Trading only with the bigger trend (the 4-hour chart) was the one plain filter that helped (round 80 info line:
  $51 / $39 / $139 a month in 2017-22 / 2023-24 / 2025-26). That line was SEEN in round 80, so these rules are not
  chosen blind; the tests below are the ones never run on them, and the demo is the real exam.

## The rules (the bot trades exactly these)
1. GOLD, 30-minute chart, buys and sells.
2. Trend: buy only when the last finished 4-hour bar has EMA 8 > EMA 13 > EMA 21 (sell only when 8 < 13 < 21).
3. Setup: a push of at least 3 x ATR(14, 30-min); a pullback of 23.6-50% of the push; then a 30-minute close above the
   highs of the 2 bars before it (the turn), still below the push high. No signal from a bar that starts 16:00-18:59
   New York (rollover, thin market).
4. Entry: the next bar's open.
5. Stop: 0.25 ATR beyond the pullback low (at least 0.5 ATR from the entry).
6. Exit: no fixed target. Each new pullback-and-turn in the trade's direction (any, trend filter not needed) raises
   the stop to 0.25 ATR beyond that new pullback low. Out after 240 bars (5 days) at the latest.
7. One trade at a time (the bot). Round 80 allowed one buy and one sell at the same time; shown for information.
8. Money: fixed risk per trade and a daily loss limit, picked for a $1,000 account from the results (section C).

## Works if (all five, on the one-trade-at-a-time version)
1. Random timing (round 74 copies: same side, same hold, stop as the same share of price, random day +-60 days, same
   clock time): beats >= 90% of 200 draws in 2017-22 AND in 2023-26.
2. 1.5 x spread: $ a month > 0 in all three periods.
3. Nearby settings (8): push 2 / 4 ATR; pullback 14.6-38.2% / 38.2-61.8%; turn 1 / 3 bars; 4-hour fan with 4 EMAs
   (8 > 13 > 21 > 34); 2-hour fan instead of 4-hour. At least 6 of 8 with $ a month > 0 in all three periods.
4. Years: at least 7 of the 10 calendar years 2017-2026 up.
5. The bot copies the backtest: the new strategy file run through the bot's own backtester (`main.py`-engine, M30 bars
   built from XM minute data, server clock) finds >= 85% of the research trades in the same 30-minute bar, and its
   2017-26 total R is within 25% of the research total.

## Shown for information
- $ a month and $ a day per period; buys vs sells; one-per-side vs one-at-a-time; win rate; longest losing run; best
  3 trades' share of profit; median hold.
- C. The $1,000 table: fixed $10 / $20 / $30 / $50 / $100 a trade -> $ a day and worst drop in each period, and the
  share of trades the bot would skip because 0.01 lot (1 ounce) risks more than 1.5 x the planned $.

Verdict wording: all five -> "works (backtest)", offered as a demo bot; otherwise "does not work" with the reason. The
user asked for the bot, so it is built either way and the verdict says how much the backtest supports it.
Tools: `tools/round90.py` -> `results/round90/results.txt`; bot: `bot/strategies/gold_playbook.py` +
`config_gold_playbook.yaml` (new files; the engine gets an optional trailing-stop hook that no existing strategy uses,
checked by re-running an existing config before / after). Live bots and the dashboard are NOT touched; the user
starts the new bot.

## Result (2026-12-04, `results/round90/results.txt`): passes all five tests - a real edge, but small money and long losing runs
- $33 a trade: 2017-22 542 trades +0.205R ($2.34 a trading day), 2023-24 182 trades +0.155R ($1.79), 2025-26 163 trades
  +0.596R ($6.42). Buys earn in every period; sells mostly in 2025-26. One-at-a-time = one-per-side (the 4-hour trend
  never allowed both). Median hold 8-12 hours.
1. Random timing: beats 100% in 2017-22 (+0.205R vs -0.027R) and 2023-26 (+0.363R vs +0.025R) - yes.
2. 1.5 x spread: $36 / $35 / $137 a month - yes.
3. Nearby settings: 7 of 8 positive in all periods (only pullback 14.6-38.2% fails) - yes.
4. Years at $33: 2017 +2,581, 2018 -402, 2019 -439, 2020 +1,705, 2021 -371, 2022 +597, 2023 +884, 2024 +49, 2025 +555,
   2026 +2,650 -> 7 of 10 up - yes.
5. The bot's own backtester (M30 from XM minute data): takes 100% of the research trades (+5 extra), total +240.6R vs
   +233.3R (+3%) at today's spread - yes. Live check: signals from a 3,050-bar window = full history (600 of 600 bars).
- Weak spots: win 23-31%; longest losing run 21 trades; the best 3 trades are 49% of the 2023-26 profit; at each
  year's RECORDED spread (2017-22 about 2 x today's relative to the price) 2017-22 drops to +0.064R.
- $1,000 (fixed $ a trade): $20 -> $1.42 / $1.08 / $3.89 a trading day, worst drop -$945 / -$441 / -$365; $30 ->
  $2.13 / $1.62 / $5.84, drop -$1,417 / -$661 / -$547. $30 a day would need ~$244 a trade (drops -$4,455 to -$11,539).
- Built: `bot/strategies/gold_playbook.py`, `config_gold_playbook.yaml` ($1,000, 2%, $100 daily stop, magic 620090).
  Engine: optional `trail_stop` hook in `bot/backtest.py` + `main.py` and `modify_sl` in `bot/mt5_client.py`; the 4
  existing configs with CSV data backtest byte-identical before / after. NOT started; live bots and dashboard unchanged.
Status: PASSES (backtest). Demo forward test is the real exam.
