@echo off
REM ============================================================
REM  $20-A-DAY SET - 10 bots at 3.5% of the whole account per trade (DEMO ONLY)
REM    1 Gold trend        2 Gold playbook     3 Bitcoin trend    4 Ethereum trend
REM    5 Bitcoin add-on    6 Ethereum add-on   7 US100 breakout   8 US500 breakout
REM    9 US500 dip-buyer  10 Japan 225 pullback
REM  Plan + results: results\ROUND114_PLAN.md
REM
REM  $20 a day is a backtest AVERAGE, not a daily wage. Expect deep falls along the way.
REM  FIRST close every other bot window (income system, Keltner, risk-taker, bold, analyst,
REM  gold playbook). Running two versions doubles the same bet.
REM  MetaTrader 5 must be open on the DEMO account with algorithmic trading allowed.
REM  To stop: Ctrl+C in each window. Open positions keep their stops on the server.
REM ============================================================

cd /d "%~dp0"
echo 20 DOLLARS A DAY SET: ten bots, 3.5%% of the account per trade, DEMO account only.
echo Close every other bot window first.
echo Press Ctrl+C to cancel, or any key to start.
pause

start "DAY20 1 Gold trend" cmd /k python main.py live --config config_day20_gold_trend.yaml
timeout /t 3 /nobreak >nul
start "DAY20 2 Gold playbook" cmd /k python main.py live --config config_day20_gold_playbook.yaml
timeout /t 3 /nobreak >nul
start "DAY20 3 Bitcoin trend" cmd /k python main.py live --config config_day20_btc.yaml
timeout /t 3 /nobreak >nul
start "DAY20 4 Ethereum trend" cmd /k python main.py live --config config_day20_eth.yaml
timeout /t 3 /nobreak >nul
start "DAY20 5 Bitcoin add-on" cmd /k python main.py live --config config_day20_btc_add.yaml
timeout /t 3 /nobreak >nul
start "DAY20 6 Ethereum add-on" cmd /k python main.py live --config config_day20_eth_add.yaml
timeout /t 3 /nobreak >nul
start "DAY20 7 US100 breakout" cmd /k python main.py live --config config_day20_us100.yaml
timeout /t 3 /nobreak >nul
start "DAY20 8 US500 breakout" cmd /k python main.py live --config config_day20_us500.yaml
timeout /t 3 /nobreak >nul
start "DAY20 9 US500 dip-buyer" cmd /k python main.py live --config config_day20_us500_dip.yaml
timeout /t 3 /nobreak >nul
start "DAY20 10 Japan 225 pullback" cmd /k python main.py live --config config_day20_jp225.yaml
