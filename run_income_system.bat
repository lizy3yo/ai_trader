@echo off
REM ============================================================
REM  INCOME SYSTEM - all 7 strategies that held up, on one account (DEMO first, 2 months)
REM  Plan + results: results\INCOME_SYSTEM_PLAN.md, results\income_system.txt
REM
REM    1 Gold trend breakout          config.yaml               (GOLD H1)      needs ~$1,650 to trade
REM    2 S&P 500 dip-buyer            config_us500_rsi2.yaml    (US500 D1)     needs ~$850
REM    3 Japan 225 pullback           config_jp225_pullback.yaml(JP225 D1)     from ~$100
REM    4 Crypto Keltner - ETH         config_eth_keltner.yaml   (ETH H4)       from ~$70
REM    5 Crypto Keltner - BTC         config_btc_keltner.yaml   (BTC H4)       needs ~$850
REM    6 US100 volatility breakout    config_nq_vbo.yaml        (US100 M1)     from ~$500
REM    7 US500 volatility breakout    config_spx_vbo.yaml       (US500 M1)     from ~$250
REM
REM  Every bot risks 2% of its "capital: allocated" per trade. Set allocated (and hard_max) in
REM  ALL SEVEN configs to your account size (e.g. 1000.0). Bots whose smallest lot is too big for
REM  that size simply log "skipping trade" until the account grows.
REM  Backtest 2017-2026 (fixed size): $500 ~ $41/month, $1,000 ~ $102/month, $2,000 ~ $230/month,
REM  every year positive; about 1 month in 3 loses; worst month about -31% of the account.
REM
REM  BEFORE RUNNING: MetaTrader 5 open on the DEMO account, all symbols in Market Watch,
REM  Tools > Options > Expert Advisors > "Allow algorithmic trading".
REM  To stop: Ctrl+C in each window. Open positions keep their stops on the server.
REM ============================================================

cd /d "%~dp0"

start "1 Gold trend (GOLD H1)" cmd /k python main.py live --config config.yaml
timeout /t 3 /nobreak >nul
start "2 S&P 500 dip-buyer (US500 D1)" cmd /k python main.py live --config config_us500_rsi2.yaml
timeout /t 3 /nobreak >nul
start "3 Japan 225 pullback (JP225 D1)" cmd /k python main.py live --config config_jp225_pullback.yaml
timeout /t 3 /nobreak >nul
start "4 Crypto Keltner ETH (H4)" cmd /k python main.py live --config config_eth_keltner.yaml
timeout /t 3 /nobreak >nul
start "5 Crypto Keltner BTC (H4)" cmd /k python main.py live --config config_btc_keltner.yaml
timeout /t 3 /nobreak >nul
start "6 US100 volatility breakout (M1)" cmd /k python main.py live --config config_nq_vbo.yaml
timeout /t 3 /nobreak >nul
start "7 US500 volatility breakout (M1)" cmd /k python main.py live --config config_spx_vbo.yaml

echo.
echo Seven windows opened. Check each with:  python main.py report --config ^<config file^>
echo.
pause
