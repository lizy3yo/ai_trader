"""Month x year tables ($33 a trade, by closing month) of the by-hand set, per market and together, original exits. Needs trades.pkl of `python tools/round124.py entry`. Writes months.txt and months.csv."""
from pathlib import Path
import pandas as pd
ST = {1: "2x ATR", 2: "entry candle wick", 5: "entry candle body"}; H = Path(__file__).resolve().parent
T = pd.read_pickle(H / "trades.pkl"); T = T[(T.f == 0) & (T.x == 5)]
MN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(); base = {"GOLD": 2, "BTCUSD": 9, "ETHUSD": 9}; out, rows = [], []
for u, n in ST.items():
    g = pd.concat([T[(T.sym == s) & (T.s == k) & (T.u == u)] for s, k in base.items()]); t = pd.DatetimeIndex(g.tout)
    g = g.assign(y=t.year, m=t.month, usd=g.R * 33)
    for s in (*base, "ALL"):
        q = g if s == "ALL" else g[g.sym == s]
        P = q.pivot_table(index="y", columns="m", values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13))
        cnt = q.pivot_table(index="y", columns="m", values="usd", aggfunc="size").reindex(index=range(2017, 2027), columns=range(1, 13))
        out.append(f"{n} | {s} | total ${q.usd.sum():,.0f}, table ${P.sum().sum():,.0f}, {len(q)} trades")
        out.append("year " + " ".join(f"{x:>6}" for x in MN) + "   YEAR trades")
        for y in P.index:
            out.append(f"{y} " + " ".join(f"{'-' if pd.isna(v) else format(v, '+.0f'):>6}" for v in P.loc[y]) + f" {P.loc[y].sum():+6.0f} {int(cnt.loc[y].sum()):4}")
        rows += [dict(stop=n, market=s, year=y, month=m, usd=round(P.loc[y, m], 2), trades=int(cnt.loc[y, m])) for y in P.index for m in P.columns if pd.notna(P.loc[y, m])]
print("\n".join(out)); (H / "months.txt").write_text("\n".join(out), encoding="utf-8"); pd.DataFrame(rows).to_csv(H / "months.csv", index=False)
