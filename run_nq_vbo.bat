@echo off
REM ============================================================
REM  Nasdaq volatility breakout - DEMO FORWARD TEST (2 months before any real money)
REM    US100Cash 1-minute  (config_nq_vbo.yaml, magic 620074), $500 allocation, 2% risk
REM    US500Cash 1-minute  (config_spx_vbo.yaml, magic 620075), same rule; weaker (bot backtest +0.07R, t 2.5)
REM  Rule: buy at 09:30 NY open + 0.5 x yesterday's range, sell at open - 0.5 x range (first touch,
REM  one trade a day); stop at the 09:30 open; flat at 15:55 NY. About 16 trades a month.
REM  Backtest 2017-2026 (XM 1-min + spreads): +0.11R per trade, luck score 3.4, 9 of 10 years up.
REM  Keep it if after ~2 months the average is above +0.03R per trade:
REM     python main.py report --config config_nq_vbo.yaml
REM
REM  BEFORE RUNNING: MetaTrader 5 open on the DEMO account, US100Cash in Market Watch,
REM  Tools > Options > Expert Advisors > "Allow algorithmic trading".
REM  To stop: Ctrl+C in the window. An open position keeps its stop on the server.
REM ============================================================

cd /d "%~dp0"

start "Nasdaq volatility breakout - US100Cash (M1) DEMO" cmd /k python main.py live --config config_nq_vbo.yaml
timeout /t 3 /nobreak >nul
start "S&P 500 volatility breakout - US500Cash (M1) DEMO" cmd /k python main.py live --config config_spx_vbo.yaml

echo.
echo Two windows opened (US100 + US500). Check progress with:
echo    python main.py report --config config_nq_vbo.yaml
echo    python main.py status --config config_nq_vbo.yaml
echo.
pause
