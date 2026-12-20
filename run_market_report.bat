@echo off
REM  MARKET REPORT - read-only. Watches 10 markets every 10 seconds and opens the report in your browser.
REM  It never places an order, so it is safe next to any bot. MetaTrader 5 must be open and logged in.
cd /d "%~dp0"
python tools\market_analyst.py --open
pause
