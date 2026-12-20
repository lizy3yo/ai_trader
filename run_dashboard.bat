@echo off
REM ============================================================
REM  TRADING DESK - local dashboard: accounts, bot control, backtests, results
REM  Opens http://127.0.0.1:8765 in your browser. Local only (not reachable from other computers).
REM
REM  BEFORE: MetaTrader 5 open and logged in, "Algo Trading" switched on.
REM  Bots you start from the dashboard keep running if you close this window;
REM  stop them from the dashboard (Stop / Stop all).
REM ============================================================
cd /d "%~dp0"
start "" http://127.0.0.1:8765
python -m dashboard.app
pause
