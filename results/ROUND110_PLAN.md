# Round 110 plan (written 2026-12-20, before any result of this round): the risk-taker bot

User: "this is not ideal - what i want is a bot that is a risk taker". No new entry: bet bigger on rules that already passed, and add
to winners (pyramiding: rounds 20-21 and 26, second leg: round 53). Round 83 asked for small losses at big risk and failed;
here big swings are accepted, and the question is only how big before the account blows up.

## Streams (today's XM costs, minute-path stops, longs only)
- K4: the live BTC / ETH 4h Keltner rule. ADD: one more unit once a close is +2 ATR above a Keltner entry, own 3-ATR stop, out on the
  close below EMA24. GB: gold bot rule (round 105's copy). S30: ADD on 30-minute bars (round 53's 30-minute second leg).
Packages: A = K4; B = K4 + ADD; C = B + GB; D = S30; E = all four.

## Money
Risk 2 / 5 / 10 / 15 / 20 / 30% of the balance per trade, compounding; start $500 and $1,650. Lots rounded like the bot (smallest lot,
skipped when the smallest lot risks > 1.5x the plan) at TODAY's prices. Trading stops under $100. Floating losses are not marked.
- Replay: one run through 2023-01 -> 2026-11 and through 2025-01 -> 2026-11.
- One-year odds: 2,000 random years built from 8-week blocks, drawn from 2017-22 and, apart, from 2023-26. Bust = the balance ever
  falls below 20% of the start (or $100). Also: chance to double, chance to end the year down, middle result, middle worst drop.

## Choice rule (fixed now)
For each start size: among packages x risk levels with bust <= 10% in BOTH pools, take the highest middle result in the WORSE
pool. This picks from 30 combinations on data that includes 2023-26, so the odds are estimates, not an unseen exam.
If a level is chosen: a separate demo setup (own config files and launcher), NOT started; live bots unchanged.
Tool: `tools/round110.py` -> `results/round110/results.txt`.

## Result (2026-12-20, `results/round110/results.txt`, `asbuilt.txt`): risk-taker built at 5% a trade (demo only, not started)
- **The rule chose package C (crypto trend + add to winners + gold bot) at 5% a trade for both $500 and $1,650.**
- **More risk stops helping above 5-10%.** 2023-26 pool, as built, $1,650: 5% = middle year $4,207, bust 0%; 10% = $4,763, bust 14%; 15% =
  $2,959, bust 39%; 20% = $789, bust 62%; 30% = bust 89%.
- **Built:** `bot/strategies/lt_kelt_add.py` (new add-to-winner unit), `config_risk_btc / _eth / _btc_add / _eth_add / _gold.yaml` (magics
  620101-620105, 5% of the whole balance), launcher `run_risk_taker.bat`. Existing bots and configs unchanged.
- **Bot vs research (`parity.py`):** crypto base bots take 99% of the research trades, the add-ons 88-94%; live-size windows give the same signal
  as full history on all 555 bars checked. Gold matches only 51% (the live rule trades London + New York only), so the odds were redone from
  the five configs' own backtester trades (post-hoc check, same conclusion):
  - $1,650 at 5%, one year: 2017-22 pool middle $8,836, double 79%, down 4%; 2023-26 pool middle $4,207, double 59%, down 17%; middle worst
    drop 28% / 45%; bust 0% in both.
  - $500 at 5%: 2023-26 pool middle $1,187, double 57%, down 21%, middle worst drop 45%.
  - Straight replay from 2025-01 to 6 Nov 2026: $1,650 -> $3,740 with a 70% drop; $500 -> $819 with a 68% drop.
- **Limits:** the trades include the 2023-24 crypto boom and gold's rally; 2025-26 is weaker (BTC +0.03R a trade). Drops count closed trades
  only, so open losses can look worse. The per-bot daily limit is $500, above the config loader's suggested 5-10%, so it rarely acts.
- Not tested live. Do not run together with the normal gold / BTC / ETH bots (same bets twice).
Status: READY FOR DEMO, waiting for the user to start it.

### Month by month (user: "i want it to be per month"; `monthly.py` -> `monthly.txt`, closed trades, $ on $1,650 at the start of the month)
At 5%, 2023-01 to 2026-10 (46 months): up 48%, middle month -$9, usual range -$220 to +$616, best +$3,120, worst -$499 (-30%), 10 months of
+50% or more, 3 doubled. 2025-26 alone: up 32%, middle month -$142, and nine months in a row without a win (Nov 2025 - Jul 2026), then +189%
in Aug 2026. 10% a trade: up 43%, middle -$61, worst -$882. So the money comes from a few big months, not a monthly income.
