# Round 49 plan (written 2026-12-01, before any result): crypto Keltner entries confirmed by the other coin

The live crypto bots buy a 4-hour close above EMA24 + 2 ATR. Idea: a breakout is sturdier when the other big coin agrees.
Take an ETH entry only if BTC's last 4-hour close is above BTC's EMA24 (its Keltner middle), and a BTC entry only if ETH's
is above ETH's. Funding / DVOL filters were tested (round 12); the other coin's trend never was. Own design.
Trades: round 46's 4-hour long-only Keltner trades on BTCUSD and ETHUSD (`results/round46/<tag>/trades.pkl`, the live
rule on New-York-clock bars; today's XM costs and the 1.5 x spread run). 4-hour closes and EMA24 from the hourly bars
(`results/round31/hourly_<SYM>.pkl`, closes at hours divisible by 4), using only closes at or before the decision.

## Candidate (1): OTHER-UP filter on both coins pooled
## Pass - as round 32, in BOTH 2023-24 and 2025-26
1. Kept trades average more R than removed trades.
2. Kept average beats >= 95% of 1,000 random filters keeping the same number of trades.
3. $/month at equal worst drop (kept $/month x all drop / kept drop) >= all trades' $/month.
4. Step 1 also holds at 1.5 x today's spread (2023-24).
2017-22 shown for reference. Tool: `tools/round49.py` -> `results/round49/results.txt`.

## Result (2026-12-01, `results/round49/results.txt`): fail
The other coin is almost always above its middle line when one coin breaks out (filter removes only 3-5% of trades:
10 of 199, 3 of 95, 3 of 88). The removed trades did lose (-0.30 / -0.34 / -0.78R) but are too few to matter: beats
random filters only 78% (2023-24) and 92% (2025-26); $/month +$77 -> +$79 and +$13 -> +$16. Status: FAILED (too small to
be told apart from luck). Live bots NOT changed.
