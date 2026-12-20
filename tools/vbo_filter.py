"""Standard day-trader filters on the US100 / US500 volatility breakout. Plan: results/VBO_FILTER_PLAN.md.

  python tools/vbo_filter.py   -> results/daytrade/vbo_filter.txt
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import stats      # noqa: E402

PER = {"build": ("2017-01-01", "2023-01-01"), "check": ("2023-01-01", "2025-01-01"), "exam": ("2025-01-01", "2027-01-01")}
MK = {"US100Cash": "us100cash", "US500Cash": "us500cash"}


def daily_features(f):
    d = pd.read_csv(ROOT / f"data/{f}_d1.csv", parse_dates=["time"]).set_index("time")
    rng = d.high - d.low
    pc = d.close.shift()
    tr = np.maximum(rng, np.maximum((d.high - pc).abs(), (d.low - pc).abs()))
    X = pd.DataFrame(index=d.index)
    X["nr20"] = rng < rng.rolling(20).mean()
    X["nr4"] = rng <= rng.rolling(4).min()
    X["inside"] = (d.high <= d.high.shift()) & (d.low >= d.low.shift())
    X["t50"] = np.sign(d.close - d.close.rolling(50).mean())
    X["t200"] = np.sign(d.close - d.close.rolling(200).mean())
    X["hot"] = tr.rolling(20).mean() > tr.rolling(100).mean()
    X["ydir"] = np.sign(d.close - d.open)
    X = X.iloc[200:]
    return X.shift(1)          # value known at the start of each day = yesterday's


FILTERS = {
    "NR20 (quiet yesterday)": lambda T: T.nr20,
    "NR4": lambda T: T.nr4,
    "Inside day": lambda T: T.inside,
    "Trend 50-day": lambda T: T.dir == T.t50,
    "Trend 200-day": lambda T: T.dir == T.t200,
    "Hot market": lambda T: T.hot,
    "Calm market": lambda T: ~T.hot.astype(bool),
    "With yesterday": lambda T: T.dir == T.ydir,
    "Against yesterday": lambda T: T.dir == -T.ydir,
}


def pstat(T):
    out = {}
    for p, (a, z) in PER.items():
        s = T[(T.date >= a) & (T.date < z)]
        st = stats(s.m.to_numpy(float), s.date.to_numpy())
        yrs = (pd.Timestamp(z) - pd.Timestamp(a)).days / 365.25
        sh = s.m.mean() / s.m.std() * np.sqrt(len(s) / yrs) if len(s) > 2 else np.nan
        out[p] = dict(n=len(s), avg=s.m.mean(), t=st.get("td", np.nan), sh=sh, per_mo=len(s) / (yrs * 12))
    return out


def main():
    V = pickle.load(open(ROOT / "results/daytrade/vbo_multi_trades.pkl", "rb"))
    L = ["VOLATILITY BREAKOUT + day-trader filters (dollars at $10 risk a trade; Sharpe = avg / sd x sqrt(trades a year))", ""]
    res = {}
    for sym, f in MK.items():
        T = V[sym]["trades"].copy()
        T["date"] = pd.to_datetime(T.date)
        X = daily_features(f)
        T = T.join(X, on="date", how="inner").dropna(subset=["t200"])
        base = pstat(T)
        L.append(f"== {sym}: {len(T)} trades with filter data")
        fmt = lambda s: " | ".join(f"{p} {s[p]['n']:4d} tr ${10 * s[p]['avg']:+.2f}/tr t {s[p]['t']:+.1f} Sh {s[p]['sh']:.2f}" for p in PER)  # noqa: E731
        L.append(f"   {'NO FILTER':24s} {fmt(base)}")
        for name, fn in FILTERS.items():
            s = pstat(T[fn(T).astype(bool)])
            better = all(s[p]["avg"] > base[p]["avg"] and s[p]["sh"] > base[p]["sh"] for p in PER) and s["build"]["t"] >= 3
            res.setdefault(name, []).append(better)
            L.append(f"   {name:24s} {fmt(s)} {'BETTER' if better else ''}")
        L.append("")
    L.append("== verdict (must be better in all 3 periods on BOTH indices)")
    for name, b in res.items():
        L.append(f"   {name:24s} US100 {'yes' if b[0] else 'no '}  US500 {'yes' if b[1] else 'no '}  -> {'PASS' if all(b) else 'fail'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/daytrade/vbo_filter.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
