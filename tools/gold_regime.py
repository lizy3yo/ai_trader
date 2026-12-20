"""Gold trend rules with a bull-market switch (plan: results/GOLD_REGIME_PLAN.md, written before any result).

  python tools/gold_regime.py   -> results/gold_regime.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import stats      # noqa: E402

BOT = Path(r"C:\Users\User\AppData\Local\Temp\claude\6edb024afc8c8d77\fdedd568-24b0-4d8f-8478-3fb5af7b1e85\scratchpad\gold_fresh.csv")
MEMBERS = ["1h F3 keltner 50 2.5 long", "1h F3 keltner 50 1.5 long", "4h F1 donchian 50 long", "4h F1 donchian 100 long",
           "4h F3 keltner 50 2.5 long", "4h F6 momentum 100 long", "4h F3 keltner 20 1.5 long", "4h F6 momentum 200 long",
           "4h F3 keltner 50 1.5 long", "D F6 momentum 50 long", "1h F3 keltner 20 1.5 long", "1h F2 ema 20/100 long",
           "4h F1 donchian 20 long", "1h F1 donchian 20 long", "4h F2 ema 20/100 long", "1h F1 donchian 100 long",
           "4h F3 keltner 20 2.5 long", "4h F6 momentum 50 long"]


def regime():
    d = pd.read_csv(ROOT / "data/gold_d1.csv", parse_dates=["time"]).set_index("time").close
    on = (d > d.rolling(250).mean())
    return on                                   # indexed by server day; use the PREVIOUS day's value


def line(S, lab):
    if len(S) < 20:
        return f"   {lab:26s} n {len(S)}"
    s = stats(S.R.to_numpy(float), S.entry.dt.normalize().to_numpy())
    mo = S.groupby(S.entry.dt.to_period("M")).R.sum() * 10
    mo = mo.reindex(pd.period_range(mo.index.min(), mo.index.max(), freq="M"), fill_value=0)
    eq = mo.cumsum()
    return (f"   {lab:26s} n {s['n']:5d} ({s['n'] / len(mo):4.1f}/mo) avg {s['avg']:+.3f}R t {s['td']:+5.1f} | ${mo.mean():+5.1f}/mo "
            f"worst month ${mo.min():+.0f} worst drop ${(eq - eq.cummax()).min():+.0f} up {100 * (mo > 0).mean():.0f}%")


def main():
    old = pd.read_pickle(ROOT / "data/adaptive/old_trades.pkl")
    new = pd.read_pickle(ROOT / "data/adaptive/trades.pkl")
    old = old[(old.sym == "GOLD") & old.key.isin(MEMBERS) & (old.entry >= "2013-06-01")]
    new = new[(new.sym == "GOLD") & new.key.isin(MEMBERS) & (new.entry >= "2017-01-01")]
    bot = pd.read_csv(BOT, parse_dates=["open_time"])
    bot = pd.DataFrame({"entry": bot.open_time, "R": bot.pnl / bot.risk_amount, "key": "BOT trend_donchian 360h"})
    A = pd.concat([old[["entry", "R", "key"]], new[["entry", "R", "key"]], bot], ignore_index=True)
    on = regime()
    day = A.entry.dt.normalize()
    prev = on.shift(1).reindex(pd.date_range(on.index.min(), A.entry.max().normalize(), freq="D")).ffill()
    A["on"] = prev.reindex(day).to_numpy() == True     # noqa: E712
    L = [f"regime ON share of days 2013-16: {prev['2013-06':'2016'].mean():.0%}, 2017-26: {prev['2017':'2026'].mean():.0%}", ""]
    eras = (("2013-16 (blind)", "2013-06-01", "2017-01-01"), ("2017-26", "2017-01-01", "2027-01-01"), ("2013-26", "2013-06-01", "2027-01-01"))
    res = {}
    for lab, a, z in eras:
        L.append(f"== {lab}")
        S = A[(A.entry >= a) & (A.entry < z)]
        for sw in (False, True):
            X = S[S.on] if sw else S
            L.append(line(X, f"ENSEMBLE {'switch' if sw else 'no switch'}"))
            res[(lab, sw)] = X.R.mean() if len(X) else np.nan
        Bt = S[S.key.str.startswith("BOT")]
        L.append(line(Bt, "bot rule, no switch"))
        L.append(line(Bt[Bt.on], "bot rule, switch"))
        L.append("")
    L.append("== members 2013-16 (blind): no switch -> switch")
    S = A[(A.entry >= "2013-06-01") & (A.entry < "2017-01-01")]
    for k, G in S.groupby("key"):
        L.append(f"   {k:30s} {len(G):4d} tr {G.R.mean():+.3f}R -> {int(G.on.sum()):4d} tr {G[G.on].R.mean():+.3f}R")
    E = A[A.on]
    s = stats(E.R.to_numpy(float), E.entry.dt.normalize().to_numpy())
    ok = res[("2013-16 (blind)", True)] >= 0 and res[("2017-26", True)] >= 0.8 * res[("2017-26", False)] and s["td"] >= 3
    L.append("")
    L.append(f"VERDICT switch: {'PASS' if ok else 'FAIL'} (2013-16 {res[('2013-16 (blind)', True)]:+.3f}R, 2017-26 "
             f"{res[('2017-26', True)]:+.3f} vs {res[('2017-26', False)]:+.3f}, 2013-26 t {s['td']:+.1f})")
    yr = E.groupby(E.entry.dt.year).R.agg(["count", "sum"]).round(1)
    L.append("ensemble with switch, R by year: " + ", ".join(f"{y}: {int(r['count'])} tr {r['sum']:+.1f}R" for y, r in yr.iterrows()))
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/gold_regime.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
