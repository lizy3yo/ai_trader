"""YouTube hunt batch 27 (2026-11-27). Plan: results/yt_hunt/batch27_PLAN.md (written before testing).

  python tools/yt_batch27_test.py    -> results/yt_hunt/batch27_results.txt + batch27_results.json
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
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


# ------------------------------------------------------------------ 1 VIX signals on SPY
def vix_rules():
    spy = B1.etf("SPY")
    vix = pd.read_csv(ROOT / "data/etf/vix_d1.csv", parse_dates=["Date"]).set_index("Date").Close.reindex(spy.index).ffill()
    c, h = spy.AClose.to_numpy(), spy.AHigh.to_numpy()
    v = vix.to_numpy()
    mid = pd.Series(v).rolling(10).mean()
    sd = pd.Series(v).rolling(10).std(ddof=0)
    a_sig = (v > (mid + 2 * sd)).to_numpy()
    hi20 = pd.Series(v).rolling(20).max().shift(1).to_numpy()
    b_sig = (v > hi20) & (R23.rsi(v, 5) > 65)
    ext = c > np.r_[np.nan, h[:-1]]

    def run(mask):
        out, i, n = [], 0, len(c)
        while i < n - 1:
            if mask[i]:
                j = i + 1
                while j < n - 1 and not ext[j]:
                    j += 1
                out.append(c[j] * 0.9995 / (c[i] * 1.0005) - 1)
                i = j + 1
                continue
            i += 1
        return np.array(out)

    rng = np.random.default_rng(9)
    for lab, mask in (("A: VIX above its 10-day upper Bollinger band", a_sig), ("B: VIX new 20-day high and RSI(5) > 65", b_sig)):
        r = run(mask)
        k, mu, tt = tstat(r)
        p = mask.mean()
        rand = np.array([run(rng.random(len(c)) < p).mean() for _ in range(300)])
        beat = 100 * np.mean(mu > rand)
        ok = tt >= 3 and mu > np.percentile(rand, 95)
        say(f"   SPY {lab}: {k} trades, win {100 * (r > 0).mean():.0f}%, avg {100 * mu:+.2f}%, t {tt:+.1f} | random entries same exit"
            f" {100 * rand.mean():+.2f}% (95th pct {100 * np.percentile(rand, 95):+.2f}%), rule beats {beat:.0f}% -> {'PASS' if ok else 'fail'}")
        B1.RES[f"SoqRHI5ldXs_{lab[0]}"] = {"trades": int(k), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2),
                                           "beats_random": round(beat), "pass": bool(ok)}


# ------------------------------------------------------------------ 2 regression slope + centre of gravity
def linreg_end(x, n):
    idx = np.arange(n)
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        y = x[i - n + 1:i + 1]
        b, a = np.polyfit(idx, y, 1)
        out[i] = a + b * (n - 1)
    return out


def cog(x, n=10):
    w = np.arange(1, n + 1)
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        y = x[i - n + 1:i + 1][::-1]                       # newest first
        s = y.sum()
        out[i] = -(w * y).sum() / s if s else np.nan
    return out


def slope_cog_rows(B):
    c, a, n = B["c"], B["atr"], B["n"]
    lr = linreg_end(c, 21)
    sl = (lr - np.r_[np.full(10, np.nan), lr[:-10]]) / 10
    sig = pd.Series(sl).rolling(10).mean().to_numpy()
    g = cog(c)
    e50 = L.ema(c, 50)
    up = (c > e50) & (sl > 0) & (g > np.r_[np.nan, g[:-1]])
    dn = (c < e50) & (sl < 0) & (g < np.r_[np.nan, g[:-1]])
    cross_dn = np.r_[False, (sl[1:] < sig[1:]) & (sl[:-1] >= sig[:-1])]
    cross_up = np.r_[False, (sl[1:] > sig[1:]) & (sl[:-1] <= sig[:-1])]
    sigs = []
    for i in range(60, n - 1):
        if not np.isfinite(a[i]):
            continue
        if up[i] and not up[i - 1]:
            sigs.append((i, 1, (lambda fp, x=a[i]: fp - B6.NOSTOP * 2 * x), [], {}))
        elif dn[i] and not dn[i - 1]:
            sigs.append((i, -1, (lambda fp, x=a[i]: fp + B6.NOSTOP * 2 * x), [], {}))
    rows = L.run_market(B, sigs, lambda d: cross_dn if d > 0 else cross_up)
    for r in rows:
        r["R"] *= B6.NOSTOP
        r["coin"] *= B6.NOSTOP
        r["market"] = B["m"]
        r["tf"] = "D1"
    return rows


# ------------------------------------------------------------------ 3 The Strat
def strat_rows(B):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    s = pd.Series(o, index=t)
    d_open = s.groupby(t.normalize()).transform("first").to_numpy()
    w_open = s.groupby(t.to_period("W")).transform("first").to_numpy()
    m_open = s.groupby(t.to_period("M")).transform("first").to_numpy()
    hh = pd.Series(h).rolling(20).max().to_numpy()
    ll = pd.Series(l).rolling(20).min().to_numpy()
    rows, busy = [], -1
    for i in range(25, n - 1):
        if i <= busy:
            continue
        if not (h[i] < h[i - 1] and l[i] > l[i - 1]):
            continue
        k = i + 1
        cu = c[i] > o[i] and c[i] > d_open[i] and c[i] > w_open[i] and c[i] > m_open[i]
        cd = c[i] < o[i] and c[i] < d_open[i] and c[i] < w_open[i] and c[i] < m_open[i]
        if cu and h[k] + sp[k] >= h[i]:
            d, fp, stop, tgt = 1, max(h[i], o[k] + sp[k]), l[i], hh[i]
        elif cd and l[k] <= l[i]:
            d, fp, stop, tgt = -1, min(l[i], o[k]), h[i] + sp[k], ll[i]
        else:
            continue
        risk = abs(fp - stop)
        if risk <= 0 or (tgt - fp) * d < risk:
            continue
        R, ex = L.walk_custom(B, k, d, fp, stop, None, [(tgt, 1.0)], False, min(k + 48, n - 1))
        if np.isfinite(R):
            rows.append({"ny": t[k], "dir": d, "R": R, "market": B["m"], "tf": "H1", "coin": L.coin_matched(B, k, ex, risk)})
            busy = ex
    return rows


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 27 - results (plan: results/yt_hunt/batch27_PLAN.md)\n")
    say("== 1 VIX spikes as S&P 500 buy signals, exit on a close above yesterday's high (Quantified Strategies)")
    vix_rules()
    say("\n== 2 Regression slope + centre of gravity trend, daily (Dutch Algotrading); R = 2 ATR at entry")
    rows = []
    for m in ("BTCUSD", "ETHUSD"):
        rows += slope_cog_rows(R23.load(m, "d1"))
    B1.summarize("xxXqTzVu7bw_crypto", rows, "BTC + ETH D1 (video)")
    rows = []
    for m in MK:
        rows += slope_cog_rows(R23.load(m, "d1"))
    B1.summarize("xxXqTzVu7bw_11", rows, "11 markets D1")
    say("\n== 3 The Strat: inside-bar break with hour/day/week/month continuity, target the 20-bar extreme (The Trading Guide)")
    rows = []
    for m in ("US500Cash", "US100Cash"):
        rows += strat_rows(R23.load(m, "h1"))
    B1.summarize("RNP18fVDZ54_idx", rows, "US500 + US100 H1")
    rows = []
    for m in MK:
        rows += strat_rows(R23.load(m, "h1"))
    B1.summarize("RNP18fVDZ54_11", rows, "11 markets H1")
    (OUT / "batch27_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch27_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
