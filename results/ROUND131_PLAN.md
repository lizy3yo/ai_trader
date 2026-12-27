# Round 131 plan (written 2026-12-24, before any result): which bots to put next to the breakout bot

User: "this is the 1 bot that is good, what bot should we add also". Breakout bot = the three setups (gold 1h, BTC / ETH 4h, 2 ATR stops). Candidates = the seven other passed bots of round 128 (its three twins, gold trend and BTC / ETH Keltner, are the same trades and left out).
1. $33 a trade each: every bot added alone, then step by step (at each step the bot that gives the most $ a month per $ of worst drop on 2017-22 only). Shown on 2017-22 / 2023-24 / 2025-26: $ a month, worst drop, months up, monthly correlation with the breakout.
   A bot is worth adding if the team earns more in all three periods and more per $ of worst drop in 2017-22 and in 2023-26.
2. The teams of step 1 on a GFT 2 Step $100K (engine and risk grid of round 128, pick on 2017-22, read on 2023-24), plain and with losers 0.15R worse.
Tool `tools/round131.py` -> `results/round131/`. The bots were chosen on this same history, so this ranks them, it does not prove them again.
Step 2 teams (fixed after step 1, before the account results): breakout alone, + US100, all seven, and the bots marked ADD in step 1 (US100, US500, S&P dip-buyer, Japan 225), the two breakouts US100 + US500 only, and ADD + gold playbook.

## Result (2026-12-24, `results/round131/team.txt`, `prop*.txt`, `history.txt`): add US100 breakout, US500 breakout, S&P dip-buyer, Japan 225 pullback
- At $33 a trade: breakout alone $147 / 119 / 96 a month, worst drop $711, 59% of months up. **+ US100 breakout $204 / 190 / 143, drop $634; + US500 breakout $184 / 151 / 148, drop $511**, both 71% of months up, correlation -0.08 / -0.14. + S&P dip $148 / 124 / 103,
  + Japan 225 $148 / 120 / 98 (small). Not added by the rule: gold playbook ($188 / 164 / 234 but drop $1,344), BTC add-on and ETH add-on (correlation +0.64 / +0.59, drop $858 / $826).
- **$100K 2 Step (2017-22 / 2023-24 starts): breakout + the four ADD bots, gold $600, crypto $200, bots $300: passed 100 / 100% in 8.0 / 7.7 months, funded $1,304 / $1,585 a month, none lost;** stress 92 / 100%, $744 / $831, none lost. Breakout alone $743 / $801 (stress $642 / $602),
  + US100 only $1,074 / $1,214, US100 + US500 $1,241 / $1,572, all seven $1,175 / $1,426 (equals round 128; stress 7% lost). With the gold playbook $1,288 / $1,721 but stress loses 46 / 21% of the accounts.
- Whole history of the pick: see `history.txt`. Same history the bots were picked on; the two index bots trade often with a small edge, so real fills on demo decide it.
- **Without Japan 225 (the user doubted it: 30 trades in 10 years, $1-2 a month):** breakout + US100 + US500 + S&P dip, same risks: $1,296 / $1,550 a month, passed 100 / 100% in 8.0 / 7.7 months, none lost; stress $737 / $838, passed 90 / 100%, failed 3 / 0%, lost 3 / 0%. At $33: $243 / 227 / 202 a month, drop $854, 71% of months up. **Final team: these four.**

## Built (2026-12-24, demo only, not started, not tested on a live MT5)
`run_breakout_team.bat` + `config_team_gold / btc / eth / us100 / us500 / us500_dip.yaml` (magics 620161-620166, 2% of the whole balance, 2 ATR stops on the three breakout bots, per-bot daily stop $100).
They trade day and night (the tests skipped midnight-6am Manila because a person would sleep). Do not run with any other bot set.
- **Bots against the tests** (`bot_check.txt`, at today's spread): breakout bots $152 / 135 / 78 a month, average $135, drop $646; tested $149 / 124 / 103, average $135, drop $670. Dip-buyer 179 trades = 179.
  US100 + US500 breakouts, June-November 2026: 185 bot trades, 185 tested, 183 on the same day, sum +16.1R against +15.3R, but single days differ (stops hit inside the first minute after the open).
- **At $1,650 with XM's real lot steps** (`demo_size.txt`): $225 / 217 / 155 a month, average $210, middle month $180, 70% up, worst month -$454, best $1,513, worst drop $778, 38 trades a month. Below about $1,100 gold is mostly skipped (smallest lot too big).
- **New in the shared bot code, off for every other bot:** `mt5.reconnect` (attach again after a lost connection; never opens a closed MT5) and `mt5.demo_only` (refuses a real-money account, checked on every loop). Checked with a pretend MT5 (`live_check.py`): reconnect, buy, stop size, rule exit, real account refused.

**Dashboard (2026-12-24):** the Bots card now has six bot sets (Breakout team, Income system, $20 a day, Risk-taker, Bold, Analyst) with one start button per set; only one set runs at a time, and every set except the income system is refused on a real account.
`dashboard/registry.py` lists them; `tools/dashboard_set_backtests.py` rebuilds the backtest lists of the new sets (`tools/dashboard_backtests.py`: the income system). Checked with a pretend MT5 and pretend bot processes, not on the live terminal.

**On time (2026-12-24; the user does not want late entries):** the 9 live demo entries of 1-10 December came 0-5 s after the candle closed; the real loss was the lost MT5 link (about 10,000 failed retries in a row per bot, roughly 3.5 days). Team configs now retry every 5 s and re-attach,
keep Windows awake (`session.keep_awake`) and log every 1-hour / 4-hour / daily candle check with its delay (`session.log_checks`). Off for all other bots. `timing_check.py`: order 0-9 s after the close, 43 s after when the link came back 40 s late; a candle missed completely is skipped and logged.
**The user started the Breakout team on the demo account from the dashboard at 22:20 on 2026-12-24** (version before keep-awake / fast retry; it has the 30 s reconnect).
