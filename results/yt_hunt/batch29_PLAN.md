# Hunt batch 29 plan (2026-11-27), written before testing - new rules from search round 5 (screen files s056-s060)

Search round 5: 104 new terms (`queries5.txt`), registry 19,435 -> 28,923. Title screen: 174 promising, 32 set aside by eye
(tutorials, news, paid EAs), 141 transcribed (1 blocked by YouTube) and screened: 4 new rule families (6 videos).
Rules below come from the medium.en transcripts. Same costs and pass bar as before (B1.summarize; SPY rules vs random entries).

## Part A - Elder Triple Screen (0zojFghDnsw BacktestedHub SPY; Z6DBjN9_CVs BacktestedHub XLK; bdL1p5bSOys = same rule on NVDA)
Weekly MACD(12,26,9) histogram on completed weeks: rising (this week > last week) = tide up, falling = tide down; the tide for
day i is the last completed week before day i's week. Daily Force Index = (close - previous close) x volume, FI2 = its 2-day EMA.
- A1 (video's rule): tide up, FI2 was below 0 yesterday and turned up today -> buy stop one tick above today's high, valid the
  next day only. Initial stop 2 ATR(14) below the entry, then a 2 ATR trailing stop (stop = max(stop, close - 2 ATR)), long only.
- A2 (Elder's book wording): same, but the setup is simply FI2 < 0 today (no turn needed).
- SPY daily 1993-2026 (yfinance, adjusted prices, real volume), 0.05% per side. Pass: t >= 3 on R per trade (R = 2 ATR at entry)
  AND the average beats the 95th percentile of 300 random long entries (same count, same 2 ATR stop and trail). Also CAGR / worst
  drop vs holding SPY. XLK the same as a check.
- 11 markets D1 (MT5 tick volume), both directions (short = mirror: tide down, FI2 above 0 turning down, sell stop under the low),
  XM costs, coin baseline, B1.summarize.

## Part B - Elder Force Index pullback, 4h trend / 1h entry (SeW6cWJ_m4A Trading Tact, USDJPY H1, 10 years)
Trend: the 20 EMA on completed 4h bars has risen 5 bars in a row (fallen 5 in a row for shorts). Entry: FI5 (5-period EMA of the
H1 Force Index, tick volume) below 0 (above 0 for shorts), not on Monday -> buy stop at the previous H1 bar's high, valid the next
bar. Stop: lowest low of the last 10 H1 bars (highest high for shorts). Exit: the 4h 20 EMA turns down (up) on a completed 4h bar
-> out at the next open; anything open at the last H1 bar of Friday is closed. USDJPY H1 (video) + 11 markets H1, coin baseline.

## Part C - COT rules (RWNf7VSJndY, UQKtdkwYJYA, Sk5ymMnx38Q) - only if the user approves the CFTC download
Data: CFTC futures-only Commitments of Traders (disaggregated 2006+ for managed money / commercials; legacy 1986+ for
non-commercials), report date = Tuesday, released Friday -> a signal is usable from that Friday's close. Prices: daily
continuous futures from yfinance (roll gaps accepted), costs 0.05% per side; our XM markets (GOLD, US500, oil, EURUSD, ...) where
they map. Weekly returns Friday close to Friday close.
- C1 managed-money change trend-follow (Just The Data, 18 commodities): each Friday long if net managed money (long - short)
  rose vs the prior report, short if it fell, only when the correlation between the commodity's weekly price
  and the net managed-money position (levels) over the last 26 weeks is >= 0.5 (13 and 52 weeks as checks; window not spoken). Hold one week. The 18 most active commodity
  futures with disaggregated data and yfinance prices; pass = t >= 3 on weekly trade returns pooled, most markets positive,
  both halves, and beats a coin-flip direction on the same weeks.
- C2 speculator crowding fade (Ground Truth / Jason Shapiro): legacy non-commercial net, ranked against the previous 156 weeks;
  bottom 10% = crowded short -> buy at Friday close, top 10% = crowded long -> sell; hold 4 weeks. S&P 500, gold, crude,
  euro, 10-year note (the video's five) + other legacy markets we can price. Pass = long-after-crowded-short minus
  short-after-crowded-long beats zero with t >= 3 AND beats the 95th percentile of 300 random week sets of the same size.
- C3 net z-score (Just The Data, copper): z of commercial net and z of managed-money net over a 156-week rolling window
  (window not spoken; 52 as a check), net Z = commercial z - managed-money z. Long when 0 <= net Z <= 2, held 30 days (and 45);
  long for 14 days (and 7) when net Z < -3. Copper (video) + the same rule on all C1 commodities; pass as C2 vs random weeks.

## Amendment before running Part C (after the download, no results seen)
- C1 market list: ranking by open interest would drop platinum, which the video shows as one of its 18 -> use all 20 big
  disaggregated commodities (gold, silver, copper, platinum, palladium, WTI, natural gas, ULSD, RBOB, corn, soybeans, SRW wheat,
  soybean oil, soybean meal, coffee, sugar, cocoa, cotton, live cattle, lean hogs). Commercials = producer/merchant/processor/user.
- Overlap: C1 trades from the same week across markets are averaged into one weekly number before the t-test. C2 / C3 count a
  market's next trade only after the previous hold ends (no overlapping holds), so t is not inflated.
- Price caveat: yfinance continuous futures include roll jumps (contango markets drift down); the coin / random-week baselines
  on the same markets absorb most of it.
