"""Round 16: home-currency time-of-day pattern (Ranaldo 2009) on FX majors; gold catching up with the dollar (minute lead-lag).

Plan (written before any result): results/ROUND16_PLAN.md
    python tools/round16.py   ->  results/round16/results.txt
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
import round14 as R14  # noqa: E402

OUT = ROOT / "results/round16"
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
# pair: (home tz, start, end, direction during the foreign home window)
HOME = {"EURUSD": ("Europe/Berlin", (8, 0), (13, 0), -1), "GBPUSD": ("Europe/London", (8, 0), (13, 0), -1),
        "AUDUSD": ("Australia/Sydney", (10, 0), (16, 0), -1), "NZDUSD": ("Pacific/Auckland", (12, 0), (17, 0), -1),
        "USDJPY": ("Asia/Tokyo", (9, 0), (15, 0), 1), "USDCHF": ("Europe/Zurich", (8, 0), (13, 0), 1)}
US = ("America/New_York", (8, 0), (16, 0))


def leg_rows(M, tz, s0, s1, d, cfg):
    clk = R14.Clock(M["t"], tz)
    days = pd.DatetimeIndex(np.unique(clk.date))
    days = days[(days >= "2016-09-01") & (days.dayofweek < 5)]
    mv = R14.window_moves(M, clk, days, s0, s1)
    rows = []
    for k, day in enumerate(days):
        if not np.isfinite(mv[k]):
            continue
        hist = mv[max(0, k - 60):k]
        hist = hist[np.isfinite(hist)]
        if len(hist) < 40:
            continue
        sig = hist.std(ddof=1)
        a = clk.at(day + pd.Timedelta(hours=s0[0], minutes=s0[1]))
        b = clk.at(day + pd.Timedelta(hours=s1[0], minutes=s1[1]))
        if a is None or b is None or b <= a or not sig > 0:
            continue
        rows.append((np.datetime64(pd.Timestamp(M["t"][a]).normalize()), cfg, R14.trade(M, a, b, d, sig)))
    return rows


def task_home(sym):
    M = R6.load_min(sym)
    tz, s0, s1, d = HOME[sym]
    rows = leg_rows(M, tz, s0, s1, d, "A1 foreign-home leg")
    rows += leg_rows(M, US[0], US[1], US[2], -d, "A2 US-home leg")
    return ("A", sym, rows)


def task_lag(_):
    G, E = R6.load_min("GOLD"), R6.load_min("EURUSD")
    _, gi, ei = np.intersect1d(G["t"], E["t"], return_indices=True)
    t = G["t"][gi]
    lg, le = np.log(G["c"][gi]), np.log(E["c"][ei])
    five = np.r_[np.full(5, False), (t[5:] - t[:-5]) == np.timedelta64(5, "m")]
    rG = np.where(five, lg - np.r_[np.full(5, np.nan), lg[:-5]], np.nan)
    rE = np.where(five, le - np.r_[np.full(5, np.nan), le[:-5]], np.nan)
    sdG = pd.Series(rG).rolling(7200, min_periods=5000).std().shift(1).to_numpy()
    sdE = pd.Series(rE).rolling(7200, min_periods=5000).std().shift(1).to_numpy()
    zG, zE = rG / sdG, rE / sdE
    mins = (pd.DatetimeIndex(t).hour * 60 + pd.DatetimeIndex(t).minute).to_numpy()
    ok_time = (mins >= 180) & (mins <= 945)
    up = ok_time & (zE >= 2.5) & (zG <= 0.5)
    dn = ok_time & (zE <= -2.5) & (zG >= -0.5)
    cand = np.flatnonzero(up | dn)
    gt = G["t"]
    rows = []
    for H in (5, 15):
        gc = G["c"]
        mvH = np.full(len(gc), np.nan)
        okH = np.r_[np.full(H, False), (gt[H:] - gt[:-H]) == np.timedelta64(H, "m")]
        mvH[okH] = gc[H:][okH[H:]] - gc[:-H][okH[H:]]
        sdH = pd.Series(mvH).rolling(7200, min_periods=5000).std().shift(1).to_numpy()
        free = -1
        for k in cand:
            g = gi[k]
            a = g + 1
            if a <= free or a + H >= len(gt):
                continue
            if gt[a] - gt[g] != np.timedelta64(1, "m"):
                continue
            b = int(np.searchsorted(gt, gt[a] + np.timedelta64(H, "m")))
            if b >= len(gt) or gt[b] - gt[a] > np.timedelta64(H + 5, "m"):
                continue
            sig = sdH[g]
            if not (np.isfinite(sig) and sig > 0):
                continue
            d = 1 if up[k] else -1
            rows.append((np.datetime64(pd.Timestamp(gt[a]).normalize()), f"B hold {H} min", R14.trade(G, a, b, d, sig)))
            free = b
    return ("B", "GOLD", rows)


def run(task):
    kind, arg = task
    return task_home(arg) if kind == "A" else task_lag(arg)


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(4) as pool:
        res = pool.map(run, [("A", s) for s in HOME] + [("B", None)])
    A = {sym: rows for k, sym, rows in res if k == "A"}
    B = {sym: rows for k, sym, rows in res if k == "B"}
    L = ["ROUND 16 - home-currency time of day (Ranaldo), gold catching up with the dollar (plan: results/ROUND16_PLAN.md)",
         "$ = R x $33; R = profit / sigma, stop 2 sigma.", ""]
    pa = R14.report(L, "A. HOME-CURRENCY TIME OF DAY (6 pairs)", ["A1 foreign-home leg", "A2 US-home leg"], A, PER, 4, True,
                    False)
    pb = R14.report(L, "B. GOLD CATCHING UP WITH EURUSD (5-minute z >= 2.5, gold z <= 0.5)", ["B hold 5 min", "B hold 15 min"],
                    B, PER, 4, False, False)
    allp = pa + pb
    L.append(f"PASSES: {len(allp)} -> {', '.join(allp) if allp else 'none'}")
    L.append(f"(run time {time.time() - t0:.0f} s)")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
