# Round 91 plan (written 2026-12-04, before any result of this round): GFT prop-firm challenges on our bots

The user: "check the gft prop firm / i can have 250 dollars for a firm / whats the best deal / it has a consistency
rule / make sure that their rule is pass to our strategy". GFT = Goat Funded Trader. This round replays our bots'
real backtest trades under GFT's written rules and says which challenge (at most $250) our bots would most likely pass
and get paid from. Backtest only; buying a challenge is the user's decision and action.

## GFT facts used (help.goatfundedtrader.com and goatfundedtrader.com, read 2026-12-04, rules for accounts bought now)
Prices are the Cyber Monday sale (code CYBERMONDAY50, 50% off; the $99 promo takes no code).
| Challenge ($100K unless said) | Price | Targets | Daily loss | Max loss | Funded extras |
|---|---|---|---|---|---|
| A 2 Step Promo $100K | $99 | 10% / 5% | 3% | 8% static | 1% floating = Goat Guard-style split cuts (60/40/20%, 4th = breach); consistency 40%; best trade >= worst trade; $2,000 a payout max; floor rises to $100K after the 1st payout; 4 profitable days a payout |
| B 2 Step GOAT | $248 | 8% / 6% | 4% | 10% static | Goat Guard 1% (60/40/20%, 4th = breach); no consistency; 4 profitable days; first 2 payouts max 6% |
| C 2 Step GOAT, 1% floating toggle | $165 | 8% / 6% | 4% | 10% static | 1% combined floating loss = instant breach in EVERY phase; rest as B |
| D 2-Step Premium (6% / 3% options) | $225 | 10% / 6% | 3% | 10% static | Goat Guard 1%; 7 profitable days a payout; 85% split; best >= worst; first 2 payouts max 6% (assumed) |
| E 1 Step | $207 | 10% | 3% | 6% static | Goat Guard 1%; 4 profitable days; first 2 payouts max 6% |
| F Instant GOAT $50K (no exam) | $244 | none | 3% | 6% trailing | 1% floating = breach (assumed hard); consistency 15%; 5 profitable days a payout |
All: profitable day = a day (5 pm to 5 pm New York) closing >= +0.5% of the starting balance; 3 of them in each exam
phase (none on F); funded payouts every 14 days, 80% split (D 85%); funded day profit above $4,000 removed (A-E).
Daily loss limit is measured from the higher of balance / equity at 5 pm New York. Costs: forex and metals $7 a lot
commission, crypto 0.04% of position value a side, indices $0. Leverage: exam 1:20 metals / indices, 1:2 crypto;
funded 1:10 / 1:2. 80% margin rule. No hedging (opposite positions on one symbol). Only self-built EAs. No VPS.

## Strategy sets (trades already on disk, R at today's XM costs, then GFT costs added on top)
- S1 Gold bot: the round 90 gold playbook (one trade at a time, 887 trades 2017-26). Commission $0.07 an ounce.
- S2 Income system: the 7 bots' backtest trades (gold trend, S&P dip-buyer, Japan 225, ETH / BTC Keltner, US100 /
  US500 breakouts). Gold $0.07 / oz, crypto 0.08% round trip, indices $0.
- S3 Both: S1 + S2; a trade is skipped if its symbol has an open trade the other way (no hedging).
GFT costs are ADDED to XM's spread (conservative: GFT's raw spreads are likely tighter than XM's).

## How a challenge is played (fixed $ risk on the starting balance, no compounding, as prop accounts count)
- Risk a trade: exam r_e = 0.25 / 0.5 / 0.75 / 1.0% of $100K; funded r_f = 0.3 / 0.45 / 0.9%.
- Account guard (the bot would need it): skip a new trade if total open risk would pass the cap (exam: daily limit
  minus 1%, so 2% or 3%; C and F and every funded account: 0.9%, under the 1% floating rule), or if today's closed
  loss + open risk + the new risk could pass the daily limit minus 0.5%, or if balance - open risk - new risk could go
  below the max-loss floor + 0.5%, or if open margin would pass 80%.
