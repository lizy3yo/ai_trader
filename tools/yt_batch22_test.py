"""YouTube hunt batch 22 (2026-11-27). Plan: results/yt_hunt/batch22_PLAN.md (written before testing).

  python tools/yt_batch22_test.py    -> results/yt_hunt/batch22_results.txt + batch22_results.json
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
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say = B1.say


# ------------------------------------------------------------------ 1 Gold Concord
def gold_concord(days=5, need=4, concord=True):
    B = R23.load("GOLD", "h1")
    t = pd.DatetimeIndex(B["t"])
    g = pd.Series(B["c"], index=t)
    fx = {m: pd.Series(R23.load(m, "h1")["c"], index=pd.DatetimeIndex(R23.load(m, "h1")["t"])) for m in ("USDJPY", "EURUSD", "GBPUSD", "USDCHF", "AUDUSD")}
    fx = {m: s[~s.index.duplicated()].reindex(t, method="ffill") for m, s in fx.items()}
    cross = pd.DataFrame({"JPY": g * fx["USDJPY"], "EUR": g / fx["EURUSD"], "GBP": g / fx["GBPUSD"],
                          "CHF": g * fx["USDCHF"], "AUD": g / fx["AUDUSD"]})
    n_bars = days * 24
    if concord:
        up = (cross > cross.rolling(n_bars).max().shift(1)).sum(axis=1) >= need
        dn = (cross < cross.rolling(n_bars).min().shift(1)).sum(axis=1) >= need
    else:
        up = g > g.rolling(n_bars).max().shift(1)
        dn = g < g.rolling(n_bars).min().shift(1)
    up, dn = up.to_numpy(), dn.to_numpy()
    h, l, a, n = B["h"], B["l"], B["atr"], B["n"]
    ch_l = pd.Series(h).rolling(22).max().to_numpy() - 3 * a
    ch_s = pd.Series(l).rolling(22).min().to_numpy() + 3 * a + B["sp"]
    rows, busy = [], -1
    o, sp = B["o"], B["sp"]
    for i in range(n_bars + 30, n - 1):
        d = 1 if (up[i] and not up[i - 1]) else -1 if (dn[i] and not dn[i - 1]) else 0
        if not d or i + 1 <= busy or not np.isfinite(a[i]):
            continue
        fi = i + 1
        fp = o[fi] + (sp[fi] if d > 0 else 0.0)
        stop = fp - d * 3 * a[i]
        R, ex = L.walk_custom(B, fi, d, fp, stop, None, [], False, n - 1, ch_l if d > 0 else ch_s)
        if np.isfinite(R):
            rows.append({"ny": t[fi], "dir": d, "R": R, "market": "GOLD", "tf": "H1", "coin": L.coin_matched(B, fi, ex, abs(fp - stop))})
            busy = ex
    return rows


# ------------------------------------------------------------------ 2 opening candle fade
def candle_fade(B):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    d1 = R23.load(B["m"], "d1")
    da = pd.Series(d1["atr"], index=pd.DatetimeIndex(d1["t"]).normalize() + pd.Timedelta(days=1))   # yesterday's ATR (NY 17:00 label)
    da = da[~da.index.duplicated()]
    rows = []
    for dte, ix in pd.Series(np.arange(n), index=t.normalize()).groupby(level=0):
        ix = ix.to_numpy()
        mm = mins[ix]
        first = ix[mm == 570]
        ends = ix[mm + 15 <= 955]
        if not len(first) or not len(ends):
            continue
        j = int(first[0])
        atr_d = da.asof(dte) if len(da) else np.nan
        rng = h[j] - l[j]
        if not np.isfinite(atr_d) or rng <= 0.25 * atr_d or c[j] == o[j]:
            continue
        d = 1 if c[j] < o[j] else -1
        lim = l[j] if d > 0 else h[j]
        tgt_dist = 0.382 * rng
        end = int(ends.max())
        for k in ix[(mm >= 585) & (mm < 660)]:
            k = int(k)
            fill = (l[k] <= lim) if d > 0 else (h[k] + sp[k] >= lim)
            if not fill:
                continue
            fp = min(lim, o[k] + sp[k]) if d > 0 else max(lim, o[k])
            stop = fp - d * 2 * tgt_dist
            R, ex = L.walk_custom(B, k, d, fp, stop, None, [(fp + d * tgt_dist, 1.0)], False, end)
            if np.isfinite(R):
                rows.append({"ny": t[k], "dir": d, "R": R, "market": B["m"], "tf": "M15", "coin": L.coin_matched(B, k, ex, abs(fp - stop))})
            break
    return rows


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 22 - results (plan: results/yt_hunt/batch22_PLAN.md)\n")
    say("== 1 Gold Concord: gold in 4 of 5 other currencies breaks its N-day high/low together -> trade gold, 3 ATR stop, chandelier trail")
    for days in (5, 10):
        B1.summarize(f"_ILiB79RoVY_{days}", gold_concord(days), f"GOLD H1, {days}-day breakout in 4 of 5 currencies")
        B1.summarize(f"_ILiB79RoVY_{days}_usd", gold_concord(days, concord=False), f"GOLD H1, {days}-day breakout in dollars only (control)")
    say("\n== 2 15-minute opening candle fade: limit at the candle's far end, 38.2% target, stop 2x the target (Strix Systems)")
    rows = []
    for m in ("US100Cash", "US500Cash"):
        rows += candle_fade(R23.load(m, "m15"))
    B1.summarize("qDtlJZE3Bvo", rows, "US100 + US500 M15 2022-26")
    (OUT / "batch22_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch22_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
