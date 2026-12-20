# Lot-size check: 2% risk (updated by `tools/lot_check.py`)

A trade is **skipped** when the broker's smallest position would lose more than 1.5 x the intended risk. At 2% of $1,650 the intended risk is $33, so anything above $50 is skipped.

## 1. Live bot configs

| Bot | Market | Smallest position risks about | At 2% of $1,650 | Account needed |
|---|---|---|---|---|
| config.yaml (trend_donchian, H1) | GOLD | $49 | ✅ Trades | $1,617+ |
| config_btc_keltner.yaml (lt_keltner, H4) | BTCUSD | $25 | ✅ Trades | $841+ |
| config_eth_keltner.yaml (lt_keltner, H4) | ETHUSD | $2.06 | ✅ Trades | $69+ |
| config_fast.yaml (fast_channel, M30) | GOLD | $44 | ✅ Trades | $1,458+ |
| config_jp225_pullback.yaml (lt_pullback, D1) | JP225Cash | $2.97 | ✅ Trades | $99+ |
| config_nq_lead.yaml (nq_lead, M1) | US100Cash | $1.95 | ✅ Trades | $65+ |
| config_nq_lead_research_a.yaml (nq_lead, M1) | US100Cash | $1.95 | ✅ Trades | $65+ |
| config_nq_lead_research_b.yaml (nq_lead, M1) | US100Cash | $1.95 | ✅ Trades | $65+ |
| config_nq_lead_research_c.yaml (nq_lead, M1) | US100Cash | $1.95 | ✅ Trades | $65+ |
| config_nq_vbo.yaml (nq_vbo, M1) | US100Cash | $1.95 | ✅ Trades | $65+ |
| config_nq_vbo_research.yaml (nq_vbo, M1) | US100Cash | $1.95 | ✅ Trades | $65+ |
| config_orb.yaml (ses_orb, M15) | GOLD | $19 | ✅ Trades | $632+ |
| config_rsi2.yaml (mr_rsi2, M30) | GOLD | $31 | ✅ Trades | $1,041+ |
| config_spx_vbo.yaml (nq_vbo, M1) | US500Cash | $0.80 | ✅ Trades | $27+ |
| config_spx_vbo_research.yaml (nq_vbo, M1) | US500Cash | $0.80 | ✅ Trades | $27+ |
| config_us500_rsi2.yaml (lm_meanrev, D1) | US500Cash | $25 | ✅ Trades | $828+ |

## 2. Minimum account to trade at 2% risk

Rows = market, columns = timeframe x stop size (ATR multiples).

| Market | M5 1.5xATR | M5 2xATR | M5 3xATR | M15 1.5xATR | M15 2xATR | M15 3xATR | H1 1.5xATR | H1 2xATR | H1 3xATR | H4 1.5xATR | H4 2xATR | H4 3xATR | D1 1.5xATR | D1 2xATR | D1 3xATR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | $12 | $16 | $24 | $31 | $42 | $63 | $61 | $82 | $122 | $117 | $156 | $234 | $292 | $389 | $584 |
| GBPUSD | $14 | $19 | $28 | $28 | $38 | $56 | $67 | $90 | $135 | $140 | $187 | $281 | $391 | $521 | $781 |
| USDJPY | $13 | $18 | $27 | $24 | $32 | $47 | $58 | $77 | $116 | $132 | $176 | $265 | $322 | $429 | $643 |
| USDCHF | $15 | $20 | $30 | $28 | $38 | $57 | $71 | $94 | $141 | $134 | $179 | $268 | $323 | $431 | $647 |
| USDCAD | $11 | $14 | $22 | $17 | $23 | $34 | $42 | $55 | $83 | $85 | $113 | $170 | $203 | $270 | $405 |
| AUDUSD | $11 | $15 | $22 | $23 | $30 | $45 | $50 | $66 | $99 | $92 | $122 | $183 | $244 | $326 | $488 |
| NZDUSD | $11 | $15 | $23 | $21 | $28 | $41 | $45 | $60 | $90 | $90 | $120 | $181 | $237 | $316 | $473 |
| GOLD | $228 | $304 | $456 | $474 | $632 | $947 | $809 | $1,078 | $1,617 | $1,583 | $2,111 | $3,167 | $5,050 | $6,733 | $10,100 |
| BTCUSD | $14 | $18 | $27 | $48 | $63 | $95 | $206 | $274 | $411 | $420 | $560 | $841 | $1,084 | $1,445 | $2,167 |
| US500Cash | $40 | $53 | $80 | $65 | $87 | $131 | $98 | $131 | $197 | $155 | $207 | $310 | $414 | $552 | $828 |

## 3. Does it trade? (2% risk, stop = 2 x ATR)

| Market | TF | Smallest position risks | $300 | $500 | $1,000 | $2,500 | $5,000 | $10,000 | $25,000 |
|---|---|---|---|---|---|---|---|---|---|
| EURUSD | M5 | $0.47 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| EURUSD | M15 | $1.25 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| EURUSD | H1 | $2.45 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| EURUSD | H4 | $4.68 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| EURUSD | D1 | $12 | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GBPUSD | M5 | $0.56 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GBPUSD | M15 | $1.13 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GBPUSD | H1 | $2.69 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GBPUSD | H4 | $5.61 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GBPUSD | D1 | $16 | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDJPY | M5 | $0.53 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDJPY | M15 | $0.95 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDJPY | H1 | $2.32 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDJPY | H4 | $5.29 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDJPY | D1 | $13 | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCHF | M5 | $0.59 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCHF | M15 | $1.14 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCHF | H1 | $2.83 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCHF | H4 | $5.36 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCHF | D1 | $13 | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCAD | M5 | $0.43 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCAD | M15 | $0.69 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCAD | H1 | $1.66 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCAD | H4 | $3.39 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| USDCAD | D1 | $8.11 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| AUDUSD | M5 | $0.44 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| AUDUSD | M15 | $0.90 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| AUDUSD | H1 | $1.99 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| AUDUSD | H4 | $3.67 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| AUDUSD | D1 | $9.77 | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| NZDUSD | M5 | $0.45 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| NZDUSD | M15 | $0.83 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| NZDUSD | H1 | $1.81 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| NZDUSD | H4 | $3.61 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| NZDUSD | D1 | $9.47 | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GOLD | M5 | $9.13 | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GOLD | M15 | $19 | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GOLD | H1 | $32 | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ |
| GOLD | H4 | $63 | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ |
| GOLD | D1 | $202 | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| BTCUSD | M5 | $0.55 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| BTCUSD | M15 | $1.90 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| BTCUSD | H1 | $8.22 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| BTCUSD | H4 | $17 | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| BTCUSD | D1 | $43 | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ |
| US500Cash | M5 | $1.60 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| US500Cash | M15 | $2.61 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| US500Cash | H1 | $3.94 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| US500Cash | H4 | $6.21 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| US500Cash | D1 | $17 | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |

Volatility = median ATR(14) of the latest 250 bars; specs from data/<market>_econ.json. Re-run after exporting new data: `python tools/lot_check.py --risk 2 --account 500`.