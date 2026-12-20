@echo off
REM ============================================================
REM  Nasdaq lead - FAILED THE 2016-2026 TEST (-0.06 to -0.58R per trade) - DEMO OBSERVATION ONLY (not proven; see results/NASDAQ_LEAD_CHECK.md)
REM    US100Cash 1-minute  (config_nq_lead.yaml, magic 620073), $500 allocation, 2% risk
REM  Rule: 1h + 15m structure agree, touch of a fresh 15m swing zone, 1m sweep + close back;
REM  only with the 1h EMA200 side; stop 1.5 x ATR(15m), target 1.5R, flat 16:00 New York.
REM  Expect about 2-4 trades a day. Keep it only if after ~60 trading days the average is
REM  above +0.05R per trade (python main.py report --config config_nq_lead.yaml).
REM
REM  BEFORE RUNNING: MetaTrader 5 open and logged in to the DEMO account, US100Cash in Market
REM  Watch, and Tools > Options > Expert Advisors > "Allow algorithmic trading".
REM  To stop: Ctrl+C in the window. An open position keeps its stop and target on the server.
REM ============================================================

cd /d "%~dp0"

start "Nasdaq lead - US100Cash (M1) DEMO" cmd /k python main.py live --config config_nq_lead.yaml

echo.
echo One window opened. Check progress with:
echo    python main.py report --config config_nq_lead.yaml
echo    python main.py status --config config_nq_lead.yaml
echo.
pause
