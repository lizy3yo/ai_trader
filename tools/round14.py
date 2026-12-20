"""Round 14: month-end London 4 pm fix hedging flow (FX majors) and the crypto funding-settlement hour (BTC, ETH).

Plan (written before any result): results/ROUND14_PLAN.md
    python tools/round14.py   ->  results/round14/results.txt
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

OUT = ROOT / "results/round14"
EXT = ROOT / "data/crypto_ext"
DOLLARS = 33.0
FX = {"EURUSD": ("EU50Cash", -1), "GBPUSD": ("UK100Cash", -1), "USDJPY": ("JP225Cash", 1), "AUDUSD": ("AUS200Cash", -1),
      "NZDUSD": ("AUS200Cash", -1), "USDCHF": ("EU50Cash", 1), "USDCAD": ("CA60Cash", 1)}   # +1 = USD is the base currency
WIN = {"W1": ((10, 0), (16, 0), 1), "W2": ((14, 0), (16, 0), 1), "W3": ((16, 5), (20, 30), -1)}
A_PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
C_PER = {"BUILD": ("2020-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}


def local_clock(t_ny, tz):
    idx = pd.DatetimeIndex(t_ny).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert(tz)
    return idx.tz_localize(None)


class Clock:
    """Exact-minute lookup on a local clock (NaT minutes dropped)."""

    def __init__(self, t_ny, tz):
        loc = local_clock(t_ny, tz)
        ok = ~loc.isna()
        self.pos = np.flatnonzero(ok)
        self.ns = loc[ok].asi8
        self.date = loc[ok].normalize()

    def at(self, ts, tol_min=5):
        v = pd.Timestamp(ts).value
        k = int(np.searchsorted(self.ns, v))
        if k < len(self.ns) and self.ns[k] - v <= tol_min * 60 * 10 ** 9:
            return int(self.pos[k])
        return None


def window_moves(M, clk, days, start, end):
    """Price move open(start) -> open(end) for each day (NaN when missing)."""
    out = np.full(len(days), np.nan)
    for k, d in enumerate(days):
        a = clk.at(d + pd.Timedelta(hours=start[0], minutes=start[1]))
        b = clk.at(d + pd.Timedelta(hours=end[0], minutes=end[1]))
        if a is not None and b is not None and b > a:
            out[k] = M["o"][b] - M["o"][a]
    return out


def trade(M, a, b, d, sig):
    o, h, l, c, sp = M["o"], M["h"], M["l"], M["c"], M["sp"]
    px = o[a] + sp[a] if d > 0 else o[a]
    stop = px - 2 * sig if d > 0 else px + 2 * sig
    xp, _, _ = R7.exit_idx(o, h, l, c, sp, d, a, stop, None, b - 1)
    return d * (xp - px) / sig


# ------------------------------------------------------------------ A. month-end fix
def index_series(stem):
    """XM index CFD 1-hour closes on the London clock (used only as a signal)."""
    d = pd.read_csv(ROOT / f"data/{stem.lower()}_h1.csv", parse_dates=["time"])
    lon = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("Europe/London")
    s = pd.Series(d.close.to_numpy(float), index=lon.dt.tz_localize(None).to_numpy())
    return s[~s.index.isna()].sort_index()


def last_close(s, t):
    k = int(s.index.searchsorted(t)) - 1        # last bar that OPENED before t (closed by t for 1-hour bars ending <= t)
    k -= 1 if k >= 0 and s.index[k] + pd.Timedelta(hours=1) > t else 0
    if k < 0 or t - s.index[k] > pd.Timedelta(days=4):
        return np.nan
    return s.iloc[k]


def task_fix(args):
    sym, fo, us = args
    M = R6.load_min(sym)
    clk = Clock(M["t"], "Europe/London")
    days = pd.DatetimeIndex(np.unique(clk.date))
    has16 = np.array([clk.at(d + pd.Timedelta(hours=16), tol_min=0) is not None for d in days])
    tdays = days[has16]
    lbd = pd.Series(tdays, index=tdays.to_period("M")).groupby(level=0).max()
    sign_usd = FX[sym][1]
    # signal at 09:00 London on each LBD, from the previous LBD 09:00
    sig_by = {}
    prev = None
    for per, day in lbd.items():
        t9 = day + pd.Timedelta(hours=9)
        cur = (last_close(fo, t9), last_close(us, t9))
        if prev is not None and all(np.isfinite(prev)) and all(np.isfinite(cur)):
            sig_by[per] = (cur[0] / prev[0] - 1) - (cur[1] / prev[1] - 1)
        prev = cur
    rows = []
    for w, (s0, s1, flip) in WIN.items():
        mv = window_moves(M, clk, tdays, s0, s1)
        for per, day in lbd.items():
            if per not in sig_by or day >= tdays[-1]:
                continue
            k = tdays.get_loc(day)
            hist = mv[max(0, k - 60):k]
            hist = hist[np.isfinite(hist)]
            if len(hist) < 40:
                continue
            sig = hist.std(ddof=1)
            a = clk.at(day + pd.Timedelta(hours=s0[0], minutes=s0[1]))
            b = clk.at(day + pd.Timedelta(hours=s1[0], minutes=s1[1]))
            if a is None or b is None or b <= a or not sig > 0:
                continue
            s = sig_by[per]
            usd_up = 1 if s > 0 else -1
            d = usd_up * sign_usd * flip
            rows.append((np.datetime64(day), w, abs(s), trade(M, a, b, d, sig)))
    return ("A", sym, rows, len(sig_by))


# ------------------------------------------------------------------ C. funding settlement hour
def task_fund(sym):
    stem = {"BTCUSD": "btcusdt", "ETHUSD": "ethusdt"}[sym]
    f = pd.read_csv(EXT / f"funding_binance_{stem}.csv", parse_dates=["time_utc"]).set_index("time_utc").funding_rate
    vals = f.to_numpy()
    rank = np.full(len(vals), np.nan)
    for i in range(270, len(vals)):
        rank[i] = np.mean(vals[i - 270:i] < vals[i])
    rk = pd.Series(rank, index=f.index)
    M = R6.load_min(sym)
    clk = Clock(M["t"], "UTC")
    days = pd.DatetimeIndex(np.unique(clk.date))
    days = days[days >= "2019-12-01"]
    rows = []
    for hour in (8, 16):
        for c, (s0, s1) in (("C1", (-60, 0)), ("C2", (0, 60))):
            starts = [d + pd.Timedelta(hours=hour, minutes=s0) for d in days]
            mv = np.full(len(days), np.nan)
            ab = []
            for k, ts in enumerate(starts):
                a = clk.at(ts, 2)
                b = clk.at(ts + pd.Timedelta(minutes=s1 - s0), 2)
                ab.append((a, b))
                if a is not None and b is not None and b > a:
                    mv[k] = M["o"][b] - M["o"][a]
            for k, d in enumerate(days):
                a, b = ab[k]
                T = d + pd.Timedelta(hours=hour)
                prev_print = T - pd.Timedelta(hours=8)
                if a is None or b is None or b <= a or prev_print not in rk.index:
                    continue
                r = rk.at[prev_print]
                hist = mv[max(0, k - 60):k]
                hist = hist[np.isfinite(hist)]
                if not np.isfinite(r) or len(hist) < 40:
                    continue
                sig = hist.std(ddof=1)
                if not sig > 0:
                    continue
                for q in (0.80, 0.90):
                    if r >= q:
                        dd = -1 if c == "C1" else 1
                    elif r <= 1 - q:
                        dd = 1 if c == "C1" else -1
                    else:
                        continue
                    rows.append((np.datetime64(d), f"{c} q{q:.2f}", hour, trade(M, a, b, dd, sig)))
    return ("C", sym, rows, 0)


# ------------------------------------------------------------------ stats
def pst(dates, R, a, b):
    dates = np.asarray(dates, "datetime64[ns]")
    R = np.asarray(R, float)
    m = (dates >= np.datetime64(a)) & (dates < np.datetime64(b)) & np.isfinite(R)
    if m.sum() < 3:
        return {"n": int(m.sum())}
    s = pd.Series(R[m], index=pd.DatetimeIndex(dates[m]))
    day = s.groupby(s.index.normalize()).sum()
    td = day.mean() / (day.std(ddof=1) / np.sqrt(len(day))) if day.std(ddof=1) > 0 else 0.0
    yr = s.groupby(s.index.year).sum()
    mo = s.groupby(s.index.to_period("M")).sum()
    nmo = len(pd.period_range(a, pd.Timestamp(b) - pd.Timedelta(days=1), freq="M"))
    return {"n": int(m.sum()), "avg": float(R[m].mean()), "td": float(td), "yrs_up": int((yr > 0).sum()), "yrs": len(yr),
            "mo_up": float((mo > 0).mean()), "usd_mo": float(R[m].sum() * DOLLARS / nmo)}


def fmt(st):
    if st["n"] < 3:
        return f"n {st['n']:4d}"
    return (f"n {st['n']:4d} avg {st['avg']:+.3f}R day-t {st['td']:+5.2f} yrs up {st['yrs_up']}/{st['yrs']} months up "
            f"{st['mo_up']:.0%} = ${st['avg'] * DOLLARS:+6.2f}/trade ${st['usd_mo']:+6.1f}/mo")


def gate(per, st, yrs_need, coins=None):
    if st["n"] < 3:
        return False
    if per == "BUILD":
        ok = st["n"] >= 250 and st["avg"] >= 0.05 and st["td"] >= 3 and st["yrs_up"] >= yrs_need
        return ok and (coins is None or all(c["n"] >= 3 and c["avg"] > 0 for c in coins))
    if per == "CHECK":
        return st["avg"] >= 0.03 and st["td"] >= 1.5
    return st["avg"] > 0.03 and st["td"] >= 2 and st["mo_up"] >= 0.5


def report(L, title, cfgs, data, PER, yrs_need, per_market, need_all_markets):
    """data: {market: [(date, cfg, R)]}"""
    L.append(title)
    passes = []
    for cfg in cfgs:
        ok_prev = True
        L.append(f"  {cfg}")
        for per, (a, b) in PER.items():
            if per == "EXAM" and not ok_prev:
                L.append("    EXAM : not shown (failed BUILD or CHECK)")
                break
            D, Rr = [], []
            sub = {}
            for mkt, rows in data.items():
                dd = [r[0] for r in rows if r[1] == cfg]
                rr = [r[2] for r in rows if r[1] == cfg]
                sub[mkt] = pst(dd, rr, a, b)
                D += dd
                Rr += rr
            st = pst(D, Rr, a, b)
            ok = gate(per, st, yrs_need, list(sub.values()) if need_all_markets else None)
            ok_prev = ok_prev and ok
            L.append(f"    {per:5} pooled {fmt(st)} -> {'pass' if ok else 'fail'}")
            if per_market:
                for mkt, s in sub.items():
                    L.append(f"           {mkt:6} {fmt(s)}")
        if ok_prev:
            passes.append(cfg)
    L.append("")
    return passes


def run(task):
    kind, arg = task
    return task_fix(arg) if kind == "A" else task_fund(arg)


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    idx = {stem: index_series(stem) for stem in {v[0] for v in FX.values()} | {"US500Cash"}}
    tasks = [("A", (s, idx[FX[s][0]], idx["US500Cash"])) for s in FX] + [("C", s) for s in ("BTCUSD", "ETHUSD")]
    with Pool(4) as pool:
        res = pool.map(run, tasks)
    A = {sym: rows for k, sym, rows, _ in res if k == "A"}
    C = {sym: rows for k, sym, rows, _ in res if k == "C"}
    n_sig = {sym: n for k, sym, _, n in res if k == "A"}
    L = ["ROUND 14 - month-end London fix hedging flow, crypto funding-settlement hour (plan: results/ROUND14_PLAN.md)",
         f"$ = R x ${DOLLARS:.0f}; R = profit / sigma (sd of the same window over the previous 60 days), stop 2 sigma.", ""]
    # A: expand thresholds
    Ad = {}
    for sym, rows in A.items():
        Ad[sym] = [(d, f"{w} thr0", r) for d, w, s, r in rows] + [(d, f"{w} thr1%", r) for d, w, s, r in rows if s >= 0.01]
    cfgA = [f"{w} {t}" for w in WIN for t in ("thr0", "thr1%")]
    L.append(f"month-end signals available per pair: {n_sig}")
    pa = report(L, "A. MONTH-END 4 PM LONDON FIX (W1 10:00-16:00, W2 14:00-16:00, W3 16:05-20:30 reversal)", cfgA, Ad,
                A_PER, 4, True, False)
    Cd = {}
    for sym, rows in C.items():
        Cd[sym] = [(d, cfg, r) for d, cfg, hour, r in rows]
    cfgC = [f"{c} q{q:.2f}" for c in ("C1", "C2") for q in (0.80, 0.90)]
    pc = report(L, "C. FUNDING-SETTLEMENT HOUR (08:00 / 16:00 UTC; C1 the hour before, C2 the hour after)", cfgC, Cd,
                C_PER, 2, True, True)
    allp = pa + pc
    L.append(f"PASSES: {len(allp)} -> {', '.join(allp) if allp else 'none'}")
    L.append(f"(run time {time.time() - t0:.0f} s)")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
