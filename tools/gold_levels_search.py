"""Gold levels search (plan: results/GOLD_LEVELS_PLAN.md, written before any result).

  python tools/gold_levels_search.py build   -> results/goldlevels/configs.csv + trades.pkl (BUILD + CHECK printed)
  python tools/gold_levels_search.py exam    -> results/goldlevels/exam.txt (finalists.csv only; once)
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.scalp_search as S      # noqa: E402

OUT = ROOT / "results/goldlevels"
ECON = json.loads((ROOT / "data/gold_econ.json").read_text())
SWAP_L = ECON["swap_long_points"] * ECON["point"]      # price units per ounce per night (long)
SWAP_S = ECON["swap_short_points"] * ECON["point"]
HOLD = {15: 1440, 60: 5 * 1440, 240: 10 * 1440}


def fractals(h, l, k=3):
    n = len(h)
    sh = np.full(n, np.nan)
    sl = np.full(n, np.nan)
    for i in range(k, n - k):
        if h[i] == h[i - k:i + k + 1].max():
            sh[i] = h[i]
        if l[i] == l[i - k:i + k + 1].min():
            sl[i] = l[i]
    return sh, sl


def nights(t0, t1):
    """17:00 NY rollovers between two NY times; Wednesday's counts x3."""
    a = pd.Timestamp(t0) - pd.Timedelta(hours=17)
    b = pd.Timestamp(t1) - pd.Timedelta(hours=17)
    days = pd.date_range(a.normalize() + pd.Timedelta(days=1), b.normalize(), freq="D")
    return sum(3 if d.dayofweek == 3 else (0 if d.dayofweek >= 5 else 1) for d in days)   # roll at Wed 17:00 -> Thu label


def simulate(M, trades):
    """trades: list of (bar index i, dir, stop price, target price). Entry = next bar's first minute open."""
    o, h, l, c, sp, t = M["o"], M["h"], M["l"], M["c"], M["sp"], M["t"]
    st5 = M["start5"]
    n = len(o)
    out = []
    for i, d, stop, tgt in trades:
        if i + 1 >= len(st5):
            continue
        e = st5[i + 1]
        x = min(e + HOLD[M["tf"]], n - 1)
        px = o[e] + (sp[e] if d > 0 else 0.0)
        S_ = (px - stop) * d
        T_ = (tgt - px) * d
        if S_ <= 0 or T_ <= 0:
            continue
        if d > 0:
            adv = np.maximum.accumulate(px - l[e:x + 1])
            fav = np.maximum.accumulate(h[e:x + 1] - px)
        else:
            adv = np.maximum.accumulate(h[e:x + 1] + sp[e:x + 1] - px)
            fav = np.maximum.accumulate(px - l[e:x + 1] - sp[e:x + 1])
        js = np.searchsorted(adv, S_, side="left")
        jt = np.searchsorted(fav, T_, side="left")
        if js < len(adv) and js <= jt:
            k, pnl = e + js, -S_
        elif jt < len(fav):
            k, pnl = e + jt, T_
        else:
            k = x
            pnl = (c[x] - px) if d > 0 else (px - c[x] - sp[x])
        sw = nights(t[e], t[k]) * (SWAP_L if d > 0 else SWAP_S)
        out.append((t[e], d, (pnl + sw) / S_))
    return out


