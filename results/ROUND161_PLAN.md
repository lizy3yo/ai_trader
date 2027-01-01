# Round 161 plan (written 2026-12-28, before any result): the trusted prop firms

User: "check different prop firms that is good/reliable ... the best prop firm that offers the best ones". Trust is read online first, then our bots are replayed on each trusted firm's rules (read on their own sites 2026-12-28), with real smallest lots, as in round 160:
- FTMO 2-Step Swing $10K (EUR 89) and $25K (EUR 250): 10% + 5%, 5% a day, 10% static, 80%, first payout 14 days after the first trade, no consistency or open-loss rule, fee back with the first payout. Swing because a funded Standard account may not hold over a weekend or trade within 2 minutes of big news. Also the version "selected countries" get on Swing since 2026-12-17: 10% + 6%, 3% a day (list not published, shown at checkout).
- The5ers High Stakes Classic $10K ($78) and $25K ($195): 8% + 5%, 5% a day, 10%, 80%, payouts taken as every 14 days (not confirmed), 3 profitable days, fee back.
- FundedNext Stellar 2-Step $15K ($120) and $6K ($60): 8% + 5%, 5% a day, 10% static, 80%, first payout after 21 days then 14, at most 3% open risk, fee back with the first payout, bots cost extra (price not found).
- Comparison: Goat Funded Trader 2 Step $10K ($39), round 160.
Exam with the six at 2 / 2.5 / 3%; after passing all nine at 0.75 / 1 / 1.25 / 1.75%. Pick on starts 2017-22 (most kept after 12 months), read starts 2023 on, with losers 0.05R and 0.15R worse.

## Trust check (read online 2026-12-28)
- **Goat Funded Trader: no longer recommended.** Trustpilot hides its rating for a breach of guidelines and says it removed fake reviews; 41% of the reviews are 1 star; many December 2026 reviews report payouts refused for "coordinated group trading" (claims, not proven). Firm says its risk team found copied trades.
- FTMO: since 2015, Prague, bought the regulated broker OANDA in 2025, Trustpilot 4.8, claims $650M+ paid (no independent tracker). Philippines not on its restricted list. Own bots and VPS allowed.
- The5ers: since 2016, Trustpilot 4.7 (48,725 reviews), $105.3M payouts verified by Payout Junction. Philippines not on the list ("including but not limited to"). Own bots only; the terms may ask for approval first. No trades within 2 minutes of big news. Some reports of slow payouts and checks.
- FundedNext: since 2022, Trustpilot 4.5 (87,558), $379.6M verified, $22.5M in the last 30 days. Bots under $50K for an extra fee (not found). At most 3% open risk. Restricted list partly an image.
- FundingPips: PropWorld says $163.4M verified; own site not read; its FundingTicks brand closed in January 2026 after stricter rules were applied to existing accounts.
- **XM: the Philippine SEC issued a cease-and-desist order (dated 2025-11-07, reported 2025-12-12) because XM is not registered there.** No later update found; nothing found on clients' withdrawals.
- None of the prop firms was found to be regulated as a prop firm.

## Result (`results.txt`, `months.py`), starts 2023 on, 12 months, losers 0.15R worse in brackets
| Account | Passed in 6 months | Failed | Kept at 12 months |
|---|---|---|---|
| The5ers $10K $78 | 84% | 0% | $1,289 ($405) |
| FTMO $10K EUR 89 | 72% | 0% | $1,195 ($294) |
| FTMO $10K, 3% day version | 61% | 16% | $944 ($186) |
| FundedNext $15K $120 + bot fee | 96% | 0% | $2,336 ($825) |
| FundedNext $6K $60 + bot fee | 82% | 0% | $1,055 ($369) |
| The5ers $25K $195 | 97% | 0% | $3,936 ($1,459) |
| FTMO $25K EUR 250 | 95% | 0% | $3,714 ($1,204) |
| Goat Funded Trader $10K $39 (round 160) | 78% | 0% | $959 ($253) |
- Bought on January 1 of 2017 to 2026, kept in the first year on average: The5ers $10K $1,001 (2017 failed), FTMO $10K $684 (2017 and 2020 failed). 2026 starts: none passed within 3 months; by November 26 79% (The5ers) and 65% (FTMO).
- Not modelled: news rules, each firm's own spreads, lot steps and leverage.
- **Pick: FTMO is the most trusted; The5ers $10K at $78 fits the bots and the $100 budget best. Nothing bought.**

## Follow-up 2026-12-31: the six RUNNING bots (Breakout team) on The5ers $100K ($455), user asked for the month table (`round161/team100.py`)
- $300 a trade, 14-day payouts, 80%. One account from Jan 2017: passed 2017-06-16, never lost, $181,769 paid (82 of 119 months), last 12 months $11,600. Losers 0.15R worse: $106,008, last 12 months $2,838.
- Bought each Jan 1: average $6,167 kept in the first year; 2026 not passed by Nov 26. Worse fills: average $483, 8 of 10 got nothing in year one.
- Starts 2023 on: passed in 6 months 35%, in 12 months 95%, 0% failed; worse fills 3% / 38%, 12% failed.
- $500 a trade: first year $16,400 on average, but the 2017 chain loses the account 3 times and fails one exam.
- Not modelled: news rule, the firm's own spreads.

