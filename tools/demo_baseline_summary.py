import sys, pandas as pd, numpy as np
S = sys.argv[1]
bots = [("Gold trend", "config"), ("S&P dip-buyer", "config_us500_rsi2"), ("Japan 225", "config_jp225_pullback"),
        ("BTC Keltner", "config_btc_keltner"), ("ETH Keltner", "config_eth_keltner"),
        ("US100 breakout", "config_nq_vbo"), ("US500 breakout", "config_spx_vbo")]
P = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2027-01-01")}
allm = []
print(f"{'bot':16} {'trades':>6} {'win%':>5} {'$/trade':>8} {'risk$':>6} " + " ".join(f"{k+' $/mo':>13}" for k in P) + f" {'worst mo':>9}")
for name, c in bots:
    try:
        t = pd.read_csv(f"{S}/{c}.csv", parse_dates=["close_time"])
    except Exception as e:
        print(name, "no csv", e); continue
    t = t[(t["mode"] == "backtest") & (t["close_time"] >= "2017-01-01")]
    t["usd"] = t.pnl / t.risk_amount * 33.0
    if t.empty:
        print(f"{name:16} no trades 2017+"); continue
    m = t.groupby(t["close_time"].dt.to_period("M"))["usd"].sum()
    allm.append(m.rename(name))
    cells = []
    for k, (a, b) in P.items():
        tt = t[(t.close_time >= a) & (t.close_time < b)]
        months = len(pd.period_range(max(pd.Timestamp(a), t.close_time.min()).to_period("M"),
                                     min(pd.Timestamp(b) - pd.Timedelta(days=1), pd.Timestamp("2026-11-30")).to_period("M"), freq="M"))
        cells.append(f"{(tt.pnl/tt.risk_amount*33).sum() / max(months, 1):>13.2f}")
    print(f"{name:16} {len(t):>6} {100 * (t.usd > 0).mean():>5.1f} {(t.pnl/t.risk_amount*33).mean():>8.2f} {t.risk_amount.mean():>6.2f} "
          + " ".join(cells) + f" {m.min():>9.2f}")
df = pd.concat(allm, axis=1).fillna(0.0)
idx = pd.period_range("2017-01", "2026-11", freq="M")
df = df.reindex(idx, fill_value=0.0)
tot = df.sum(axis=1)
print("\nALL TOGETHER (each bot $33 risk a trade, fixed size, no compounding)")
for k, (a, b) in P.items():
    s = tot[(tot.index >= pd.Period(a[:7], "M")) & (tot.index < pd.Period(b[:7], "M"))]
    print(f"  {k}: ${s.mean():.2f}/month, {100 * (s > 0).mean():.0f}% months up, worst month ${s.min():.2f}, best ${s.max():.2f}")
eq = tot.cumsum()
dd = (eq - eq.cummax()).min()
print(f"  2017-26: ${tot.mean():.2f}/month, total ${tot.sum():.0f}, worst drop ${dd:.0f}")
print("\nBY YEAR ($)")
print(df.groupby(df.index.year).sum().round(0).assign(TOTAL=lambda x: x.sum(axis=1)).to_string())
print("\nLAST 12 MONTHS ($)")
print(df.tail(12).round(0).assign(TOTAL=lambda x: x.sum(axis=1)).to_string())
