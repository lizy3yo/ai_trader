"""ROUND 22 extras (pre-registered):
 1 "How To Know When To Buy/Sell Crypto": Bitcoin power-law corridor. log10(price) regressed on
   log10(days since 2009-01-03) using ONLY data up to each day (expanding fit, from 2015).
   Buy when the residual is in the bottom 10% of all past residuals; sell when it is in the top
   10%. Compared with buy-and-hold. (MVRV Z-score and Cycle Master need on-chain data we do not
   have.) BTCUSD daily, XM (2013 ->), no costs (a handful of trades).
 2 "How To Grow a Small Trading Account": Monte Carlo of its simulator (start $100, 500 trades)
   for the video's 60% win / 2:1 edge and for OUR proven edge (S&P dip-buyer: 73% wins,
   +0.084R/trade over 292 trades; modelled as +0.53R wins / -1.11R losses, which matches both).
   Risk per trade 2%, 5%, 10%, 20%, 50%. Median final balance, median and worst max drawdown,
   chance of losing 50%+.

  python tools/video_r22_extra.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
L = []

# ------------------------------------------------------------------ 1 power law
d = pd.read_csv(ROOT / "data/btcusd_d1.csv", parse_dates=["time"]).set_index("time").close
days = (d.index - pd.Timestamp("2009-01-03")).days.to_numpy()
x, y = np.log10(days), np.log10(d.to_numpy())
pos, cash, units, trades, res_hist = 0, 1.0, 0.0, [], []
start = d.index.searchsorted(pd.Timestamp("2015-01-01"))
for i in range(start, len(d)):
    b, a = np.polyfit(x[:i + 1], y[:i + 1], 1)
    res = y[:i + 1] - (a + b * x[:i + 1])
    q10, q90 = np.quantile(res, 0.10), np.quantile(res, 0.90)
    r = res[-1]
    if pos == 0 and r <= q10:
        units, cash, pos = cash / d.iloc[i], 0.0, 1
        trades.append(("BUY", d.index[i], d.iloc[i]))
    elif pos == 1 and r >= q90:
        cash, units, pos = units * d.iloc[i], 0.0, 0
        trades.append(("SELL", d.index[i], d.iloc[i]))
final = cash + units * d.iloc[-1]
L.append("BITCOIN POWER-LAW CORRIDOR (expanding fit, buy bottom 10% / sell top 10% of residuals)")
for tr in trades:
    L.append(f"  {tr[0]:<4} {tr[1]:%Y-%m-%d} at ${tr[2]:,.0f}")
L.append(f"  $1 from {d.index[start]:%Y-%m} -> ${final:,.2f} (still {'IN' if pos else 'OUT'})"
         f" | buy-and-hold $1 -> ${d.iloc[-1] / d.iloc[start]:,.2f}")
L.append(f"  -> {sum(1 for t in trades if t[0] == 'BUY')} buys in ~12 years: far too few to call it proven.\n")

# ------------------------------------------------------------------ 2 Monte Carlo
rng = np.random.default_rng(7)
L.append("RISK MONTE CARLO (start $100, 500 trades, 5,000 runs)")
for lab, p, win, loss in (("video edge 60% win, 2:1", 0.60, 2.0, -1.0),
                          ("OUR S&P edge 73% win, +0.084R", 0.73, 0.53, -1.11)):
    L.append(f"  {lab}:")
    for risk in (0.02, 0.05, 0.10, 0.20, 0.50):
        w = rng.random((5000, 500)) < p
        r = np.where(w, win, loss) * risk
        eq = 100 * np.cumprod(1 + np.maximum(r, -1.0), axis=1)
        peak = np.maximum.accumulate(np.c_[np.full(5000, 100.0), eq], axis=1)[:, 1:]
        dd = (1 - eq / peak).max(axis=1)
        L.append(f"    risk {risk*100:>4.0f}%: median final ${np.median(eq[:, -1]):>14,.0f} | max drawdown median"
                 f" {100*np.median(dd):3.0f}%, worst {100*dd.max():3.0f}% | chance of a 50%+ drop {100*(dd >= 0.5).mean():3.0f}%")
txt = "\n".join(L)
print(txt)
(ROOT / "results/video_r22").mkdir(parents=True, exist_ok=True)
(ROOT / "results/video_r22/extra.txt").write_text(txt, encoding="utf-8")