- Losses: a breach needs a real loss beyond the guard (trades that closed worse than their stop). Floating dips of
  trades that ended as winners, and give-back of floating profit counted at 5 pm, are NOT modelled (optimistic).
  Floating 1% check: the summed final losses of trades open at the same time reaching -1%.
- A phase passes on the first day the target and the profitable days are both met; it fails on a breach; it is
  "still going" after 24 months. Starts: every 14 days from 2017-01-02. Funded: the 12 months after passing.
- Payouts every 14 days when the rules allow (profitable days, consistency, best >= worst trade). A keeps a $3,000
  cushion (its floor rises to $100K after the 1st payout) and takes at most $2,000; B-E take all profit (first two
  at most $6,000); F takes all profit.

## Reported
Per set x challenge x risk: pass %, fail %, still going %, median months to pass; funded year: chance alive after
12 months, $ paid to the user a month and a trading day, payouts blocked by consistency / best-vs-worst; expected $
per attempt = pass % x first-year pay - price.
## Choice rule (picked on starts 2017-2022, then shown unchanged on starts 2023-2026)
For each set, the challenge + risk with the highest expected $ per attempt in 2017-22 starts, among prices <= $250.
"Our bots pass GFT's rules" if that choice has expected $ > 0 in 2017-22 AND in 2023-26 starts, and no rule
(margin, hedging, consistency, news, weekend) blocks the strategy in a way the guard cannot fix.

Tool: `tools/round91.py` -> `results/round91/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-04, `results/round91/results.txt`): our 7-bot income system fits GFT's rules; the gold bot alone does not
- Pre-registered choice (expected $ per attempt, picked on 2017-22 starts): S1 gold bot -> E 1-step, +$695 / +$6,394
  per attempt (2017-22 / 2023-26 starts; pass only 38% in 2017-22, funded accounts mostly get stuck at the floor);
  S2 income system -> C GOAT 1%-floating, +$16,808 / +$15,477 (pass 96% / 97%, ~$1,470 / $1,350 a month funded);
  S3 both -> D Premium, +$11,763 / +$14,963. All three "pass" by the rule; S2 is by far the strongest.
- Consistency rules: the Promo's 40% rule held up 2-3 payout windows a year for the income system and almost every
  payout for the gold bot alone (lumpy: a few big days); the Instant GOAT's 15% rule paid ~nothing. GOAT 2-step,
  Premium and 1-step have NO consistency rule. Best-vs-worst trade never blocked. News cap / weekend rule: rare.
- Extra checks (added after seeing the results, not pre-registered):
  - F1 the income system as one $100K account: 0.45% a trade with 0.9% open cap -> worst drop -9.7% (at the 10% floor);
    0.30% -> -7.3%; 0.125% a bot, no cap -> -3.2%, $5,200-11,500 a year gross, every year up.
  - F2 today's bots unchanged (no account guard), every bot 0.125% funded (7 x 0.125% < 1% floating), exam 0.5%:
    B GOAT 2-step pass 97% / 99%, $480 / $391 a month paid, alive 100%; D Premium 96% / 97%, $397 / $301; A Promo
    93% / 92%, $166 / $121; C 1%-floating FAILS the exam at 0.5% (7 x 0.5% open > 1%).
  - F3 stops slip 0.15R on every loser (with guard): C collapses (pass 0-20%), funded 0.45% dies everywhere
    (Goat Guard x4); B / D at 0.3% funded still ~$370-540 a month.
- Practical pick for the user's $250: B 2 Step GOAT $100K ($248 with CYBERMONDAY50): no consistency rule, 4% daily,
  10% static, Goat Guard only cuts the split. Robust in A-F: ~$20-50 a trading day once funded in the backtest,
  ~5 months to pass at 0.5% a trade. C ($165) is the rule's pick but one slipped stop can close it.
- Not modelled (optimistic): floating dips of winning trades, profit give-back after the 5 pm reset, GFT's own
  spreads and symbol list (JP225 not confirmed), and the income system's selection bias (its 7 bots were chosen
  from many tested ideas). The XM demo forward test (from 2026-11-30) is the real check.
Status: PASSES (backtest) for the income system on GOAT 2-step; gold bot alone: weak fit.
