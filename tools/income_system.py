"""Income system: the 7 proven strategies on one account with portfolio risk rules
(plan: results/INCOME_SYSTEM_PLAN.md, written before any result).

  python tools/income_system.py   -> results/income_system.txt
"""
from __future__ import annotations

import pickle
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BOTS = {"Gold trend": ("trades", 1617), "S&P 500 dip-buyer": ("trades_us500_rsi2", 828),
        "Japan 225 pullback": ("trades_jp225_pullback", 99), "ETH Keltner": ("trades_eth_keltner", 75),
        "BTC Keltner": ("trades_btc_keltner", 841)}
VBO = {"US100 breakout": ("US100Cash", 400), "US500 breakout": ("US500Cash", 250)}
PAIRS = {"US100 breakout": "idx", "US500 breakout": "idx", "ETH Keltner": "crypto", "BTC Keltner": "crypto"}


def events():
    ev = []
    for n, (db, m2) in BOTS.items():
        d = pd.read_sql("select * from trades", sqlite3.connect(ROOT / f"data/{db}.db"))
        for _, r in d.iterrows():
            ev.append((pd.Timestamp(r.open_time), pd.Timestamp(r.close_time), n, r.pnl / r.risk_amount, m2))
    V = pickle.load(open(ROOT / "results/daytrade/vbo_multi_trades.pkl", "rb"))
    for n, (sym, m2) in VBO.items():
        for _, r in V[sym]["trades"].iterrows():
            ev.append((r.date + pd.Timedelta(hours=10), r.date + pd.Timedelta(hours=15, minutes=55), n, r.m, m2))
    return sorted(ev)


EV = events()


def risk_of(variant, name):
    if variant == "V1":
        return 2.0
    if variant in ("V2", "V3"):
        return 1.0 if name in PAIRS else 1.5
    if variant == "V4":
        return 0.5 if name in PAIRS else 1.0


def sim(variant, start, end, eq0=1000.0):
    cap = {"V3": 6.0, "V4": 4.0}.get(variant)
    eq, op, hist = eq0, [], []
    for ot, ct, n, R, m2 in EV:
        if not (pd.Timestamp(start) <= ot < pd.Timestamp(end)):
            continue
        for x in sorted([o for o in op if o[0] <= ot]):
            eq += x[1]
            hist.append((x[0], eq))
            op.remove(x)
        r = risk_of(variant, n)
        if eq0 < m2 * 2 / r:                    # min-lot rule at the fixed account size
            continue
        if cap is not None and sum(o[2] for o in op) + r > cap:
            continue
        op.append((ct, R * eq0 * r / 100, r))   # fixed-size dollars (risk on the starting account)
    for x in sorted(op):
        eq += x[1]
        hist.append((x[0], eq))
    h = pd.Series([v for _, v in hist], index=[t for t, _ in hist]).sort_index()
    h = h[~h.index.duplicated(keep="last")]
    mo = h.resample("ME").last().ffill()
    pnl = mo.diff().fillna(mo.iloc[0] - eq0)
    dd = (h / h.cummax() - 1).min()
    return pnl, dd


def line(lab, pnl, dd):
    return (f"{lab}: avg ${pnl.mean():,.0f}/month, median ${pnl.median():,.0f}, worst ${pnl.min():,.0f}, best ${pnl.max():,.0f}, "
            f"months up {100 * (pnl > 0).mean():.0f}%, worst drop {100 * dd:.0f}%")


def main():
    L = ["INCOME SYSTEM - variant choice on BUILD 2017-2022 ($1,000 account, fixed-size dollars)"]
    best, best_score = None, -1e9
    for v in ("V1", "V2", "V3", "V4"):
        pnl, dd = sim(v, "2017-01-01", "2023-01-01")
        score = pnl.mean() / abs(pnl.min()) if pnl.min() < 0 else 9.9
        ok = (pnl > 0).mean() >= 0.6
        L.append("   " + line(v, pnl, dd) + f" | score {score:.3f}{'' if ok else ' (fewer than 60% months up)'}")
        if ok and score > best_score:
            best, best_score = v, score
    L.append(f"   CHOSEN: {best}")
    L.append(f"CHOSEN {best} unchanged on CHECK + EXAM 2023-2026 and on the full period ($1,000 account)")
    pnl, dd = sim(best, "2023-01-01", "2027-01-01")
    L.append("   2023-2026: " + line(best, pnl, dd))
    pnl, dd = sim(best, "2017-01-01", "2027-01-01")
    L.append("   2017-2026: " + line(best, pnl, dd))
    yr = pnl.groupby(pnl.index.year).sum()
    L.append("   $ per year: " + ", ".join(f"{y} {v:+,.0f}" for y, v in yr.items()))
    for v in ("V1",):
        p1, d1 = sim(v, "2023-01-01", "2027-01-01")
        L.append("   for comparison V1 2023-2026: " + line(v, p1, d1))
    L.append(f"Monthly income of {best} by account size (2017-2026, fixed-size dollars)")
    for a in (500, 1000, 1500, 2000, 3000, 5000):
        pnl, dd = sim(best, "2017-01-01", "2027-01-01", eq0=float(a))
        L.append(f"   ${a:,}: " + line("", pnl, dd).lstrip(": ") + f" | months >= $100: {100 * (pnl >= 100).mean():.0f}%")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/income_system.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
