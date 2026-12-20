# Round 22 plan (written 2026-11-30, before any result)

Own design, no questions (user: "find a new strategy / create your own strategy").
Idea: the only edges that survive XM costs in this scope are LONG trend breakouts (crypto Keltner, gold 360-bar breakout).
Crypto and gold also fall in fast, one-way moves (BTC/ETH 2018, 2022, late 2025-26; gold 2018, 2020-21, 2022), while the
long bots sit idle. Mirror each proven breakout to the DOWN side as a separate "bear market" bot. The crypto Keltner short
side has never been tested here (both crypto finds were long-only by design); XM charges less swap on crypto shorts
(BTC -$21.5 vs -$32.2 a day per coin) and PAYS swap on gold shorts.

Costs and fills: XM spread floor; shorts sell the bid at the next open and buy back at the ask; stop checked on the ask
(high + spread); stop first; XM swaps on the short side (crypto every night scaled by price, gold tripled on the MT5 triple
day). R = profit / stop distance (3 x ATR at entry). $ = R x $33.

## A. Crypto Keltner breakdown (BTCUSD + ETHUSD, 4-hour bars, rules = the live bot mirrored)
- A1: sell at the next open after the first close below EMA(24) - 2 x ATR(24) (Wilder); buy back at the next open after a
  close above EMA(24); backup stop 3 x ATR(24) above the entry. No filter.
- A2: A1, only when yesterday's daily close is below its 200-day simple average (bear market).
- A3: A1, only when the 4-hour close is below the 4-hour EMA(200).

## B. Gold trend breakdown (GOLD 1-hour bars, the gold bot mirrored)
- B1: sell at the next open after the first close below the lowest low of the previous 360 bars while below EMA(400);
  stop 3 x ATR(14) above, target 5 x ATR(14) below; 3-bar cooldown after a trade.
- B2: B1, only when yesterday's daily close is below its 200-day simple average.

## Pass (each variant, pooled over its markets) - ALL of:
1. BUILD 2017-22: >= 40 trades, average >= +0.20R, monthly t >= 2.0 (monthly $ incl. zero months), every market's average > 0.
2. CHECK 2023-24: average >= -0.10R (a bull period: the variant must not bleed).
3. Together with its long bots (A: the BTC + ETH Keltner longs; B: the gold bot), scaled to the long bots' worst drawdown,
   more dollars a month than the long bots alone in BUILD AND CHECK.
4. EXAM 2025-26 (shown only if 1-3 pass): average > 0R, and long + short at equal drawdown makes more $/month than longs alone.
Lot check at $1,650 for any pass. Tool: `tools/round22.py` -> `results/round22/results.txt`.

## Result (2026-11-30, `results/round22/results.txt`): 0 of 5 pass
- A1 crypto breakdown, no filter: 2017-22 199 trades +0.08R (t 0.5); all the money is 2018 (+$1,152), 2017/2019/2020 lose;
  2023-24 -0.07R. A2 (200-day bear filter): +0.35R in 2017-22 but t 1.1 and -0.26R in 2023-24. A3 (EMA200): +0.23R, t 1.2,
  -0.07R in 2023-24. Adding any of them to the long Keltner bots LOWERS $/month at equal drawdown ($71.8-78.6 vs $82.9
  in 2017-22; $41.9-47.9 vs $75.1 in 2023-24).
- B1 gold breakdown: +0.13R (t 1.1) in 2017-22, -0.11R 2023-24. B2 (200-day filter): +0.09R (t 0.6). Fail.
- Takeaway: the crypto / gold trend edge is long-side only; down-moves don't trend cleanly enough after XM costs.
