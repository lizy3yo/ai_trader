# Volatility breakout on more indices (written 2026-11-27, before any result)

User: "$21 a month is too low, explore more". The US100 volatility breakout (`DAYTRADE_SEARCH_PLAN.md`, bot `nq_vbo`) holds
up 2017-2026. More dollars at the same 2% risk can only come from MORE independent trades, so the SAME rule, with no
re-tuning, is tested on every other stock index XM offers, each in its own exchange's cash hours.

## Rule (unchanged): k 0.5, stop at the session open, no target, flat at the session end, one trade a day
## Markets and cash sessions (exchange local time; XM 1-minute bars with recorded spreads)
US500 / US30 (New York 09:30-15:55), GER40 (Frankfurt 09:00-17:25), UK100 (London 08:00-16:25), FRA40 / EU50
(Paris 09:00-17:25), JP225 (Tokyo 09:00-14:55), HK50 (Hong Kong 09:30-15:55), AUS200 (Sydney 10:00-15:55),
CA60 (Toronto 09:30-15:55). US100 is the reference.

## Join rule for the portfolio (decided now)
An index joins only if, with the unchanged rule and XM costs, it has a per-day luck score >= 2 over 2017-2026 AND a
positive average in each of BUILD 2017-22, CHECK 2023-24 and EXAM 2025-26. Also reported: bot-style fill (market order
the minute after the touch) - an index must stay positive with it.

## Portfolio (only the joiners + US100, then with the 5 passed bots)
$500 start, 2% risk per trade on each strategy, XM minimum lots (a trade the minimum lot cannot size within 1.5x the
risk is skipped), profits reinvested and not reinvested; monthly dollars, worst month, worst drop, months up.

## Result (2026-11-27)
Joins: US100 (+0.122 x risk, t 4.5, 10/10 years) and US500 (+0.085, t 3.2, 9/10 years; bot backtest +0.074R, t 2.5).
Out: GER40 (t 2.6 but -0.03 in 2023-24), JP225 (t 1.4), US30, HK50, CA60 (flat), UK100, FRA40, EU50, AUS200 (losing).
The edge is a US large-cap index effect. Portfolio on $500, fixed $10 a trade, 2021-26: 5 bots alone ~$6/month (only ETH
and Japan 225 can trade at $500); US100 breakout ~$22; US100 + US500 ~$38; all 7 ~$45/month (median $43, worst -$152,
68% of months up, worst drop -9%). Bot config for US500: `config_spx_vbo.yaml` (magic 620075), started by run_nq_vbo.bat.
