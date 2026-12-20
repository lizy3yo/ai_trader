@echo off
REM ============================================================
REM  RISK-TAKER - 5 bots at 5% of the whole account per trade (DEMO ONLY)
REM    1 Bitcoin trend   2 Ethereum trend   3 + 4 add to winners   5 Gold trend
REM  Plan + results: results\ROUND110_PLAN.md
REM
REM  All five can be open at once: about 25% of the account at risk together.
REM  Expect a fall of about half the account at some point.
REM
REM  FIRST close the normal Gold trend, BTC and ETH windows (income system bots 1, 4, 5 or
REM  run_crypto_keltner.bat). Running both versions doubles the same bet.
REM  MetaTrader 5 must be open on the DEMO account with algorithmic trading allowed.
REM  To stop: Ctrl+C in each window. Open positions keep their stops on the server.
REM ============================================================

cd /d "%~dp0"
echo RISK-TAKER: 5%% of the account per trade, DEMO account only.
echo Close the normal Gold trend, BTC and ETH bot windows first.
echo Press Ctrl+C to cancel, or any key to start.
pause

start "RISK 1 Bitcoin trend" cmd /k python main.py live --config config_risk_btc.yaml
timeout /t 3 /nobreak >nul
start "RISK 2 Ethereum trend" cmd /k python main.py live --config config_risk_eth.yaml
timeout /t 3 /nobreak >nul
start "RISK 3 Bitcoin add-to-winner" cmd /k python main.py live --config config_risk_btc_add.yaml
timeout /t 3 /nobreak >nul
start "RISK 4 Ethereum add-to-winner" cmd /k python main.py live --config config_risk_eth_add.yaml
timeout /t 3 /nobreak >nul
start "RISK 5 Gold trend" cmd /k python main.py live --config config_risk_gold.yaml
