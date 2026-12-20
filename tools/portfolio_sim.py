"""$500 portfolio: the 5 passed bots + the US100 / US500 volatility breakouts, 2% risk each, unlock at min-lot size.
(plan: results/VBO_EXPAND_PLAN.md, "Portfolio") -> results/daytrade/portfolio.txt"""
from __future__ import annotations
import pickle, sqlite3, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]

BOTS = {"ETH Keltner": ("trades_eth_keltner", 75), "Japan 225 pullback": ("trades_jp225_pullback", 99),
        "S&P 500 dip-buyer": ("trades_us500_rsi2", 828), "BTC Keltner": ("trades_btc_keltner", 841),
        "Gold trend": ("trades", 1617)}

def events(names):
    ev = []
    for n in names:
        if n in BOTS:
            db, m2 = BOTS[n]
            d = pd.read_sql("select * from trades", sqlite3.connect(ROOT / f"data/{db}.db"))
            for _, r in d.iterrows():
                ev.append((pd.Timestamp(r.open_time), pd.Timestamp(r.close_time), n, r.pnl / r.risk_amount, m2))
    V = pickle.load(open(ROOT / "results/daytrade/vbo_multi_trades.pkl", "rb"))
    for sym, lab, m2 in (("US100Cash", "US100 breakout", 400), ("US500Cash", "US500 breakout", 250)):
        if lab in names:
            for _, r in V[sym]["trades"].iterrows():
                ev.append((r.date + pd.Timedelta(hours=10), r.date + pd.Timedelta(hours=15, minutes=55), lab, r.m, m2))
    return sorted(ev)

def sim(names, start="2021-01-01", eq0=500.0, risk=2.0, compound=True):
    ev = [e for e in events(names) if e[0] >= pd.Timestamp(start)]
    eq, op, hist = eq0, [], []
    for ot, ct, n, R, m2 in ev:
        for x in sorted([o for o in op if o[0] <= ot]):
            eq += x[1]; hist.append((x[0], eq)); op.remove(x)
        base = eq if compound else eq0
        if base >= m2 * 2 / risk:
            op.append((ct, R * base * risk / 100))
    for x in sorted(op):
        eq += x[1]; hist.append((x[0], eq))
    h = pd.Series([v for _, v in hist], index=[t for t, _ in hist]).sort_index()
    h = h[~h.index.duplicated(keep="last")]
    mo = h.resample("ME").last().ffill()
    pnl = mo.diff().fillna(mo.iloc[0] - eq0)
    dd = (h / h.cummax() - 1).min()
    return h.iloc[-1], pnl, dd

L = []
sets = [("5 bots", list(BOTS)), ("US100 breakout alone", ["US100 breakout"]),
        ("US100 + US500 breakouts", ["US100 breakout", "US500 breakout"]),
        ("5 bots + US100 breakout", list(BOTS) + ["US100 breakout"]),
        ("5 bots + US100 + US500 breakouts", list(BOTS) + ["US100 breakout", "US500 breakout"])]
for lab, names in sets:
    for comp in (False, True):
        fin, pnl, dd = sim(names, compound=comp)
        L.append(f"{lab:36s} {'reinvested' if comp else 'fixed $10 '}: $500 -> ${fin:,.0f} | per month avg ${pnl.mean():,.0f}, median ${pnl.median():,.0f}, "
                 f"worst ${pnl.min():,.0f}, months up {100*(pnl>0).mean():.0f}% | worst drop {100*dd:.0f}%")
        if comp:
            yr = pnl.groupby(pnl.index.year).sum()
            L.append("      reinvested, $ per year: " + ", ".join(f"{y} {v:+,.0f}" for y, v in yr.items()))
txt = "\n".join(L); print(txt)
(ROOT / "results/daytrade/portfolio.txt").write_text(txt, encoding="utf-8")