def f1_fib(M, zone, stop_mode, tgt_mode, trend2):
    h, l, c, o, a = M["h5"], M["l5"], M["c5"], M["o5"], M["atr5"]
    n = len(c)
    ema = pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy()
    d1 = pd.Series(c, index=pd.DatetimeIndex(M["t5"])).resample("1D").last().dropna()
    e50 = d1.ewm(span=50, adjust=False).mean()
    dside = np.sign(d1 - e50).shift(1).reindex(pd.DatetimeIndex(M["t5"]).normalize()).to_numpy()
    sh, sl = fractals(h, l)
    zlo, zhi = {"50-61.8": (0.5, 0.618), "38.2-61.8": (0.382, 0.618)}[zone]
    trades = []
    last_lo = last_hi = None          # (index, price) of the latest confirmed swing low / high
    state = None                      # active leg: (dir, L, H, armed)
    for i in range(3, n - 1):
        j = i - 3                     # fractal at j is confirmed at bar i
        if np.isfinite(sl[j]):
            if state and state[0] < 0 and state[3]:
                pass
            last_lo = (j, sl[j])
            if last_hi is not None and last_hi[0] < j and np.isfinite(a[i]) and last_hi[1] - sl[j] >= 1.5 * a[i]:
                state = (-1, last_hi[1], sl[j], True)          # down-leg: from high to low
        if np.isfinite(sh[j]):
            last_hi = (j, sh[j])
            if last_lo is not None and last_lo[0] < j and np.isfinite(a[i]) and sh[j] - last_lo[1] >= 1.5 * a[i]:
                state = (1, last_lo[1], sh[j], True)           # up-leg: from low to high
        if not state or not state[3] or not np.isfinite(a[i]):
            continue
        d, A, B, _ = state            # up: A = L, B = H ; down: A = H, B = L
        rng = abs(B - A)
        if d > 0:
            if l[i] < A:
                state = None
                continue
            z_top, z_bot = B - zlo * rng, B - zhi * rng
            ok_trend = c[i] > ema[i] and (not trend2 or dside[i] > 0)
            if l[i] <= z_top and l[i] >= B - 0.786 * rng and c[i] > o[i] and ok_trend:
                stop = (B - 0.786 * rng - 0.25 * a[i]) if stop_mode == "786" else (A - 0.25 * a[i])
                tgt = B if tgt_mode == "high" else B + 0.272 * rng
                trades.append((i, 1, stop, tgt))
                state = (d, A, B, False)
        else:
            if h[i] > A:
                state = None
                continue
            z_bot, z_top = B + zlo * rng, B + zhi * rng
            ok_trend = c[i] < ema[i] and (not trend2 or dside[i] < 0)
            if h[i] >= z_bot and h[i] <= B + 0.786 * rng and c[i] < o[i] and ok_trend:
                stop = (B + 0.786 * rng + 0.25 * a[i]) if stop_mode == "786" else (A + 0.25 * a[i])
                tgt = B if tgt_mode == "high" else B - 0.272 * rng
                trades.append((i, -1, stop, tgt))
                state = (d, A, B, False)
    return trades


def week_levels(M):
    t = pd.DatetimeIndex(M["t5"])
    wk = t.to_period("W-FRI")
    g = pd.DataFrame({"w": wk, "h": M["h5"], "l": M["l5"]}).groupby("w").agg(h=("h", "max"), l=("l", "min"))
    prev = g.shift(1)
    return prev.h.reindex(wk).to_numpy(), prev.l.reindex(wk).to_numpy()


def f2_reject(M, tgt_mode, trend):
    h, l, c, a = M["h5"], M["l5"], M["c5"], M["atr5"]
    ema = pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy()
    pwh, pwl = week_levels(M)
    lv = [(M["pdh5"], M["pdl5"]), (pwh, pwl)]
    trades = []
    busy = -1
    for i in range(1, len(c) - 1):
        if i <= busy or not np.isfinite(a[i]):
            continue
        mid = (h[i] + l[i]) / 2
        for hi_lv, lo_lv in lv:
            sup, res = lo_lv[i], hi_lv[i]
            if np.isfinite(sup) and l[i] <= sup - 0.1 * a[i] and c[i] > sup and c[i] > mid and (not trend or c[i] > ema[i]):
                stop = l[i] - 0.2 * a[i]
                r = c[i] - stop
                tgt = {"2R": c[i] + 2 * r, "3R": c[i] + 3 * r, "level": res}[tgt_mode]
                if tgt_mode == "level" and not (np.isfinite(res) and res - c[i] >= r):
                    continue
                trades.append((i, 1, stop, tgt))
                busy = i + 4
                break
            if np.isfinite(res) and h[i] >= res + 0.1 * a[i] and c[i] < res and c[i] < mid and (not trend or c[i] < ema[i]):
                stop = h[i] + 0.2 * a[i]
                r = stop - c[i]
                tgt = {"2R": c[i] - 2 * r, "3R": c[i] - 3 * r, "level": sup}[tgt_mode]
                if tgt_mode == "level" and not (np.isfinite(sup) and c[i] - sup >= r):
                    continue
                trades.append((i, -1, stop, tgt))
                busy = i + 4
                break
    return trades


