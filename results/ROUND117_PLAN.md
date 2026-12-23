# Round 117 plan (written 2026-12-22, before any result of this round): replacing a day job - the funded-account route with all ten bots

User: "find everything you can think of -- do whatever you can so we can generate and replace my day to day job properly".
Search check first: rotation / relative strength (round 15, RELATIVE_STRENGTH), carry (ruled out: XM swap markup > carry premium), seasonality / month-end
(14, batch hunts), pairs (hunt), time-series momentum (15, 100), overnight / weekend (8, VBO), vol targeting (10), grids / DCA (hunt), lead-lag (Nasdaq lead) are all
done. The binding limit is not the number of strategies but the capital: at a safe 2% our bots make about $9-20 a trading day on $1,650. So this round sizes the one
route that gives a small trader a big account: GFT funded accounts (rules read 2026-12-22 from help.goatfundedtrader.com, see below).

## GFT 2 Step GOAT $100K as of 2026-12-22 (changes since round 91 marked NEW)
Targets 8% / 6%; daily loss 4% (from the higher of balance / equity at 5 pm New York); max loss 10% static; 3 profitable days (>= 0.5%) per phase, 4 per payout;
Goat Guard 1% floating (split 80 -> 60 -> 40 -> 20%, 4th = breach); first two payouts at most 6%; $4,000 a day profit cap; NEW: largest win >= largest loss each payout
cycle (accounts bought from 8 Oct 2026); NEW: 3% processing fee on each payout; max $400,000 per trader (four $100K); only self-built EAs; no VPS; hedging banned.
Price: homepage shows $478 with codes up to 50-55% off (about $215-239); not confirmed - check at checkout.
## Sets (backtest trades, R after GFT commissions: metals $7 a lot, crypto 0.04% a side, indices $0)
S2 the 7-bot income system (round 91's list) and S4 = S2 + gold playbook + BTC / ETH add-to-winner (the ten bots of `run_20_a_day.bat`).
## Settings
Bots unchanged, no account guard, every bot the same % (exam 0.25% / 0.5%; funded 0.08% / 0.1% / 0.125%); plus a stress where every losing trade loses 0.15R more.
Starts every 14 days 2017-2026, 12 months funded after passing. Reported: pass %, months to pass, $ paid a month after split and fee, alive after 12 months,
and the expected $ per attempt (pass % x first-year pay - price at $239). Then: how many accounts / what route reaches $1,000 / $2,000 / $3,000 a month.
Not modelled (optimistic): floating dips of trades that end as winners, profit give-back after 5 pm, GFT's own spreads and symbol list.
Tool `tools/round117.py` -> `results/round117/results.txt`.

## Result (2026-12-22, `results/round117/results.txt`): the ten bots fit GFT's December 2026 rules best (backtest)
- Practical pick: **S4 ten bots, exam 0.25% a trade, funded 0.1% a trade** (10 bots x 0.1% = at most 1% open, the Goat Guard line): pass **100% / 100%** of starts
  (2017-22 / 2023-26), median **8.1 / 6.8 months** to pass; funded **$633 / $446 a month** paid to the user after the 80% split and the 3% fee, alive 100%, no Goat Guard
  hits, the new best-vs-worst rule never blocked a payout; about +$7,350 / +$4,470 per $239 attempt over the first funded year.
- Stress (every losing trade 0.15R worse): pass 73% / 93%, 10-11 months, **$283 / $267 a month**.
- Faster exam (0.5%): 4 months but 88-94% pass, and only 48-52% under the stress.
- The 7-bot income system makes about half as much ($237-365 a month at 0.1%); the ten-bot set is better in every line.
- Four accounts ($400K, GFT's per-trader limit) on the same trades: about **$1,800-2,500 a month** in the backtest, about **$1,100** under the stress. Same trades on every
  account, so they win and lose together (copying between your own GFT accounts is allowed; hedging across them is not).
- Before any purchase: check the price and the symbol list (US100, US500, JP225, BTC, ETH, GOLD) in GFT's MT5; bots need GFT symbol names and 0.1% of $100K risk settings
  (not built yet); the PC must run them (no VPS). Not modelled: floating dips of trades that end as winners, give-back after 5 pm, GFT's own spreads, and the fact that these
  bots were chosen on the same history.

## Follow-up (2026-12-23, user: "what if we have a prop firm of 50,000"): `results/round117/size50.py` -> `size50.txt`
Same rules, bots and settings (exam 0.25%, funded 0.1%), now with real lot rounding (XM lot sizes, today's prices), which the main run left out:
- **$50K: pass 100% / 100%, 8.5 / 7.3 months, paid $273 / $190 a month; stress $103 / $77** (pass 74% / 94%, 11-12 months).
- **$100K corrected for rounding: $543 / $386 a month (was $633 / $446); stress $202 / $200 (was $283 / $267).** So four $100K accounts: about $1,540-2,170, stressed about $800.
- 30 Nov - 22 Dec 2026 on $50K: exam -$297 (worst dip -$1,215), funded -$119 (worst dip -$486); limits $2,000 a day / $5,000 total.
- Price: the $50K GOAT price is not clearly labelled on the homepage; a 50K row shows $308 / $154 (probably list / 50% off). Check at checkout. GFT's own lot sizes are unknown.