## Follow-up 2026-12-31: the same six bots on GFT $100K, with and without an exam (`round161/gft100.py`, `gft100.json`)
Sale prices of 2026-12-25 ($261 2 Step GOAT, $666 Instant Premium), a lost account is bought again. After fees, 2017 to 2026-11-26 (losers 0.15R worse in brackets); first year = weekly starts 2023 on, 12 months:
- With exam, $300: $137,096 ($65,390), last 12 months $7,838 ($397), 1 lost + 1 failed; first year $4,156 (-$124), 17% passed in 6 months.
- No exam, $300: $156,671 ($94,408), last 12 months $12,276 ($4,092), 6 lost (13); first year $14,812 ($5,402), 12% (80%) lost within the year.
- No exam, $200: $109,887 ($67,340), last 12 months $4,682 ($4,882), 1 lost (3); first year $9,602 ($5,234), 0% (12%) lost.
- GFT stays not recommended (payout complaints, Trustpilot hides the rating).

## Follow-up 2026-12-31: $750 a trade on a $100K account (`round161/big750.py`, `big750.json`), after fees, 2017 to 2026-11-26 (0.15R worse in brackets)
- Six bots, The5ers: $283,248 ($98,242), last 12 months $6,887 (-$2,730), 10 accounts lost + 5 failed exams (13 + 14); first year $21,246 ($2,485). At $300: $181,769 ($106,008), none lost.
- Six bots, GFT with exam: $11,477 (-$2,398), 20 lost + 16 failed. GFT no exam: every account lost within days (533 bought).
- 20/50 alone, The5ers: $44,422 ($38,295), none lost, but passed only after 15 months in the 2017 chain; starts 2023 on: 16% passed in 12 months, no payout in the first year.

## Rules check 2026-12-31 (read on the firms' own pages): The5ers pick withdrawn until they approve in writing
- The5ers prohibited practices (updated 2026-11-30, exam and Pro): "bulk trading" = several trades open at the same time, example names automatic tools; also one-sided bets, overexposure to correlated markets. Penalty: no refund, no profit, permanent ban. Terms: own bots need written approval first. Nothing within 2 minutes of big news. 30 days idle = expired.
- Our six bots: 66% of trades open while another trade is open, 16% within 1 minute of another bot's trade, up to 6 open; gold, BTC, ETH and the dip-buyer only buy. So as they run now they break the bulk trading wording.
- FTMO: no ban on several trades at once found; own EAs allowed (200 open orders, 2,000 server requests a day). Also lists one-sided bets, overexposure to correlated symbols, and trades opened within 2 hours of a market close of 2+ hours. Swing: news and weekends free.
- Paid-out backtest is about the same after passing (FTMO $182,179, The5ers $181,769, $300 a trade on $100K); FTMO passes slower (12% against 35% in 6 months).
- FTMO Consistency rule (from 2026-10-12): 1-Step best day at most 50%, new Instant account at most 30% (10% trailing loss); none found for the 2-Step. The US100 and US500 breakouts take the same side on 1,369 of the 1,417 days they overlap. **Pick is now FTMO 2-Step Swing.**

## FTMO 2-Step Swing with the six running bots, 5% against 3% a day (2026-12-31, `round161/ftmo6.py`), after fees, 2017 to 2026-11-26 (0.15R worse in brackets)
- $10K at about $40 a trade: 5% $21,179 ($10,132), 1 lost + 1 failed, first year (starts 2023 on) $830 ($82), 49% passed in 6 months; 3% $13,822 ($4,050), 4 lost + 3 failed, first year $743 ($28), 43%.
- $100K at $300: 5% $182,179 ($98,965), none lost, first year $4,087 (-$318); 3% $136,632 ($57,157), 2 lost + 1 failed, first year $3,434 (-$415).
- Which limit the Philippines gets: NOT known. The order page needs a login, the country list is not published, web search found nothing.

## Growing to $400K on FTMO (2026-12-31, `round161/scale.py`): one $10K ($40 a trade), payouts buy $100K accounts ($300), four at most
FTMO: several accounts allowed, $400K in total per trader or strategy, challenges included. 5% a day, sale price $515 for the $100K. Money to the user after fees, average of starts every 14 days (0.15R worse in brackets):
- Year 1 $301 ($45), year 2 $16,716 ($1,260), year 3 $63,855 ($8,131), year 4 $81,542 ($30,851), year 5 $70,361 ($38,622). $400K reached after 17 months in the middle (29).
- Down after year 1: 29% (71%); after year 2: 7% (34%). Started January 2017: $652,051 ($298,809); with worse fills all four $100K are lost on the same day, 2026-07-29.
- Same trades on every account, so no spreading of risk. Overlapping starts, not independent.