def f3_retest(M, rr, trend):
    h, l, c, a = M["h5"], M["l5"], M["c5"], M["atr5"]
    ema = pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy()
    pdh, pdl = M["pdh5"], M["pdl5"]
    trades, pending = [], None
    for i in range(1, len(c) - 1):
        if not np.isfinite(a[i]):
            continue
        if pending:
            d, lvl, until = pending
            if i > until:
                pending = None
            elif d > 0 and l[i] <= lvl and c[i] > lvl:
                stop = lvl - a[i]
                trades.append((i, 1, stop, c[i] + rr * (c[i] - stop)))
                pending = None
                continue
            elif d < 0 and h[i] >= lvl and c[i] < lvl:
                stop = lvl + a[i]
                trades.append((i, -1, stop, c[i] - rr * (stop - c[i])))
                pending = None
                continue
        if pending is None and np.isfinite(pdh[i]):
            if c[i] > pdh[i] and c[i - 1] <= pdh[i] and (not trend or c[i] > ema[i]):
                pending = (1, pdh[i], i + 24)
            elif c[i] < pdl[i] and c[i - 1] >= pdl[i] and (not trend or c[i] < ema[i]):
                pending = (-1, pdl[i], i + 24)
    return trades


def configs():
    for zone in ("50-61.8", "38.2-61.8"):
        for sm in ("786", "swing"):
            for tm in ("high", "1.272"):
                for t2 in (False, True):
                    yield "fib_pullback", f"zone {zone} stop {sm} tgt {tm}{' +D1 trend' if t2 else ''}", (f1_fib, (zone, sm, tm, t2))
    for tm in ("2R", "3R", "level"):
        for tr in (False, True):
            yield "sr_reject", f"tgt {tm}{' +trend' if tr else ''}", (f2_reject, (tm, tr))
    for rr in (2.0, 3.0):
        for tr in (False, True):
            yield "break_retest", f"{rr:.0f}R{' +trend' if tr else ''}", (f3_retest, (rr, tr))


def run(periods=("build", "check"), only=None):
    rows, keep = [], {}
    for tf in (15, 60, 240):
        M = S.load("GOLD", tf)
        for fam, par, (fn, args) in configs():
            key = f"GOLD {tf}m {fam} {par}"
            if only is not None and key not in only:
                continue
            tr = simulate(M, fn(M, *args))
            if not tr:
                continue
            T = pd.DataFrame(tr, columns=["date", "dir", "R"])
            keep[key] = T
            for side in ("both", "long", "short"):
                x = T if side == "both" else T[T.dir == (1 if side == "long" else -1)]
                row = {"key": key, "tf": tf, "family": fam, "params": par, "side": side}
                for p in periods:
                    a, b = S.PERIODS[p]
                    y = x[(x.date >= a) & (x.date < b)]
                    for k, v in S.stats(y.R.to_numpy(), y.date.to_numpy()).items():
                        row[f"{p}_{k}"] = v
                rows.append(row)
        print(f"GOLD {tf}m done", flush=True)
    return pd.DataFrame(rows), keep


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        df, keep = run()
        df.to_csv(OUT / "configs.csv", index=False)
        g1 = df[(df.build_n >= 150) & (df.build_avg >= 0.10) & (df.build_td >= 3) & (df.build_yrs_pos >= 4)]
        g2 = g1[(g1.check_avg >= 0.05) & (g1.check_td >= 1.5)]
        print(f"configs {len(df)} | G1 {len(g1)} | G1+G2 {len(g2)}")
        cols = ["key", "side", "build_n", "build_avg", "build_td", "build_yrs_pos", "check_n", "check_avg", "check_td"]
        print("best by build t:")
        print(df[df.build_n >= 150].sort_values("build_td", ascending=False)[cols].head(15).round(3).to_string())
        print("G1+G2:")
        print(g2.sort_values("check_td", ascending=False)[cols].head(15).round(3).to_string())
    elif cmd == "exam":
        fin = pd.read_csv(OUT / "finalists.csv")
        df, keep = run(("build", "check", "exam"), only=set(fin.key))
        df = df.merge(fin, on=["key", "side"])
        cols = ["key", "side", "build_avg", "check_avg", "exam_n", "exam_avg", "exam_td", "exam_mo_pos"]
        txt = df[cols].round(3).to_string()
        print(txt)
        (OUT / "exam.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
