@echo off
REM ============================================================
REM  Crypto Keltner breakout - DEMO FORWARD TEST (YouTube hunt find, 2026-11-26)
REM    ETHUSD 4h  (config_eth_keltner.yaml, magic 620071)  - fits the $500 allocation
REM    BTCUSD 4h  (config_btc_keltner.yaml, magic 620072)  - min lot risks ~$40 at the
REM               3-ATR stop vs $10 wanted, so it will log "skipping trade" until the
REM               allocation is raised to ~$1,400+ (allocated in the config)
REM  Rule: buy when a 4h close crosses above EMA24 + 2xATR24; exit after a close below
REM  EMA24; backup stop 3xATR on the broker. Longs only. See results/yt_hunt/FINAL_REPORT.md
REM
REM  BEFORE RUNNING: MetaTrader 5 open and logged in to the DEMO account, and
REM  Tools > Options > Expert Advisors > "Allow algorithmic trading".
REM  Check first (no orders):  python tools\keltner_signal_check.py
REM  To stop: Ctrl+C in each window. Open positions keep their stop on the server.
REM ============================================================

cd /d "%~dp0"

start "Crypto Keltner - ETHUSD (H4)" cmd /k python main.py live --config config_eth_keltner.yaml
timeout /t 3 /nobreak >nul

start "Crypto Keltner - BTCUSD (H4)" cmd /k python main.py live --config config_btc_keltner.yaml

echo.
echo Two windows opened. Check progress with:
echo    python main.py report --config config_eth_keltner.yaml
echo    python main.py status --config config_eth_keltner.yaml
echo.
pause
