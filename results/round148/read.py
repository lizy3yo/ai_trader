"""Round 148: every version by period, with and without the 4h trend; check against November; month tables. python results/round148/read.py"""
import json, pickle
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; SY = ("US100Cash", "US500Cash", "US30Cash", "GOLD", "BTCUSD", "EURUSD"); A = {s: pickle.load(open(H / f"{s}.pkl", "rb")) for s in SY}; rows, B = [], {}
for s in SY:
    res, n, a, z = A[s]; mon = pd.period_range(a, z, freq="M")
    for k, t in res.items():
        if k[1] == "coin": continue
        for f in (0, 1):
            u = t[t.trend] if f else t; x = 750 * u.R.to_numpy(); ny = pd.DatetimeIndex(u.ny); o = np.r_[0, x.cumsum()]; dd = (np.maximum.accumulate(o) - o).max(); p = np.searchsorted([2017, 2023, 2025], ny.year, "right"); P = np.bincount(p, x, 4); y = pd.Series(x).groupby(ny.year).sum()
            rows.append(dict(sym=s, rule=k[0], rr=k[1], trend=f, n=len(u), win=100 * (x > 0).mean(), avg=x.mean(), total=x.sum(), drop=dd, per=100 * x.sum() / len(mon) / dd, P=P.round().astype(int).tolist(), up=f"{(y > 0).sum()}/{len(y)}", t=x.mean() / x.std() * len(x) ** .5, nocost=750 * (u.R + u.cost_R).mean(), coin=750 * res[k[0], "coin"])); B[s, k[0], k[1], f] = u
T = pd.DataFrame(rows); T.to_pickle(H / "table.pkl"); pd.set_option("display.width", 260); f = {c: "{:,.0f}".format for c in ("win", "avg", "total", "drop", "nocost", "coin")} | {"per": "{:.1f}".format, "t": "{:.1f}".format}
print(len(T), "versions, make money", (T.total > 0).sum(), "| in every period", sum(min(p) > 0 for p in T.P), "| 5 per $100 of drop", (T.per >= 5).sum(), "| without spread make money (about)", (T.nocost > 0).sum())
print("-- the video: FVG15 2R"); print(T[(T.rule == "FVG15") & (T.rr == 2)].to_string(index=False, formatters=f)); print("-- best 10"); print(T.sort_values("t", ascending=False).head(10).to_string(index=False, formatters=f)); print("-- gold"); print(T[(T.sym == "GOLD")].to_string(index=False, formatters=f))
w = A["US100Cash"][0]["FVG15", 2]; w = w[(w.ny >= "2025-06-10") & (w.ny < "2026-11-07")]; old = pd.read_csv(H.parent / "first_candle_exact/FVG15_trades.csv"); old = old[old.market == "US100Cash"].assign(d=lambda q: pd.to_datetime(q.day).dt.date); j = w.assign(d=pd.to_datetime(w.day).dt.date).merge(old, on="d", suffixes=("", "_o")); print("November US100 FVG15:", len(old), "trades", round(old.R.mean(), 3), "| now, same dates:", len(w), round(w.R.mean(), 3), "| same day in both", len(j), "same side", int((j.side == j.side_o).sum()), "same win or loss", int(((j.R > 0) == (j.R_o > 0)).sum()))
for key in (("US100Cash", "FVG15", 2, 0), ("GOLD", "FVG15", 2, 0), ("GOLD", "FVG5M1", 2, 0), ("US100Cash", "BREAK1M", 3, 1), ("US100Cash", "RETEST5", 3, 1)):
    u = B[key]; t = pd.DatetimeIndex(u.ny); g = pd.DataFrame(dict(y=t.year, m=t.month, u=750 * u.R.to_numpy())); pv = lambda fn: g.pivot_table(index="y", columns="m", values="u", aggfunc=fn).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]; c = [(x, 2015 + i, k + 1) for i, r in enumerate(M) for k, x in enumerate(r[:12]) if C[i][k]]; Y = [(r[12], 2015 + i) for i, r in enumerate(M) if C[i][12]]
    print("MONTHS", key, "best", max(c), "worst", min(c), "best yr", max(Y), "worst yr", min(Y), "neg", sum(y[0] < 0 for y in Y), "of", len(Y)); print(json.dumps([M, C], separators=(",", ":")))
