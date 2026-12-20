@echo off
REM ============================================================
REM  ANALYST - 2 demo bots that re-check Bitcoin and Ethereum every 4 hours, plus the market report
REM  Each bot asks 10 trend questions: buys when all 10 say up, sells when no more than half do.
REM  2%% of the whole account per trade. Plan + results: results\ROUND112_PLAN.md
REM
REM  Do not run with run_risk_taker.bat, run_bold.bat, run_income_system.bat or run_crypto_keltner.bat:
REM  they buy the same Bitcoin and Ethereum trends, so the bets add up.
REM  MetaTrader 5 must be open on the DEMO account with algorithmic trading allowed.
REM  To stop: Ctrl+C in each window. Open positions keep their stops on the server.
REM ============================================================

cd /d "%~dp0"
echo ANALYST: 2 crypto bots, 2%% of the account per trade, DEMO account only.
echo Close the other Bitcoin and Ethereum bot windows first.
echo Press Ctrl+C to cancel, or any key to start.
pause

start "Market report (read-only)" cmd /k python tools\market_analyst.py --open
timeout /t 3 /nobreak >nul
start "ANALYST 1 Bitcoin" cmd /k python main.py live --config config_analyst_btc.yaml
timeout /t 3 /nobreak >nul
start "ANALYST 2 Ethereum" cmd /k python main.py live --config config_analyst_eth.yaml
