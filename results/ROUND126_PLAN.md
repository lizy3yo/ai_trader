# Round 126 plan (written 2026-12-24, before any result): the by-hand set on a $100K prop account, how high can the risk go

User (with the gold month table): "what about a prop firm a 100k dollars one? and then we have this also / ofcourse the risk can be higher also / and if possible in that way".
Set A of round 125 (2 ATR stops, original exits). Round 125 used one risk for all three; gold never holds a big open profit (target 2.5R), so gold may carry more risk than crypto.
Rules (GFT 2 Step GOAT, December 2026, as in round 117): targets 8% / 6%, 3 days of +0.5% per phase; day loss 4% from the higher of balance and equity at 5 pm New York; 10% static; funded: 80% split, 3% fee, payout every 14 days with
4 days of +0.5%, first two at most 6%, best win >= worst loss per payout, day profit cap 4%, open loss of 1% = Goat Guard (split 80 / 60 / 40 / 20%, the 4th ends the account).
New: replayed hour by hour with open profit and open loss (minute lows), which rounds 91 / 117 / 125 left out. GFT commissions taken off. Lots not rounded (small at these sizes).
Risk a trade: gold 0 / 0.25 / 0.5 / 0.75 / 1%, crypto (BTC, ETH each) 0 / 0.1 / 0.2 / 0.3 / 0.5%, exam and funded chosen separately. Starts every month 2017-01 to 2025-11; exam at most 24 months, then 12 months funded.
Pick: on starts 2017-22 only, the exam risk with the fastest pass among pass >= 90%, and the funded risk with the most paid among account lost <= 5%; then read 2023-25 starts. Usable if there pass >= 80%, lost <= 10%.
Stress: every loser 0.15R worse. Compare with the ten bots ($386-543 a month). Tool `tools/round126.py` -> `results/round126/`. Monthly table at the picked risk in the same form as the user's picture.

## Result (2026-12-24, `results/round126/results.txt`, `check.txt`, `months.txt`)
- Bug found and fixed before use: the open-loss (Goat Guard) count skipped the hour a stop is hit, so 1% gold looked safe. Check: a separately written hour-by-hour account agrees on 150 of 150 random starts and risks (exam and funded).
- **The planned pick rule failed:** no exam risk passes 90% of the 2017-22 starts (best 78%). Highest pass rate taken instead (changed after seeing that): exam gold 1% / crypto 0.2%, which then passes only 63% in 2023-25 with 34% failed. FAIL by the plan.
- **Funded risk picked on 2017-22: gold 0.75%, crypto 0.2% a trade ($750 / $200): $648 a month paid in 2017-22, $924 in 2023-25, no account lost; stress $580 / $721, none lost.** The same risk in the exam (seen after): pass 78 / 91%, 0 failed, the rest
  unfinished after 2 years, 13.3 / 10.4 months; stress 67 / 91%.
- Limits of the risk: gold 1% = every stop is a 1% open loss, account closed in 100% of the starts; crypto 0.3% = two days over 4% (4.62%, 4.28%), 18-28% lost; at the pick the worst day is 3.21% of the 4% allowed, worst drop $8,724 of $10,000 over the whole history
  (closed trades, no payouts): thin room.
- Account profit before the split: $1,179 a month on average, middle month $575, 61% of months up, best Aug 2020 $11,462, worst Jul 2024 -$3,684, 2022 -$3,446, best 3 months 24% of all.
- Corrects round 125 ("does not fit"): that round forced one risk on all three. Compared with the ten bots ($543 / $386 a month): more money, longer exam, lower pass rate; the ten bots were not replayed hour by hour, so not a like-for-like comparison.
  Three of the ten bots trade nearly the same signals (gold trend, BTC and ETH Keltner), so running both on one account doubles those trades.
- Not modelled: GFT's own spreads, lot sizes and symbols; the setups were found on this same history.
