"""Round 17: dollar-trend filter on the gold trend bot; weekend-gap fade on gold and the 7 majors.

Plan (written before any result): results/ROUND17_PLAN.md
    python tools/round17.py   ->  results/round17/results.txt
"""
from __future__ import annotations

import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import intraday_r6 as R6  # noqa: E402
import round7 as R7  # noqa: E402
import round9 as R9  # noqa: E402
import round14 as R14  # noqa: E402

OUT = ROOT / "results/round17"
DOLLARS = 33.0
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
DXY_W = {"EURUSD": -0.576, "USDJPY": 0.136, "GBPUSD": -0.119, "USDCAD": 0.091, "USDCHF": 0.036}
GAP_MKTS = ["GOLD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]


# ------------------------------------------------------------------ A. dollar filter on the gold bot
def dxy_daily():
    logs = None
    for sym, w in DXY_W.items():
        s = np.log(R9.load_h1(sym).close) * w
        logs = s.rename(sym).to_frame() if logs is None else logs.join(s.rename(sym), how="inner")
    v = np.exp(logs.sum(axis=1))
    return v.groupby(v.index.normalize()).last()


def gold_bot():
    t = pd.read_csv(ROOT / "data/backtests/config.csv", parse_dates=["open_time", "close_time"])
    t = t[(t["mode"] == "backtest") & (t.risk_amount > 0) & (t.open_time >= "2016-06-01")].copy()
    for k in ("open_time", "close_time"):
        t[k] = (t[k].dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
                .dt.tz_convert("America/New_York").dt.tz_localize(None))
    t["R"] = t.pnl / t.risk_amount
    return t.dropna(subset=["open_time"]).sort_values("close_time")


def run_A(L):
    D = dxy_daily()
    T = gold_bot()
    L.append("A. DOLLAR-TREND FILTER ON THE GOLD TREND BOT (skip a long when the dollar index is above its EMA)")
    passes = []
    for n in (20, 50, 100):
        ema = D.ewm(span=n, adjust=False).mean()
        up = (D > ema)
        days = up.index.to_numpy()
        flag = []
        for w in T.open_time:
            k = int(np.searchsorted(days, np.datetime64(pd.Timestamp(w).normalize()))) - 1   # last complete NY date
            flag.append(bool(up.iloc[k]) if k >= 0 else False)
        F = T[~np.array(flag)]
        name = f"A skip if DXY > EMA{n}"
        L.append(f"  {name}")
        ok_all = True
        for per, (a, b) in PER.items():
            if per == "EXAM" and not ok_all:
                L.append("    EXAM : not shown (failed BUILD or CHECK)")
                break
            u = T[(T.close_time >= a) & (T.close_time < b)]
            f = F[(F.close_time >= a) & (F.close_time < b)]
            um, _, udd = R9.monthly(u.close_time, u.R * DOLLARS, a, b)
            fm, _, fdd = R9.monthly(f.close_time, f.R * DOLLARS, a, b)
            scaled = fm * (udd / fdd) if fdd < 0 else np.nan
            ok = f.R.mean() > u.R.mean() if per == "EXAM" else (f.R.mean() > u.R.mean() and scaled > um)
            ok_all = ok_all and ok
            L.append(f"    {per:5}: bot n {len(u):3d} avg {u.R.mean():+.2f}R ${um:6.1f}/mo drop ${udd:6.0f} | filtered n {len(f):3d} "
                     f"avg {f.R.mean():+.2f}R ${fm:6.1f}/mo drop ${fdd:6.0f} (at the bot's drop ${scaled:6.1f}/mo) "
                     f"-> {'better' if ok else 'not better'}")
        if ok_all:
            passes.append(name)
    L.append("")
    return passes


# ------------------------------------------------------------------ B. weekend-gap fade
def task_gap(sym):
    M = R6.load_min(sym)
    t, o, h, l, c, sp = M["t"], M["o"], M["h"], M["l"], M["c"], M["sp"]
    day = pd.Series(M["date"])
    g = pd.DataFrame({"h": h, "l": l, "c": c, "d": M["date"]}).groupby("d")
    Dd = pd.DataFrame({"h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
    pc = Dd.c.shift(1)
    tr = np.maximum(Dd.h - Dd.l, np.maximum((Dd.h - pc).abs(), (Dd.l - pc).abs()))
    atr = tr.rolling(14).mean()
    brk = np.flatnonzero((t[1:] - t[:-1]) > np.timedelta64(24, "h"))
    rows = []
    for f in brk:
        s = f + 1
        if pd.Timestamp(t[f]).dayofweek != 4:
            continue
        a = int(np.searchsorted(t, t[s] + np.timedelta64(30, "m")))
        mon = pd.Timestamp(t[s]).normalize() + pd.Timedelta(days=1 if pd.Timestamp(t[s]).dayofweek == 6 else 0)
        e_ = int(np.searchsorted(t, np.datetime64(mon + pd.Timedelta(hours=12)))) - 1
        if a >= len(t) or e_ <= a or t[a] - t[s] > np.timedelta64(3, "h"):
            continue
        A = atr.get(pd.Timestamp(t[f]).normalize(), np.nan)
        if not (np.isfinite(A) and A > 0):
            continue
        gap = o[a] - c[f]
        d = -1 if gap > 0 else 1
        px = o[a] + sp[a] if d > 0 else o[a]
        tgt = c[f]
        if (d > 0 and tgt <= px) or (d < 0 and tgt >= px):
            continue
        dist = max(abs(gap), 0.25 * A)
        stop = px - dist if d > 0 else px + dist
        xp, _, _ = R7.exit_idx(o, h, l, c, sp, d, a, stop, tgt, e_)
        rows.append((np.datetime64(pd.Timestamp(t[a]).normalize()), abs(gap) / A, d * (xp - px) / dist))
    return sym, rows


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["ROUND 17 - dollar filter on the gold bot, weekend-gap fade (plan: results/ROUND17_PLAN.md)", f"$ = R x ${DOLLARS:.0f}.", ""]
    pa = run_A(L)
    with Pool(4) as pool:
        res = pool.map(task_gap, GAP_MKTS)
    data = {}
    for sym, rows in res:
        data[sym] = [(d, f"B k {k:.2f}", r) for d, gk, r in rows for k in (0.10, 0.25, 0.50) if gk >= k]
    pb = R14.report(L, "B. WEEKEND-GAP FADE (enter 30 min after the Sunday reopen, target the Friday close, out by Monday 12:00 NY)",
                    [f"B k {k:.2f}" for k in (0.10, 0.25, 0.50)], data, PER, 4, True, False)
    allp = pa + pb
    L.append(f"PASSES: {len(allp)} -> {', '.join(allp) if allp else 'none'}")
    L.append(f"(run time {time.time() - t0:.0f} s)")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
