# Round 167 plan (written 2027-01-01, before any result): every scalp again at Exness Zero / Raw costs
User: "with that in mind we can now properly check all the scalp that we tried because you said before that the spread is the reason for it?"
**How:** the old test programs run unchanged from a separate copy; only the spread is replaced (`tools/round167.py`). Old results are not overwritten. Spread = a fixed share of price, so older years are charged today's cost level (project rule since round 27).
**Costs, round trip (third-party figures; Exness's own pages could not be read):**
- A = the advertised best case. Gold $0.11 an ounce (Zero: $5.50 a side, spread 0). Forex $7 a lot, spread 0. Bitcoin $6.
- B = measured. Gold $0.19 (Raw: $3.50 a side + the $0.09 to $0.14 one site recorded on both accounts on 6 Jul 2026, so Zero would be $0.22). Forex $7 + 0.2 pip. Bitcoin $12.
- XM for comparison: gold about $0.62, EURUSD about 1.7 pips, Bitcoin about $40.
No Exness figure was found for indices or Ethereum: they stay out of the verdict.
**Which tests:** rounds 3 (59,556 scalp setups), 68 (night scalper), 77 (46,080 pullbacks), 92 (reward to risk), 93 (AMD), 104 (EMA rejection), 141 (every EMA pair 1 to 50), 146, 148 (First Candle), 152 / 155 / 156 (ICT clips), 162 (20/50 on 1m to 5m), 163 (online scalps), 164, 165, 166 (8/13/21), intraday 5 and 6, gold from the web, tick search and tick scalper. Rounds 69 and 70 lost before any cost: no broker helps, not rerun.
**Order:** A first. What fails at A fails at B. What passes at A goes to B.
**Pass:** the round's own gates, and money in 2017-22, 2023-24 and 2025-26 at B, 100+ trades, t above what the best of that many tries gives by luck. Then: second code, entry 1 minute late, 1.5 x cost, against random entries.

## Results (2027-01-01)
193,433 versions scored with 100+ trades since 2017 (+ rounds 5, 6, 68, 93, tick search, tick scalper, gold_web run as they were: 0 finalists except the evening long below). 185,622 of them have the same version at XM's cost:
- **Make money: 5.0% at XM, 19.6% at the best Exness cost (A). The middle version still loses in every round.** The spread was part of the reason, not the whole reason.
- Middle trade at $33 risk, XM -> Exness A: EMA crosses -$5.73 -> -$1.49, gold pullbacks -$3.82 -> -$1.25, First Candle -$7.84 -> -$1.41, zones -$2.08 -> -$0.99, sweep + gap -$2.76 -> -$1.03, 20/50 -$11.45 -> -$3.85, 8/13/21 first cross -$4.26 -> -$1.57, cross out after 1-10 min -$54.78 -> -$14.52.
- 20/50 on gold at A, 5R, gold hours, since 2017: 1m -304R, 3m -53R, 5m -58R, 15m +116R (XM +104R). Only 15m works there too.

**Survivors of A, checked further:**
- **The user's own 20/50, as a plain cross on Bitcoin 5m: NEEDS A CHEAP BROKER, LEAD.** 20 crosses 50 on 5m with the 4h 200 and the 4h 20/50 the same way, 3:00 to 12:00 New York, stop 1 ATR past the cross candle, 5R (out after 5 days at most), one trade at a time. At $12: 2,565 trades, 19% wins, +0.143R, t 2.9, periods +205 / +54 / +107R; second code 2,609 trades, +0.141R. At XM's $40: +0.00R, so here the spread WAS the reason. At $18 +0.113R, at $24 +0.081R, 1 min late +0.180R, 5 min late +0.171R; all 20 neighbours (16-24 / 40-50) +0.06 to +0.15R; random entries with the same checks +0.027R, 0 of 300 as good. Ticks: 100 trades, +0.395R at $12 (minute model +0.353R), -0.06R at XM's real spread. Held 1 hour in the middle. At $33 a trade: $106 a month, worst drop $2,421, 2019, 2023 and 2025 lose. Weekend loses (-0.17R), weekdays +0.20R (seen after the fact). Below the luck line of 4.9 for 193,433 tries. Overnight swap not charged (8% of trades). The pullback version on Bitcoin 5m stays weak (+36R, t 0.7).
- **Bitcoin 15m, first close past yesterday's (New York day) high or low, follow it; stop 1.5 ATR(14), 2R, out after 4 hours: NEEDS A CHEAP BROKER, LEAD.** All days at $12: 2,281 trades, +0.110R, t 3.9, 9 of 10 years up, drop 32R. 1 min late +0.068R, 5 min late +0.069R, $18 +0.096R, 8 stop / target pairs, 10m to 30m candles, out after 1 to 10 hours: all up. Random candle at the same hours -0.033R (best of 25 +0.002R). Weekdays only: 1,824 trades, 43% wins, +0.151R at $12, +0.093R at XM's $40, 10 of 10 years up at both; weekend loses (-0.052R). Shifted candles +0.082 to +0.163R. Ticks Jun 29 to Nov 12 2026 (101 trades): +0.15R before costs, -0.05R at the real XM spread. NOT a clean pass: luck for the best of 25,807 versions is t 4.5, and "weekdays only" was seen after the fact.
- **PO10 on Bitcoin (round 163 rule, stop 3 ATR, signals 9:30-11:00 New York): passes at XM's own cost**, 301 trades, 48% wins, +113R, t 3.2, 9 of 10 years up, drop 11R; up at 3x spread, 5 min late, candles shifted 1 to 5 min, 5m to 30m, levels 70 to 130; 0 of 300 random sets as good. Ticks: $4,845 against $4,990 in the model (18 trades). Weak recent years: 2023 -6R, 2025 +0.5R. Round 163 had noted "Bitcoin 123R, t 2.8" and dropped it with the strict gate.
- Bitcoin RSI-2 fade 5m (t 9.1 at A, 52,289 trades): +$0 before cost on real ticks, loses at $12. FAILED.
- Bitcoin big candle follow 15m (t 5.5 at A): +0.055R falls to +0.016R one minute late and -0.02R at $20. FAILED.
- Bitcoin evening range fade: +0.035R, t 2.5. Too thin.
- Gold EMA crosses 4m / 5m with the 4h checks (t 4.1 at A with overlapping trades): one trade at a time t 1.6 to 2.3 at A, 5 to 11% of pairs up in all periods at B, no better than random entries with the same checks. FAILED.
- First Candle gold: BREAK1M and FVG5M1 about 0 at B. RETEST5 3R with the trend +0.128R, t 2.1: below luck. NOT PASSED.
- EURUSD 5m pullback 20/30 with 4h checks: +138R at B, 236 trades, t about 3.5, but luck for 115,574 tries is 4.8 and 20/34 and 20/50 fade. NOT PASSED.
- Gold "evening long" 18:00 to 03:00: most of it is the first minutes of the reopen, where the real XM spread is $0.70 to $3. NOT PROVEN.

**Mistakes caught:** tick and minute files carry the broker's clock (New York + 7 hours); my first tick comparison and my first yesterday-break code did not convert. Fixed before the numbers above.
**Open:** Exness's real Bitcoin cost. Sources disagree: Zero $4.375 or $8 to $24 a side a lot, Raw $2 to $3.50 a side plus spread. At $48 round trip the break is still +0.077R on weekdays, t 2.4. Exness figures for indices and Ethereum are missing.

**Last two reruns finished (cost A):** round 102 (structure + Fibonacci): 3 gate passes, the 2 gold ones fail against random entries, and the crypto one is a 4h setup, not a scalp. Round 104 (EMA rejection candle + trailing stop, 2,700 tries): 0 pass, every market loses on average. Nothing above changes.
