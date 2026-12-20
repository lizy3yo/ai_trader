"""YouTube hunt batch 20 (2026-11-26). Plan: results/yt_hunt/batch20_PLAN.md (written before testing).

  python tools/yt_batch20_test.py    -> results/yt_hunt/batch20_results.txt + batch20_results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch6_test as B6         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say = B1.say
MK = E.MARKETS
FX = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]


# ------------------------------------------------------------------ 1 Coppock curve timing on SPY
def wma(x, n):
    w = np.arange(1, n + 1)
    return x.rolling(n).apply(lambda v: (v * w).sum() / w.sum(), raw=True)


def coppock(start="1993-01-01", cost=0.0005):
    spy = B1.etf("SPY").AClose
    bil = B1.etf("BIL").AClose
    m = spy.resample("ME").last()
    cop = wma(100 * (m / m.shift(14) - 1) + 100 * (m / m.shift(11) - 1), 10)
    sig = (cop > cop.rolling(10).mean()).astype(float)
    d = spy.pct_change().fillna(0.0)
    bd = bil.reindex(spy.index).pct_change().fillna(0.0)
    pos = sig.reindex(spy.index, method="ffill").shift(1).fillna(0.0)      # decided at the month's last close
    sw = pos.diff().abs().fillna(0.0)
    dr = pos * d + (1 - pos) * bd - sw * cost
    first = sig.dropna().index[0]
    for s0 in (start, "2007-06-01"):
        s0 = max(pd.Timestamp(s0), first)
        r = dr[dr.index >= s0]
        eq = (1 + r).cumprod()
        bh = spy[spy.index >= s0]
        a, b = B1.stats_equity(eq), B1.stats_equity(bh / bh.iloc[0])
        ok = a[2] > b[2] and a[1] > b[1] and a[0] >= b[0] - 1
        inm = 100 * pos[pos.index >= s0].mean()
        say(f"   SPY {s0:%Y}-2026: Coppock timing {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f}, invested {inm:.0f}%"
            f" | hold {b[0]:.1f}%/yr, {b[1]:.0f}%, Sharpe {b[2]:.2f} -> {'PASS' if ok else 'fail'}")
        B1.RES[f"qsGods8F-9c_{s0:%Y}"] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2),
                                          "b_cagr": round(b[0], 2), "b_dd": round(b[1], 1), "b_sharpe": round(b[2], 2), "pass": bool(ok)}


# ------------------------------------------------------------------ 2 ZigZag channel trend
def zigzag(c, step):
    """Percent ZigZag on closes. Returns lists of (pivot index, price, confirmation index) for peaks and troughs."""
    peaks, troughs = [], []
    d, ext_i = 0, 0
    for i in range(1, len(c)):
        if d >= 0:
            if c[i] > c[ext_i]:
                ext_i = i
            elif c[i] <= c[ext_i] * (1 - step) and (d == 1 or i - ext_i > 0):
                peaks.append((ext_i, c[ext_i], i))
                d, ext_i = -1, i
                continue
        if d <= 0:
            if c[i] < c[ext_i]:
                ext_i = i
            elif c[i] >= c[ext_i] * (1 + step):
                troughs.append((ext_i, c[ext_i], i))
                d, ext_i = 1, i
    return peaks, troughs


def channel_dir(c, step, k=8):
    n = len(c)
    peaks, troughs = zigzag(c, step)
    out = np.zeros(n)
    ev = sorted([(conf, "p") for _, _, conf in peaks] + [(conf, "t") for _, _, conf in troughs])
    P, T = [], []
    pi = ti = 0
    cur = 0
    last = 0
    for conf, kind in ev:
        out[last:conf] = cur
        if kind == "p":
            P.append(peaks[pi]); pi += 1
        else:
            T.append(troughs[ti]); ti += 1
        if len(P) >= k and len(T) >= k:
            sp_ = np.polyfit([x[0] for x in P[-k:]], [x[1] for x in P[-k:]], 1)[0]
            st_ = np.polyfit([x[0] for x in T[-k:]], [x[1] for x in T[-k:]], 1)[0]
            if sp_ > 0 and st_ > 0:
                cur = 1
            elif sp_ < 0 and st_ < 0:
                cur = -1
        last = conf
    out[last:] = cur
    return out


def zz_rows(B, step, use_filter=True, look=72):
    c, a, n = B["c"], B["atr"], B["n"]
    dirn = channel_dir(c, step)
    sig = []
    for i in range(look + 1, n - 1):
        if dirn[i] != 0 and dirn[i] != dirn[i - 1] and np.isfinite(a[i]):
            d = int(dirn[i])
            if use_filter and (c[i] - c[i - look]) * d > 0.5 * step * c[i]:
                continue
            sig.append((i, d, (lambda fp, x=a[i], dd=d: fp - dd * B6.NOSTOP * 2 * x), [], {}))
    flip_dn = np.r_[False, (dirn[1:] == -1) & (dirn[:-1] != -1)]
    flip_up = np.r_[False, (dirn[1:] == 1) & (dirn[:-1] != 1)]
    rows = B6.run_market_sar(B, sig, lambda d: flip_dn if d > 0 else flip_up)
    for r in rows:
        r["R"] *= B6.NOSTOP
        r["coin"] *= B6.NOSTOP
        r["market"] = B["m"]
        r["tf"] = "H1"
    return rows


def step_for(m, mult=1.0):
    base = 0.01 if m in FX else 0.05 if m == "BTCUSD" else 0.02
    return base * mult


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 20 - results (plan: results/yt_hunt/batch20_PLAN.md)\n")
    say("== 1 Coppock Curve timing on SPY: hold while the curve is above its 10-month average (Quantified Strategies)")
    coppock()
    say("\n== 2 ZigZag channel trend, always in, 72-hour chase filter (Trading Systems & Data Lab); R = 2 ATR at entry")
    for mult, lab in ((1.0, "step 1% FX / 2% gold+indices / 5% BTC"), (0.5, "half step")):
        for filt in (True, False):
            rows_fx, rows_all = [], []
            for m in MK:
                r = zz_rows(R23.load(m, "h1"), step_for(m, mult), filt)
                rows_all += r
                if m in FX:
                    rows_fx += r
            tag = f"{'filter' if filt else 'no filter'}, {lab}"
            B1.summarize(f"nOnMtJr87WY_fx_{mult}_{int(filt)}", rows_fx, f"7 FX majors H1, {tag}")
            B1.summarize(f"nOnMtJr87WY_all_{mult}_{int(filt)}", rows_all, f"11 markets H1, {tag}")
    (OUT / "batch20_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch20_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
