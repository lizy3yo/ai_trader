"""Round 149: judge every version. python results/round149/read.py"""
import json, pickle; from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; SY = ("US100Cash", "US500Cash", "US30Cash", "GOLD", "BTCUSD", "EURUSD", "GBPUSD"); rows, B = [], {}
def judge(fam, s, key, u, mon):
    if len(u) < 30: return
    u = u.sort_values("t"); x = 750 * u.R.to_numpy(); ny = pd.DatetimeIndex(u.ny); o = np.r_[0, x.cumsum()]; dd = (np.maximum.accumulate(o) - o).max(); P = np.bincount(np.searchsorted([2017, 2023, 2025], ny.year, "right"), x, 4); y = pd.Series(x).groupby(ny.year).sum()
    rows.append(dict(fam=fam, sym=s, key=key, n=len(u), win=100 * (x > 0).mean(), avg=x.mean(), total=x.sum(), drop=dd, per=100 * x.sum() / mon / dd, P=P.round().astype(int).tolist(), full=bool(((P > 0) | (np.bincount(np.searchsorted([2017, 2023, 2025], ny.year, "right"), minlength=4) == 0)).all()), up=f"{(y > 0).sum()}/{len(y)}", t=x.mean() / x.std() * len(x) ** .5, nocost=750 * (u.R + u.cost).mean(), coin=750 * u.coin.mean())); B[fam, s, key] = u
for s in SY:
    T = pickle.load(open(H / f"{s}.pkl", "rb")); mon = (T.ny.max() - T.ny.min()).days / 30.44
    for k, u in T.groupby(["model", "tf", "stop", "target"]):
        fam = "TJR november" if k[0] == "TJR" else "ICT"
        for tr in (0, 1): judge(fam, s, (*k, tr), u[u.trend] if tr else u, mon)
        if fam != "ICT" and s in ("US100Cash", "US500Cash"): judge(fam, s, (*k, "smt"), u[u.smt], mon)
    T = pickle.load(open(H / f"tjr2_{s}.pkl", "rb"))
    for k, u in T.groupby(["read", "target"]):
        for tr in (0, 1): judge("TJR2" if len(k[0]) < 3 else "TJR2 all 64", s, (*k, tr), u[u.trend] if tr else u, mon)
T = pd.DataFrame(rows); T.to_pickle(H / "table.pkl"); pd.set_option("display.width", 250, "display.max_colwidth", 70); f = {c: "{:,.0f}".format for c in ("win", "avg", "total", "drop", "nocost", "coin")} | {"per": "{:.1f}".format, "t": "{:.1f}".format}; show = lambda x: print(x.drop(columns="full").to_string(index=False, formatters=f))
g = T.groupby("fam"); print(pd.DataFrame(dict(versions=g.size(), up=g.total.apply(lambda x: (x > 0).sum()), all_periods=g.full.sum(), per5=g.per.apply(lambda x: (x >= 5).sum()), works=T[T.full & (T.per >= 5) & (T.avg > T.coin)].groupby("fam").size(), avg=g.avg.mean(), coin=g.coin.mean(), nocost_up=g.nocost.apply(lambda x: (x > 0).sum()), best_t=g.t.max())).round(1).to_string())
print("-- TJR2, all markets, no extra trend, draws and 1.33R"); show(T[(T.fam == "TJR2") & T.key.map(lambda k: k[2] == 0 and k[1] in ("draws", "1.33R"))])
print("-- TJR2 best 12"); show(T[T.fam == "TJR2"].sort_values("t", ascending=False).head(12)); print("-- 64 readings: by market and target"); q = T[T.fam == "TJR2 all 64"].assign(tg=lambda x: x.key.str[1], tr=lambda x: x.key.str[2]); print(q.groupby(["sym", "tg", "tr"]).agg(n=("n", "median"), win=("win", "median"), lo=("total", "min"), mid=("total", "median"), hi=("total", "max"), up=("total", lambda x: (x > 0).sum())).round(0).to_string()); print("-- 64 best 5"); show(q.drop(columns=["tg", "tr"]).sort_values("t", ascending=False).head(5))
print("-- ICT best 12"); show(T[T.fam == "ICT"].sort_values("t", ascending=False).head(12)); print("-- ICT by model"); q = T[T.fam == "ICT"].assign(m=lambda x: x.key.str[0]); print(q.groupby("m").agg(v=("n", "size"), up=("total", lambda x: (x > 0).sum()), avg=("avg", "mean"), coin=("coin", "mean")).round(0).to_string()); print("-- ICT Silver Bullet 10:00 1m gap 2R"); show(T[T.key.map(lambda k: k[:4] == ("SB10", 1, "gap", "2R") and k[4] == 0)])
print("-- November's TJR on all data, nearest draw"); show(T[(T.fam == "TJR november") & T.key.map(lambda k: k[-1] == 0 and k[-2] == "liq")])
def months(key):
    u = B[key]; t = pd.DatetimeIndex(u.ny); g = pd.DataFrame(dict(y=t.year, m=t.month, u=750 * u.R.to_numpy())); pv = lambda fn: g.pivot_table(index="y", columns="m", values="u", aggfunc=fn).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]; c = [(x, 2015 + i, k + 1) for i, r in enumerate(M) for k, x in enumerate(r[:12]) if C[i][k]]; Y = [(r[12], 2015 + i) for i, r in enumerate(M) if C[i][12]]
    print("MONTHS", key, "best", max(c), "worst", min(c), "best yr", max(Y), "worst yr", min(Y), "neg", sum(y[0] < 0 for y in Y), "of", len(Y)); print(json.dumps([M, C], separators=(",", ":")))
top = T[T.fam.isin(["TJR2", "ICT", "TJR november"])].sort_values("t", ascending=False).iloc[0]
for k in (("TJR2", "US100Cash", ("A", "draws", 0)), ("TJR2", "GOLD", ("A", "draws", 0)), ("ICT", "US100Cash", ("SB10", 1, "gap", "2R", 0)), (top.fam, top.sym, top.key)): months(k)
