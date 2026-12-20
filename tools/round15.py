"""Round 15: FX cross-sectional momentum, 10-market time-series momentum (monthly), gold around the London auctions.

Plan (written before any result): results/ROUND15_PLAN.md
    python tools/round15.py   ->  results/round15/results.txt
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

OUT = ROOT / "results/round15"
DOLLARS = 33.0
PAIRS = {"EURUSD": ("EUR", 1), "GBPUSD": ("GBP", 1), "AUDUSD": ("AUD", 1), "NZDUSD": ("NZD", 1),
         "USDJPY": ("JPY", -1), "USDCHF": ("CHF", -1), "USDCAD": ("CAD", -1)}
MARKETS = list(PAIRS) + ["GOLD", "BTCUSD", "ETHUSD"]
CRYPTO = {"BTCUSD", "ETHUSD"}
PER = {"BUILD": ("2017-01", "2022-12"), "CHECK": ("2023-01", "2024-12"), "EXAM": ("2025-01", "2026-11")}


# ------------------------------------------------------------------ monthly engine (A, B)
class Mkt:
    def __init__(self, sym):
        d = R9.load_h1(sym)
        self.sym = sym
        self.t = d.index.to_numpy()
        self.o, self.h, self.l, self.c, self.sp = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))
        g = d.groupby(d.index.normalize())
        D = pd.DataFrame({"h": g.high.max(), "l": g.low.min(), "c": g.close.last()})
        pc = D.c.shift(1)
        tr = np.maximum(D.h - D.l, np.maximum((D.h - pc).abs(), (D.l - pc).abs()))
        self.atr = tr.rolling(20).mean().shift(1)          # known at the start of each NY date
        self.info = R7.swap_info(sym)

    def idx_at(self, ts, tol_h=2):
        k = int(np.searchsorted(self.t, np.datetime64(ts)))
        if k < len(self.t) and self.t[k] - np.datetime64(ts) <= np.timedelta64(tol_h, "h"):
            return k
        return None

    def liq(self, i, d):
        return self.o[i] if d > 0 else self.o[i] + self.sp[i]


def month_ends():
    t = R9.load_h1("EURUSD").index
    noon = t[t.hour == 12]
    s = pd.Series(noon, index=noon.to_period("M"))
    return s.groupby(level=0).max()


def run_leg(m, ends, signs):
    """signs: {period: +1/-1/0} decided at that month-end. Returns {period: P&L in R for the month that starts there}."""
    per = list(ends.index)
    E = [m.idx_at(ends[p]) for p in per]
    pnl = {p: 0.0 for p in per}
    pos = None      # (d, px, stop, dist, entry index)

    def value(i, d, px, e):
        return d * (m.liq(i, d) - px) + R7.swap_cost(m.sym, m.info, d, m.t[e], m.t[i], px)

    for k, p in enumerate(per[:-1]):
        e, e_next = E[k], E[k + 1]
        if e is None or e_next is None:
            continue
        w = signs.get(p, 0)
        v_start = 0.0
        if pos is not None and pos[0] != w:
            d, px, stop, dist, e0 = pos
            pnl[p] += value(e, d, px, e0) / dist - pos_mark[0]
            pos = None
        if pos is not None:
            v_start = pos_mark[0]
        if pos is None and w != 0:
            day = pd.Timestamp(m.t[e]).normalize()
            atr = m.atr.get(day, np.nan)
            if np.isfinite(atr) and atr > 0:
                dist = 3 * atr
                px = m.o[e] + m.sp[e] if w > 0 else m.o[e]
                pos = (w, px, px - dist if w > 0 else px + dist, dist, e)
                v_start = 0.0
        if pos is None:
            continue
        d, px, stop, dist, e0 = pos
        seg = slice(e, e_next)
        hit = (m.l[seg] <= stop) if d > 0 else (m.h[seg] + m.sp[seg] >= stop)
        if hit.any():
            j = e + int(np.argmax(hit))
            xp = (stop if j == e0 else min(stop, m.o[j])) if d > 0 else (stop if j == e0 else max(stop, m.o[j] + m.sp[j]))
            final = (d * (xp - px) + R7.swap_cost(m.sym, m.info, d, m.t[e0], m.t[j], px)) / dist
            pnl[p] += final - v_start
            pos = None
            continue
        mark = value(e_next, d, px, e0) / dist
        pnl[p] += mark - v_start
        pos_mark[0] = mark
    return pnl


pos_mark = [0.0]


def leg_task(args):
    sym, ends, signs, weight = args
    pos_mark[0] = 0.0
    m = Mkt(sym)
    out = run_leg(m, ends, signs)
    return sym, {p: v * weight for p, v in out.items()}


def formation(ends):
    """Log return over each month for every market, measured on the close before each month-end bar."""
    px = {}
    for sym in MARKETS:
        d = R9.load_h1(sym)
        t = d.index.to_numpy()
        vals = {}
        for p, ts in ends.items():
            k = int(np.searchsorted(t, np.datetime64(ts))) - 1
            if k >= 0 and np.datetime64(ts) - t[k] <= np.timedelta64(4, "D"):
                vals[p] = d.close.iloc[k]
        px[sym] = pd.Series(vals)
    return pd.DataFrame(px)


def mstats(s, a, b):
    s = s[(s.index >= pd.Period(a, "M")) & (s.index <= pd.Period(b, "M"))]
    if len(s) < 3:
        return {"n": len(s)}
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if s.std(ddof=1) > 0 else 0.0
    yr = s.groupby(s.index.year).sum()
    eq = s.cumsum()
    return {"n": len(s), "mean": s.mean(), "t": t, "yrs_up": int((yr > 0).sum()), "yrs": len(yr), "mo_up": (s > 0).mean(),
            "dd": float((eq - np.maximum(eq.cummax(), 0)).min())}


def mfmt(st):
    if st["n"] < 3:
        return f"months {st['n']}"
    return (f"months {st['n']:3d} mean {st['mean']:+.3f}R t {st['t']:+5.2f} yrs up {st['yrs_up']}/{st['yrs']} months up "
            f"{st['mo_up']:.0%} = ${st['mean'] * DOLLARS:+6.1f}/mo, worst drop ${st['dd'] * DOLLARS:6.0f}")


def mgate(per, st):
    if st["n"] < 3:
        return False
    if per == "BUILD":
        return st["mean"] > 0 and st["t"] >= 2 and st["yrs_up"] >= 4
    if per == "CHECK":
        return st["mean"] > 0 and st["t"] >= 1
    return st["mean"] > 0 and st["mo_up"] >= 0.5


# ------------------------------------------------------------------ C. gold auctions (minute data)
C_WIN = {"C1 short 14:00-15:00": ((14, 0), (15, 0), -1), "C2 long 15:00-16:00": ((15, 0), (16, 0), 1),
         "C3 short 10:00-10:30": ((10, 0), (10, 30), -1), "C4 long 10:30-11:30": ((10, 30), (11, 30), 1)}


def gold_task(_):
    M = R6.load_min("GOLD")
    clk = R14.Clock(M["t"], "Europe/London")
    days = pd.DatetimeIndex(np.unique(clk.date))
    days = days[days >= "2016-09-01"]
    rows = []
    for name, (s0, s1, d) in C_WIN.items():
        mv = R14.window_moves(M, clk, days, s0, s1)
        for k, day in enumerate(days):
            if not np.isfinite(mv[k]):
                continue
            hist = mv[max(0, k - 60):k]
            hist = hist[np.isfinite(hist)]
            if len(hist) < 40:
                continue
            sig = hist.std(ddof=1)
            a = R14.Clock.at(clk, day + pd.Timedelta(hours=s0[0], minutes=s0[1]))
            b = R14.Clock.at(clk, day + pd.Timedelta(hours=s1[0], minutes=s1[1]))
            if a is None or b is None or b <= a or not sig > 0:
                continue
            rows.append((np.datetime64(day), name, R14.trade(M, a, b, d, sig)))
    return rows


def run(task):
    kind, arg = task
    return (kind, leg_task(arg)) if kind == "leg" else (kind, gold_task(arg))


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    ends = month_ends()
    ends = ends[ends.index >= pd.Period("2015-06", "M")]
    F = formation(ends)
    lr = np.log(F)
    cfgs, tasks = [], []
    # A. cross-sectional momentum
    for L in (1, 3, 12):
        name = f"A XS momentum L{L}"
        cfgs.append(name)
        cur = pd.DataFrame({ccy: sgn * (lr[p] - lr[p].shift(L)) for p, (ccy, sgn) in PAIRS.items()})
        cur["USD"] = 0.0
        signs = {p: {} for p in PAIRS}
        for per, row in cur.iterrows():
            if row.drop("USD").isna().any():
                continue
            order = row.sort_values(ascending=False).index.tolist()
            w = {c: 0 for c in order}
            for c in order[:2]:
                w[c] = 1
            for c in order[-2:]:
                w[c] = -1
            for p, (ccy, sgn) in PAIRS.items():
                signs[p][per] = w[ccy] * sgn
        for p in PAIRS:
            tasks.append(("leg", (p, ends, signs[p], 0.25, name)))
    # B. time-series momentum
    for L in (3, 12):
        name = f"B TS momentum L{L}"
        cfgs.append(name)
        for sym in MARKETS:
            r = lr[sym] - lr[sym].shift(L)
            sg = {}
            for per, v in r.items():
                if not np.isfinite(v):
                    continue
                s = 1 if v > 0 else -1
                if sym in CRYPTO and s < 0:
                    s = 0
                sg[per] = s
            tasks.append(("leg", (sym, ends, sg, 0.10, name)))
    jobs = [("leg", a[:4]) for _, a in tasks] + [("gold", None)]
    with Pool(6) as pool:
        res = pool.map(run, jobs)
    L_ = ["ROUND 15 - FX cross-sectional momentum, 10-market time-series momentum, gold London auctions "
          "(plan: results/ROUND15_PLAN.md)", f"$ = R x ${DOLLARS:.0f}.", ""]
    port = {c: pd.Series(0.0, index=ends.index) for c in cfgs}
    legs = {c: {} for c in cfgs}
    for (_, a), (kind, out) in zip(tasks, res[:-1]):
        sym, pn = out
        s = pd.Series(pn).reindex(ends.index).fillna(0.0)
        port[a[4]] = port[a[4]].add(s, fill_value=0.0)
        legs[a[4]][sym] = s
    passes = []
    L_.append("A / B. MONTHLY PORTFOLIOS (monthly sum of R; gate on the portfolio)")
    for c in cfgs:
        L_.append(f"  {c}")
        ok_all = True
        for per, (a, b) in PER.items():
            if per == "EXAM" and not ok_all:
                L_.append("    EXAM : not shown (failed BUILD or CHECK)")
                break
            st = mstats(port[c], a, b)
            ok = mgate(per, st)
            ok_all = ok_all and ok
            L_.append(f"    {per:5} {mfmt(st)} -> {'pass' if ok else 'fail'}")
            if per == "BUILD":
                L_.append("           legs (sum of R, BUILD): " + ", ".join(
                    f"{s} {v[(v.index >= pd.Period(a, 'M')) & (v.index <= pd.Period(b, 'M'))].sum():+.2f}" for s, v in legs[c].items()))
        if ok_all:
            passes.append(c)
    L_.append("")
    gold_rows = res[-1][1]
    Gd = {"GOLD": [(d, n, r) for d, n, r in gold_rows]}
    C_PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
    passes += R14.report(L_, "C. GOLD AROUND THE LONDON AUCTIONS (AM 10:30, PM 15:00 London)", list(C_WIN), Gd, C_PER, 4,
                         False, False)
    L_.append(f"PASSES: {len(passes)} -> {', '.join(passes) if passes else 'none'}")
    L_.append(f"(run time {time.time() - t0:.0f} s)")
    txt = "\n".join(L_)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
