"""The Bitcoin 1h 50-line bot beside the Breakout team's Bitcoin bot: open together, same or opposite side, money at 2% of $1,650. Uses the bots' own code. python results/round153/overlap.py"""
import sys; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1] / "tools"), str(H)]; import numpy as np, pandas as pd, line_check as L, btc as X
a = L.bot(); b = pd.read_csv(H.parents[1] / "data/backtests/config_team_btc.csv")
for z in (a, b): z["t0"], z["t1"], z["u"] = pd.to_datetime(z.open_time), pd.to_datetime(z.close_time), 33 * z.pnl / z.risk_amount
b = b[(b.t1 >= a.t0.min())]; s = d = 0; n2 = 0
for r in a.itertuples():
    o = b[(b.t0 < r.t1) & (b.t1 > r.t0)]
    if len(o): n2 += 1; s += r.direction == "LONG"; d += r.direction != "LONG"
M = lambda z: z.groupby(z.t1.dt.to_period("M")).u.sum().reindex(pd.period_range(a.t0.min(), "2026-11", freq="M"), fill_value=0)  # noqa: E731
c = pd.concat([a, b]).sort_values("t1"); m = len(M(a)); print(f"since {a.t0.min():%Y-%m}: new bot {len(a)} trades, {n2} of them while Breakout Bitcoin was open: {s} also a buy, {d} the opposite side")
for k, z in (("new bot", a), ("breakout bitcoin", b), ("both", c)): print(f"{k:17s} {len(z):4d} trades ${z.u.sum():7,.0f}, ${z.u.sum() / m:5.0f} a month, drop ${X.dd(z.u.to_numpy()):5,.0f}")
print("monthly correlation", round(M(a).corr(M(b)), 2), "| middle hours held", round(((a.t1 - a.t0).dt.total_seconds() / 3600).median(), 1))
