"""Ultra Low account re-cost (plan: results/ULTRA_LOW_PLAN.md).

  python tools/ultra_low.py library   -> results/ultra_low_library.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import UL_K, stats     # noqa: E402

PER = {"build": ("2017-01-01", "2023-01-01"), "check": ("2023-01-01", "2025-01-01"), "exam": ("2025-01-01", "2027-01-01")}


def per_stats(d, R):
    out = {}
    for p, (a, z) in PER.items():
        m = (d >= np.datetime64(a)) & (d < np.datetime64(z))
        s = stats(R[m], d[m]) if m.any() else {"n": 0}
        out[p] = (s.get("n", 0), float(np.nanmean(R[m])) if m.any() else np.nan, s.get("td", np.nan))
    return out


def gate(ps):
    (bn, ba, bt), (cn, ca, ct), (en, ea, et) = ps["build"], ps["check"], ps["exam"]
    b = bn >= 60 and np.isfinite(bt) and bt >= 3
    c = b and np.isfinite(ca) and ca > 0 and np.isfinite(ct) and ct >= 1.5
    e = c and np.isfinite(ea) and ea > 0
    return b, c, e


def library():
    T = pd.read_pickle(ROOT / "data/adaptive/trades.pkl")
    T["k"] = T.sym.map(UL_K).astype(float)
    T["RU"] = T.R + (1 - T.k) * (T.R - T.R2)
    L = [f"{len(T)} library trades, 102 entries x {T.sym.nunique()} markets, 2017-2026", ""]
    for name, col in (("STANDARD spread (control)", "R"), ("ULTRA LOW spread", "RU")):
        L.append(f"== {name}: per market x entry BUILD 2017-22 t >= 3 (>= 60) -> CHECK 2023-24 > 0, t >= 1.5 -> EXAM 2025-26 > 0")
        nb = nc = ne = 0
        rows = []
        for (sym, key), G in T.groupby(["sym", "key"]):
            d = G.entry.to_numpy("datetime64[ns]")
            ps = per_stats(d, G[col].to_numpy(float))
            b, c, e = gate(ps)
            nb, nc, ne = nb + b, nc + c, ne + e
            if b:
                (bn, ba, bt), (cn, ca, ct), (en, ea, et) = ps["build"], ps["check"], ps["exam"]
                rows.append(f"   {sym:10s} {key:30s} build {bn:4d} {ba:+.3f}R t {bt:+.1f} | check {cn:4d} {ca:+.3f}R "
                            f"t {ct:+.1f} | exam {en:4d} {ea:+.3f}R t {et:+.1f}  {'PASS' if e else ('exam FAIL' if c else 'check FAIL')}")
        L += rows
        L.append(f"   build survivors {nb}, check {nc}, PASS {ne}")
        L.append("")
    # average cost saved per trade by market (R units)
    L.append("== average gain per trade from the lower spread (R), by market and timeframe")
    T["tf"] = T.key.str.split().str[0]
    g = (T.RU - T.R).groupby([T.sym, T.tf]).mean().unstack().round(3)
    L.append(g.to_string())
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/ultra_low_library.txt").write_text(txt, encoding="utf-8")


# Standard average spread (XM table) by bot market: absolute points for indices, share of price for gold / crypto
SPREAD = {"GOLD": ("rel", 0.55 / 4000), "US500Cash": ("abs", 0.80), "JP225Cash": ("abs", 9.0), "ETHUSD": ("rel", 3.0 / 3000),
          "BTCUSD": ("rel", 40.0 / 90000), "US100Cash": ("abs", 2.90)}
BOT_SYM = {"Gold trend": "GOLD", "S&P 500 dip-buyer": "US500Cash", "Japan 225 pullback": "JP225Cash",
           "ETH Keltner": "ETHUSD", "BTC Keltner": "BTCUSD", "US100 breakout": "US100Cash", "US500 breakout": "US500Cash"}


def income():
    """Each trade gains (1 - k) x spread / stop distance in R (one spread per round trip)."""
    import sqlite3
    import pickle
    import tools.income_system as IS
    gain = {}
    for n, (db, _) in IS.BOTS.items():
        d = pd.read_sql("select * from trades", sqlite3.connect(ROOT / f"data/{db}.db"))
        sym = BOT_SYM[n]
        kind, s = SPREAD[sym]
        sp = s * d.open_price if kind == "rel" else s
        g = (1 - UL_K[sym]) * sp / (d.open_price - d.sl).abs()
        gain[n] = dict(zip(pd.to_datetime(d.open_time), g))
    V = pickle.load(open(ROOT / "results/daytrade/vbo_multi_trades.pkl", "rb"))
    for n, (sym, _) in IS.VBO.items():
        tr = V[sym]["trades"]
        g = (1 - UL_K[sym]) * SPREAD[sym][1] / tr.dist
        gain[n] = dict(zip(tr.date + pd.Timedelta(hours=10), g))
    base = list(IS.EV)
    L = ["INCOME SYSTEM (V1, 2% each) at Standard vs Ultra Low spreads, 2017-2026, fixed-size dollars", ""]
    L.append("average gain per trade from the Ultra Low spread (R):")
    for n, g in gain.items():
        v = np.array(list(g.values()), float)
        L.append(f"   {n:20s} +{np.nanmean(v):.3f}R over {len(v)} trades")
    ul = [(ot, ct, n, R + gain[n].get(ot, 0.0), m2) for ot, ct, n, R, m2 in base]
    L.append("")
    for a in (500, 1000, 2000):
        for lab, ev in (("Standard ", base), ("Ultra Low", ul)):
            IS.EV = ev
            pnl, dd = IS.sim("V1", "2017-01-01", "2027-01-01", eq0=float(a))
            p2, _ = IS.sim("V1", "2023-01-01", "2027-01-01", eq0=float(a))
            L.append(f"   ${a:,} {lab}: " + IS.line("", pnl, dd).lstrip(": ") + f" | 2023-26 avg ${p2.mean():,.0f}/month")
    IS.EV = base
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/ultra_low_income.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    {"library": library, "income": income}[sys.argv[1]]()
