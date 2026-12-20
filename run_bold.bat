@echo off
REM ============================================================
REM  BOLD - 6 crypto bots that take riskier trades (DEMO ONLY)
REM  Buys strength with a tight stop, jumps back in after a stop-out, no profit target.
REM    Bitcoin and Ethereum, each: momentum push / 20-day breakout / spike chase (H4)
REM  2% of the whole account per trade; all six can be open at once (about 12% at risk).
REM  Loses about 3 of 4 trades. Half the account can go in a normal year.
REM  Plan + results: results\ROUND111_PLAN.md
REM
REM  Do not run with run_risk_taker.bat, run_income_system.bat or run_crypto_keltner.bat:
REM  they buy the same Bitcoin and Ethereum trends, so the bets add up.
REM  MetaTrader 5 must be open on the DEMO account with algorithmic trading allowed.
REM  To stop: Ctrl+C in each window. Open positions keep their stops on the server.
REM ============================================================

cd /d "%~dp0"
echo BOLD: 6 crypto bots, 2%% of the account per trade, DEMO account only.
echo Close the other Bitcoin and Ethereum bot windows first.
echo Press Ctrl+C to cancel, or any key to start.
pause

start "BOLD 1 Bitcoin momentum push" cmd /k python main.py live --config config_bold_btc_kelt.yaml
timeout /t 3 /nobreak >nul
start "BOLD 2 Bitcoin 20-day breakout" cmd /k python main.py live --config config_bold_btc_brk.yaml
timeout /t 3 /nobreak >nul
start "BOLD 3 Bitcoin spike chase" cmd /k python main.py live --config config_bold_btc_spike.yaml
timeout /t 3 /nobreak >nul
start "BOLD 4 Ethereum momentum push" cmd /k python main.py live --config config_bold_eth_kelt.yaml
timeout /t 3 /nobreak >nul
start "BOLD 5 Ethereum 20-day breakout" cmd /k python main.py live --config config_bold_eth_brk.yaml
timeout /t 3 /nobreak >nul
start "BOLD 6 Ethereum spike chase" cmd /k python main.py live --config config_bold_eth_spike.yaml
