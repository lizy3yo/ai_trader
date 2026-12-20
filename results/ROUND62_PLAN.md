# Round 62 plan (written 2026-12-01, before any result): what living with the 30-minute crypto second leg looks like

Rounds 53 and 55 made the 30-minute crypto second leg the best day-trading-speed candidate (robust, $108 / $53 / $61 a
month at $33 a trade). Before any bot decision the user needs the practical picture, in dollars. No new rule; a
profile of the round 53 trades (BTCUSD + ETHUSD, today's XM costs). Own design, no questions.

## Report
1. Money by calendar year (2017-2026) at $33 a trade, trades per week, win rate, average win and loss in $.
2. Months: share of months up, worst month, longest run of losing months, longest losing streak in trades.
3. Weekday vs weekend entries (crypto trades all week; XM's weekend spread is wider).
4. Risk size for the $1,650 demo: the $ per trade at which the worst 2017-26 drop stays within 25% of the account.
5. Together with the live crypto bots' rule (round 46 4-hour Keltner trades) at the same $ per trade: monthly money and
   worst drop, so the user sees the combined swings.
6. Practical note: 30-minute bars start on the same clock minutes in every whole-hour time zone, so XM server-time M30
   bars equal the New-York-clock bars used here.
Tool: `tools/round62.py` -> `results/round62/results.txt`.

## Result (2026-12-01, `results/round62/results.txt`): lumpy but positive - a few big months carry it
| Year | Trades | Win rate | $ at $33 a trade | $/month |
|---|---|---|---|---|
| 2017 | 131 | 45% | +$3,258 | +$272 |
| 2018 | 85 | 36% | -$93 | -$8 |
| 2019 | 80 | 51% | +$2,353 | +$196 |
| 2020 | 132 | 42% | +$2,041 | +$170 |
| 2021 | 118 | 36% | +$75 | +$6 |
| 2022 | 115 | 36% | +$152 | +$13 |
| 2023 | 131 | 41% | +$973 | +$81 |
| 2024 | 155 | 35% | +$289 | +$24 |
| 2025 | 138 | 34% | +$254 | +$21 |
| 2026 (to Nov) | 102 | 33% | +$1,152 | +$105 |
- About 2-3 trades a week. Average loss ~$22-25, average win $34-86. Months up 57-61%; worst month -$265; up to 4 losing
  months in a row; longest losing streak 17 trades (2025-26).
- Most of the money comes in a few strong trend months (best month +$1,176); several whole years are close to flat
  (2018, 2021, 2022, 2024, 2025). Expect long quiet stretches.
- Weekend entries were worse in 2023-26 (-0.24R / -0.04R vs weekday +0.25R / +0.27R) but fine in 2017-22 (+0.30R) -
  an observation only (it was seen after the fact, so it cannot be "tested" fairly on these years).
- Risk size: the worst 2017-26 drop at $33 a trade is -$871; to keep it within 25% of $1,650 about $16 a trade (then
  2025-26 ~ $29 a month).
- With the live crypto bots' rule (4-hour Keltner) at $33 each: $200 / $130 / $74 a month, worst drop -$398 / -$673 /
  -$1,316, worst month -$313.
- XM's M30 chart can be used directly (30-minute bars are the same in any whole-hour time zone).
Status: profile only (no gate). The 30-minute second leg stays the best day-trading candidate; it would be a lumpy,
trend-dependent earner, not a steady daily income.
