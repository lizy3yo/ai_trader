# Hunt batch 31 plan (2026-11-27), written before testing - new rules from search round 7 (screen files s063-s065)

Search round 7: 97 new terms (`queries7.txt`), registry 38,298 -> 46,042. Title screen: 426 promising (273 set aside by title as
tested families / tutorials / untestable), 46 more set aside by eye (podcasts, options, Indian stocks, betting, paid EAs),
107 transcribed. First 80 screened: 3 new rule families (4 videos). The rest are screened later (amendment if any are new).

## Part A - January barometer (Y8pFmOMluTs DataOverDrama, 1950-2025)
After a down January (S&P January return < 0), hold T-bills (^IRX) from February to December; otherwise stay invested all year.
Always invested in January. Data: ^GSPC 1928-2026 (cash 0 before 1960) and SPY total return 1993-2026; 0.05% per switch.
Pass: Feb-Dec S&P return after up Januaries beats Feb-Dec after down Januaries with Welch t >= 3 (one value per year), the gap
is positive in both halves (1928-76, 1977-2026), and the strategy Sharpe >= buy and hold. Also CAGR / worst drop.

## Part B - First-half filter (_rXJFL5S20Y Unger Academy, Dow 1920+)
Buy at the first July bar only if January-June was positive; exit at the first bar of the next year; otherwise cash (T-bills).
Data: ^GSPC 1928-2026 (the video's Dow is only on yfinance from 1992; ^DJI 1992-2026 as a check) and SPY 1993-2026.
Pass: July-December return after a positive first half beats July-December after a negative one, Welch t >= 3, gap positive
in both halves, and the rule's average trade beats holding July-December every year (Welch t >= 2).

## Part C - Last-half-hour momentum, Nasdaq (y9vzAlgmFvA Backtest Verdict; yPd1oT23OHI same idea)
At 15:30 New York: if the move from yesterday's 16:00 close to the 15:30 price is at least 0.25 x ADR(14) (average daily
high-low range), enter in that direction at 15:30; stop 0.25 ADR; no target; exit at 15:55 (M5) / 16:00 (M15, the bar
ending 16:00). US100 (video) + US500, XM costs. M15 2022-08 to 2026-11 (main), M5 2025-06+ as a check. Pass: B1.summarize
(t >= 3, beats coin by 0.02R, both markets / most, both halves).
