@echo off
REM ============================================================
REM  BREAKOUT TEAM - 4 bots in 6 windows, 2% of the whole account per trade (DEMO ONLY)
REM    1 Breakout gold    2 Breakout Bitcoin   3 Breakout Ethereum
REM    4 US100 breakout   5 US500 breakout     6 S&P 500 dip-buyer
REM  Plan + results: results\ROUND131_PLAN.md
REM
REM  FIRST close every other bot window (income system, Keltner, $20-a-day, risk-taker, bold,
REM  analyst, gold playbook). Running two versions doubles the same bet.
REM  MetaTrader 5 must be open on the DEMO account with algorithmic trading allowed.
REM  To stop: Ctrl+C in each window. Open positions keep their stops on the server.
REM ============================================================

cd /d "%~dp0"
echo BREAKOUT TEAM: 4 bots in 6 windows, 2%% of the account per trade, DEMO account only.
echo Close every other bot window first, and open MetaTrader 5 on the demo account.
echo Press Ctrl+C to cancel, or any key to start.
pause

start "TEAM 1 Breakout gold" cmd /k python main.py live --config config_team_gold.yaml
timeout /t 3 /nobreak >nul
start "TEAM 2 Breakout Bitcoin" cmd /k python main.py live --config config_team_btc.yaml
timeout /t 3 /nobreak >nul
start "TEAM 3 Breakout Ethereum" cmd /k python main.py live --config config_team_eth.yaml
timeout /t 3 /nobreak >nul
start "TEAM 4 US100 breakout" cmd /k python main.py live --config config_team_us100.yaml
timeout /t 3 /nobreak >nul
start "TEAM 5 US500 breakout" cmd /k python main.py live --config config_team_us500.yaml
timeout /t 3 /nobreak >nul
start "TEAM 6 S&P 500 dip-buyer" cmd /k python main.py live --config config_team_us500_dip.yaml
