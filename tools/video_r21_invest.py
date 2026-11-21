"""ROUND 21 investing claims, checked on XM US500Cash daily closes (Aug 2011 -> Nov 2026,
price only: dividends of ~1.5-2%/yr are NOT included, so real returns were a bit higher).

 1 "Top 3 Strategies" #1 (Druckenmiller presidential cycle): buy the S&P two years before the
   presidential election (at the midterm election, early November of year 2) and sell at the
   presidential election (early November of year 4). Compared with the other two years.
 2 "Investing For Beginners": put a fixed amount into the index every month (DCA).

  python tools/video_r21_invest.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "data/us500cash_d1.csv", parse_dates=["time"]).set_index("time").close


def px(date: str) -> tuple[pd.Timestamp, float]:
    i = d.index.searchsorted(pd.Timestamp(date))
    return d.index[i], float(d.iloc[i])


L = ["PRESIDENTIAL CYCLE (US500Cash, price only)"]
elections = {2012: "2012-11-06", 2016: "2016-11-08", 2020: "2020-11-03", 2024: "2024-11-05"}
midterms = {2014: "2014-11-04", 2018: "2018-11-06", 2022: "2022-11-08"}
for y in (2016, 2020, 2024):
    t0, p0 = px(midterms[y - 2])
    t1, p1 = px(elections[y])
    L.append(f"  HOLD midterm {t0:%Y-%m-%d} -> election {t1:%Y-%m-%d}: {100*(p1/p0-1):+6.1f}%  ({100*((p1/p0)**0.5-1):+.1f}%/yr)")
for y in (2012, 2016, 2020):
    t0, p0 = px(elections[y])
    t1, p1 = px(midterms[y + 2])
    L.append(f"  OUT  election {t0:%Y-%m-%d} -> midterm {t1:%Y-%m-%d}: {100*(p1/p0-1):+6.1f}%  (what the rule skips)")
t0, p0 = px("2014-11-04")
t1, p1 = px("2024-11-05")
L.append(f"  buy and hold the whole time 2014-11 -> 2024-11: {100*(p1/p0-1):+.1f}%")
# compounding only the rule's windows
g = 1.0
for y in (2016, 2020, 2024):
    g *= px(elections[y])[1] / px(midterms[y - 2])[1]
L.append(f"  rule (in the market only midterm->election, 6 of 10 years): {100*(g-1):+.1f}%")
L.append("  -> only 3 cycles in our data: far too few to prove anything either way.\n")

L.append("MONTHLY INVESTING (DCA) - first trading day of each month, no fees, price only")
m = d.resample("MS").first().dropna()
for amt in (200, 820):           # 820/month ~ the video's $27/day
    units = (amt / m).cumsum()
    value = units.iloc[-1] * float(d.iloc[-1])
    paid = amt * len(m)
    L.append(f"  ${amt}/month {m.index[0]:%Y-%m} -> {d.index[-1]:%Y-%m}: paid ${paid:,.0f}, worth ${value:,.0f}"
             f" ({value/paid:.2f}x)")
yrs = (d.index[-1] - d.index[0]).days / 365.25
L.append(f"  index price growth {d.index[0]:%Y-%m} -> {d.index[-1]:%Y-%m}: {100*((d.iloc[-1]/d.iloc[0])**(1/yrs)-1):.1f}%/yr"
         " (+ ~1.5-2%/yr dividends)")
worst = (d / d.cummax() - 1).min()
L.append(f"  worst fall from a peak in this period: {100*worst:.0f}%")
txt = "\n".join(L)
print(txt)
(ROOT / "results/video_r21").mkdir(parents=True, exist_ok=True)
(ROOT / "results/video_r21/invest.txt").write_text(txt, encoding="utf-8")
