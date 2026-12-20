"""Round 62: practical profile of the 30-minute crypto second leg (round 53 trades), in dollars.

Plan (written before any result): results/ROUND62_PLAN.md
    python tools/round62.py     -> results/round62/results.txt
"""
from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/round62"
SYMS = ["BTCUSD", "ETHUSD"]
USD = 33.0


def load():
    rows = []
    for s in SYMS:
        tr = pickle.load(open(ROOT / f"results/round53/today/sl_{s}.pkl", "rb"))["res"]["SECOND-30M"]
        rows += [(s, pd.Timestamp(x[1]), x[3], pd.Timestamp(x[4])) for x in tr]
    df = pd.DataFrame(rows, columns=["sym", "entry", "R", "exit"]).sort_values("exit").reset_index(drop=True)
    df["usd"] = df.R * USD
    return df


def keltner():
    k = pickle.load(open(ROOT / "results/round46/today/trades.pkl", "rb"))
    rows = []
    for s in SYMS:
        rows += [(pd.Timestamp(x[4]), x[3] * USD) for x in k[s]["res"][4]]
    return pd.DataFrame(rows, columns=["exit", "usd"]).sort_values("exit")


def worst_drop(x):
    c = np.cumsum(x)
    return float((c - np.maximum.accumulate(np.r_[0.0, c])[1:]).min())


def streak(neg):
    best = cur = 0
    for v in neg:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = load()
    df = df[df.exit >= "2017-01-01"]
    L = ["Round 62: practical profile of the 30-minute crypto second leg (plan: results/ROUND62_PLAN.md). Round 53 trades, "
         "BTC + ETH, today's XM costs, $33 a trade unless stated.", ""]
    L.append("1. By calendar year (by exit date)")
    for y, q in df.groupby(df.exit.dt.year):
        w, l_ = q.usd[q.usd > 0], q.usd[q.usd <= 0]
        weeks = 52 if y < 2026 else 48
        L.append(f"   {y}: {len(q):3d} trades ({len(q) / weeks:.1f}/week), win {len(w) / len(q):.0%}, avg win ${w.mean():+.0f}, avg loss "
                 f"${l_.mean():+.0f}, total ${q.usd.sum():+,.0f} (${q.usd.sum() / (12 if y < 2026 else 11):+.0f}/month), worst drop "
                 f"${worst_drop(q.usd.to_numpy()):,.0f}")
    mo = df.groupby(df.exit.dt.to_period("M")).usd.sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0.0)
    L.append("")
    L.append("2. Months and streaks (2017-01 to 2026-11)")
    for nm, a, b in (("2017-22", "2017-01", "2022-12"), ("2023-24", "2023-01", "2024-12"), ("2025-26", "2025-01", "2026-11"),
                     ("all", "2017-01", "2026-11")):
        m = mo[(mo.index >= pd.Period(a, "M")) & (mo.index <= pd.Period(b, "M"))]
        q = df[(df.exit >= a) & (df.exit < str(pd.Period(b, "M") + 1))]
        L.append(f"   {nm}: months up {(m > 0).mean():.0%}, best month ${m.max():+,.0f}, worst month ${m.min():+,.0f}, longest run of "
                 f"losing months {streak((m < 0).to_numpy())}, longest losing streak {streak((q.usd <= 0).to_numpy())} trades")
    L.append("")
    L.append("3. Weekday vs weekend entries (New York clock; weekend = Saturday / Sunday)")
    wk = df.entry.dt.dayofweek >= 5
    for nm, a, b in (("2017-22", "2017", "2023"), ("2023-24", "2023", "2025"), ("2025-26", "2025", "2027")):
        q = (df.exit >= a) & (df.exit < b)
        L.append(f"   {nm}: weekday {int((q & ~wk).sum())} trades {df.R[q & ~wk].mean():+.3f}R | weekend {int((q & wk).sum())} trades "
                 f"{df.R[q & wk].mean():+.3f}R")
    L.append("")
    dd_all = worst_drop(df.usd.to_numpy())
    risk = 0.25 * 1650 / (abs(dd_all) / USD)
    L.append(f"4. Worst drop 2017-26 at $33 a trade: ${dd_all:,.0f}. To keep it within 25% of $1,650 ($412): about ${risk:.0f} a trade "
             f"(then 2025-26 earns about ${df.usd[df.exit >= '2025-01-01'].sum() / 23 * risk / USD:+.0f}/month).")
    k = keltner()
    k = k[k.exit >= "2017-01-01"]
    both = pd.concat([df[["exit", "usd"]], k]).sort_values("exit")
    mk = k.groupby(k.exit.dt.to_period("M")).usd.sum().reindex(mo.index, fill_value=0.0)
    L.append("")
    L.append("5. Together with the live crypto bots' rule (4-hour Keltner, round 46 trades), both at $33 a trade")
    for nm, a, b in (("2017-22", "2017", "2023"), ("2023-24", "2023", "2025"), ("2025-26", "2025", "2027")):
        q = both[(both.exit >= a) & (both.exit < b)]
        qk = k[(k.exit >= a) & (k.exit < b)]
        nmon = {"2017-22": 72, "2023-24": 24, "2025-26": 23}[nm]
        mm = (mo + mk)[(mo.index >= pd.Period(a + "-01", "M")) & (mo.index < pd.Period(b + "-01", "M"))]
        L.append(f"   {nm}: Keltner alone ${qk.usd.sum() / nmon:+.0f}/month (drop ${worst_drop(qk.usd.to_numpy()):,.0f}) | both "
                 f"${q.usd.sum() / nmon:+.0f}/month, worst drop ${worst_drop(q.usd.to_numpy()):,.0f}, months up {(mm > 0).mean():.0%}, "
                 f"worst month ${mm.min():+,.0f}")
    L.append("")
    L.append("6. XM's M30 bars on server time start on the same clock minutes as the New-York-clock 30-minute bars used here "
             "(both time zones are whole hours apart), so a bot can use the platform's M30 chart directly.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
