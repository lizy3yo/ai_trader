# Round 128 plan (written 2026-12-24, before any result): the ten bots, alone and with the three by-hand setups, on a GFT $100K, hour by hour

User, with the month table of round 126: "the ten bots with these?". Rounds 91 / 117 did not count open profit and open loss; rounds 126 / 127 did. This round puts the ten bots under the same strict replay.
Sets: **T** = the ten bots. **D** = ten bots + the three setups (gold trend, BTC and ETH Keltner then trade nearly the same signal twice). **S** = the three setups in place of those three bots (seven other bots + three setups).
Trades: round 117's list (R after GFT commissions), real lot rounding as in `size50.py`. Hourly open result from XM minute data. The two US index breakout bots are stored with a fixed 10:00 entry; their true entry and exit minutes are
rebuilt from the rule in `tools/vbo_multi.py` (must give the same results). No opposite positions in one market (GFT bans hedging): the later trade is skipped.
Risk a trade: bots 0.05 / 0.1 / 0.15 / 0.2 / 0.25 / 0.3 / 0.4 / 0.5% (T); D and S: bots 0.05 / 0.1 / 0.15 / 0.2 / 0.3%, gold setup 0.4 / 0.6 / 0.75%, crypto setups 0.1 / 0.15 / 0.2%. Same risk in exam and funded. Rules: 1 Step and 2 Step of round 127.
Pick per set and product, on starts 2017-22: most money paid in the first 24 months from buying, among risks with exams failed <= 5% and funded accounts lost <= 5%. Read on starts 2023-24.
Usable if failed <= 10% and lost <= 10% there and it pays more than the three setups alone in both eras (24 months: 1 Step $5,480 / $9,736, 2 Step $5,084 / $9,969). Stress: losers 0.15R worse.
Checks: by-hand part alone equals round 127; a separate plain account on random starts; path end against the recorded result. Then the month table. Tool `tools/round128.py` -> `results/round128/`.

## Result (2026-12-24, `results/round128/results.txt`, `prep.txt`, `check.txt`, `months.txt`, `grid.csv`)
- Checks: all 3,741 index breakout trades rebuilt with their true minutes, 0 different from the stored list; 60 random starts against the separate plain account 0 different; the setups alone equal round 127.
- Picks (2017-22 / 2023-24 starts; first 24 months from buying, exam time included; failed and lost 0% in both eras for all of these):
  | | risk a trade | passed | months | paid in 24 months | 12 months funded, a month |
  |---|---|---|---|---|---|
  | **2 Step, S (7 bots + 3 setups)** | bots $200, gold $600, crypto $150 | 100 / 100% | 8.7 / 7.2 | **$16,123 / $25,019** | **$1,175 / $1,426** |
  | 1 Step, S | bots $150, gold $600, crypto $100 | 100 / 100% | 6.1 / 5.9 | $15,655 / $24,235 | $995 / $1,217 |
  | 2 Step, T (ten bots) | $200 | 99 / 100% | 10.1 / 9.1 | $12,844 / $16,865 | $1,114 / $1,261 |
  | 1 Step, T | $150 | 100 / 100% | 7.8 / 8.0 | $12,135 / $12,732 | $836 / $898 |
  | 2 Step, D (ten + 3) | $100 / 750 / 100 | 93 / 100% | 12.5 / 9.5 | $10,665 / $17,051 | $968 / $972 |
- **S passes the plan on both products (three setups alone: $5,084-5,480 / $9,736-9,969).** D is worse: the doubled trades hit the day limit.
- **Stress (losers 0.15R worse) cuts it by more than half:** 2 Step S $6,070 / $11,167 in 24 months, passed 78 / 100%, funded accounts lost 15 / 0%; 1 Step S $6,798 / $12,739, failed 17 / 0%, lost 32 / 0%. The two index breakout bots make many trades with a small
  edge (+0.11R and +0.08R), so worse fills hurt them most.
- Room of the 2 Step pick over the whole history: worst day 3.85% of 4%, worst drop $6,257 of $10,000. Gold setup at $750 with it loses 38% of the later accounts; bots at $250 or more fail 22-24% of the early exams.
- Corrects round 117: the ten bots at $250 in the exam passed 100% there; with open losses counted 24% of the 2017-22 starts fail. $200 is the limit.
- Account profit a month before the split (2 Step S): average $2,111, middle $1,459, 71% of months up, best Jan 2018 $13,744, worst Jun 2025 -$4,495, no losing year.
- Not modelled: GFT's spreads, lots and symbol names, news and weekend rules. The bots and setups were chosen on this same history, and the bots' demo lost 15% in its first two weeks (3.5% risk, connection problems).
