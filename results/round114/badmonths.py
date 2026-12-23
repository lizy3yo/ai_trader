"""How normal is a losing month for the $20-a-day set? From the as-built trades, fixed $57.75 a trade, booked by closing month."""
from pathlib import Path
import numpy as np, pandas as pd
d = pd.read_pickle(Path(__file__).with_name("trades.pkl"))
d = d[(d.tin >= "2017-01-01") & (d.tout < "2026-11-01")]
d["usd"] = d.R * 57.75
q = d.groupby([d.tout.dt.to_period("M"), "k"]).usd.sum().unstack(fill_value=0)
m = q.sum(axis=1)
print("months", len(m), "losing", (m < 0).sum(), f"{100*(m<0).mean():.0f}%", "avg losing month", round(m[m < 0].mean()), "avg winning", round(m[m > 0].mean()))
print("months where NO bot made money:", int((q <= 0).all(axis=1).sum()), "| bots up in a losing month (median)", int((q[m < 0] > 0).sum(axis=1).median()), "of", q.shape[1])
s = (m < 0).astype(int); run = s.groupby((s == 0).cumsum()).sum(); print("longest losing run, months", run.max(), "| runs of 2+", (run >= 2).sum())
print("month after a losing month: up", f"{100*(m.shift(-1)[m<0].dropna()>0).mean():.0f}%", "avg $", round(m.shift(-1)[m < 0].mean()))
print("Decembers:", {str(k): round(v) for k, v in m.items() if k.month == 12})
for n in (3, 6, 12): r = m.rolling(n).sum().dropna(); print(f"any {n} months in a row: losing {100*(r<0).mean():.0f}%, worst ${r.min():,.0f}")
print("2026:", {str(k): round(v) for k, v in m["2026":].items()})
