"""Why gold months are empty in the breakout table: price data, breakouts and which rule stopped them."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "results/round120")]
import human as H
m = H.R.R28.Mkt("GOLD"); cut, end, Hi, Lo, C, tr, st = H.bars(m, 1)
te = np.minimum(end, m.n - 1); t = pd.DatetimeIndex(m.t[te]); hh = pd.Series(Hi).rolling(360).max().shift(1).to_numpy(); E = H.ew(C, span=400)
hr = (t + pd.Timedelta(hours=7)).hour.to_numpy(); act = H.manila(m.t[te]) >= 6
d = pd.DataFrame(dict(p=t.to_period("M"), brk=C > hh, ema=(C > hh) & (C > E), hrs=(C > hh) & (C > E) & (hr >= 9) & (hr < 23), ok=(C > hh) & (C > E) & (hr >= 9) & (hr < 23) & act, near=100 * (C / hh - 1), c=C))
g = d.groupby("p").agg(bars=("brk", "size"), brk=("brk", "sum"), ema=("ema", "sum"), hrs=("hrs", "sum"), ok=("ok", "sum"), near=("near", "max"), first=("c", "first"), last=("c", "last"))
x = pd.read_csv(ROOT / "results/round126/months.csv"); x = x[x.sym == "GOLD"]; have = {(a, b) for a, b in zip(x.y, x.m)}
g = g[(g.index >= "2017-01") & (g.index <= "2026-11")]; e = g[[(p.year, p.month) not in have for p in g.index]]
print(f"{len(g)} months, trades in the table {int(x['size'].sum())}, empty {len(e)} | candles a month: all {g.bars.median():.0f}, empty {e.bars.median():.0f}, fewest in an empty month {e.bars.min()} ({e.bars.idxmin()})")
print(f"empty months with no breakout at all {(e.brk == 0).sum()}, breakout only below the 400 EMA {((e.brk > 0) & (e.ema == 0)).sum()}, only outside the hours {((e.ema > 0) & (e.ok == 0)).sum()}, valid signal but no closed trade {(e.ok > 0).sum()}")
print(e.round(2).to_string())
print("signals in the three odd months:"); print(d[d.ok & d.p.astype(str).isin(["2022-07", "2023-08", "2024-02"])].assign(t=t[d.ok & d.p.astype(str).isin(["2022-07", "2023-08", "2024-02"])])[["t", "c"]].to_string())
