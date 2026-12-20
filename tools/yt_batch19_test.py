"""YouTube hunt batch 19 (2026-11-26). Plan: results/yt_hunt/batch19_PLAN.md (written before testing).

  python tools/yt_batch19_test.py    -> results/yt_hunt/batch19_results.txt + batch19_results.json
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

OUT = ROOT / "results/yt_hunt"
say = B1.say
MK = E.MARKETS


def run_list(B, sigs, tf):
    """sigs: (sig_i, d, stop, targets, end, trail|None, exit_sig|None); market order next open; one position at a time."""
    rows, busy = [], -1
    o, sp, n = B["o"], B["sp"], B["n"]
    for s in sorted(sigs, key=lambda x: x[0]):
        i, d, stop, tg, end, trail, exs = s
        fi = i + 1
        if fi >= n or fi <= busy or fi > end:
            continue
        fp = o[fi] + (sp[fi] if d > 0 else 0.0)
        if callable(stop):
            stop = stop(fp)
        if callable(tg):
            tg = tg(fp)
        if not np.isfinite(stop) or (fp - stop) * d <= 0 or any((t - fp) * d <= 0 for t, _ in tg):
            continue
        R, ex = L.walk_custom(B, fi, d, fp, stop, exs, tg, False, end, trail)
        if np.isfinite(R):
            rows.append({"ny": pd.Timestamp(B["t"][fi]), "dir": d, "R": R, "market": B["m"], "tf": tf,
                         "coin": L.coin_matched(B, fi, ex, abs(fp - stop))})
            busy = ex
    return rows


# ------------------------------------------------------------------ 1 gold NY-open fade
def gold_fade(B, ema_n):
    c, o, a, n = B["c"], B["o"], B["atr"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    tfm = B["tf"]
    mins = (t.hour * 60 + t.minute).to_numpy()
    e = L.ema(c, ema_n)
    back = int(180 / tfm)
    k = max(15 // tfm, 1)                         # bars in the first 15 minutes
    sigs = []
    for _, ix in pd.Series(np.arange(n), index=t.normalize()).groupby(level=0):
        ix = ix.to_numpy()
        mm = mins[ix]
        first = ix[mm == 570]
        ends = ix[mm + tfm <= 960]
        if not len(first) or not len(ends):
            continue
        j = int(first[0])
        if j - 1 - back < 0:
            continue
        pre = j - 1
        if not (c[pre] > c[pre - back] and c[pre] < e[pre]):
            continue
        end = int(ends.max())
        for i in range(j, min(j + k, n - 1)):
            if c[i] < o[i] and c[i] < e[i] and np.isfinite(a[i]):
                sigs.append((i, -1, (lambda fp, x=a[i]: fp + 3 * x), (lambda fp, x=a[i]: [(fp - 3 * x, 1.0)]), end, None, None))
                break
    return sigs


# ------------------------------------------------------------------ 2 yen / SMA60 trend turn
def sma_turn(B, invert=False, stop_pct=0.023, tgt_pct=0.0115):
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    px = 1.0 / c if invert else c
    hh = 1.0 / l if invert else h                 # the yen's high is USDJPY's low
    s = L.sma(px, 60)
    slope = (s - np.r_[np.full(2, np.nan), s[:-2]]) / 2
    up_close = px > np.r_[np.nan, hh[:-1]]        # close above the prior bar's high (in the traded instrument's own terms)
    d = -1 if invert else 1
    sigs = []
    for i in range(63, n - 1):
        if slope[i - 1] <= 0 < slope[i] and px[i] > s[i]:
            sigs.append((i, d, (lambda fp: fp * (1 - d * stop_pct)), (lambda fp: [(fp * (1 + d * tgt_pct), 1.0)]), n - 1, None, up_close))
    return sigs


# ------------------------------------------------------------------ 3 trendline break through swing points
def lines(B, k):
    h, l, n = B["h"], B["l"], B["n"]
    hs, ls = L.pivots(h, k)[0], L.pivots(l, k)[1]
    up, lo = np.full(n, np.nan), np.full(n, np.nan)
    for piv, val, out in ((hs, h, up), (ls, l, lo)):
        conf = piv + k
        for j in range(1, len(piv)):
            a, b = piv[j - 1], piv[j]
            start = conf[j]
            stop = conf[j + 1] if j + 1 < len(piv) else n
            if start >= n:
                break
            slope = (val[b] - val[a]) / (b - a)
            idx = np.arange(start, min(stop, n))
            out[idx] = val[b] + slope * (idx - b)
    return up, lo


def trendline(B, k=1):
    c, sp, n = B["c"], B["sp"], B["n"]
    up, lo = lines(B, k)
    sigs = []
    for i in range(10, n - 1):
        if not (np.isfinite(up[i]) and np.isfinite(lo[i]) and np.isfinite(up[i - 1]) and np.isfinite(lo[i - 1])):
            continue
        if c[i - 1] <= up[i - 1] and c[i] > up[i] and lo[i] < c[i]:
            sigs.append((i, 1, lo[i], [], n - 1, lo, None))
        elif c[i - 1] >= lo[i - 1] and c[i] < lo[i] and up[i] > c[i]:
            sigs.append((i, -1, up[i] + sp[i], [], n - 1, up + sp, None))
    return sigs


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 19 - results (plan: results/yt_hunt/batch19_PLAN.md)\n")
    say("== 1 Gold NY-open fade: up over 3 hours but below the EMA, first red bar after 09:30 -> short, 3 ATR stop and target")
    B1.summarize("PSbjFBGT42U_m5", run_list(R23.load("GOLD", "m5"), gold_fade(R23.load("GOLD", "m5"), 150), "M5"), "GOLD M5 2025-26 (video's rule)")
    B1.summarize("PSbjFBGT42U_m15", run_list(R23.load("GOLD", "m15"), gold_fade(R23.load("GOLD", "m15"), 50), "M15"), "GOLD M15 2022-26 (EMA50 = same span)")

    say("\n== 2 SMA60 slope turns up + close above it, 2.3% stop, 1.15% target, exit after a close above the prior high (SoloQuantTrader)")
    B = R23.load("USDJPY", "d1")
    B1.summarize("laNeMMUs5Uo_yen", run_list(B, sma_turn(B, invert=True), "D1"), "yen (short USDJPY) D1 (video's market)")
    rows = []
    for m in MK:
        Bm = R23.load(m, "d1")
        rows += run_list(Bm, sma_turn(Bm), "D1")
    B1.summarize("laNeMMUs5Uo_11", rows, "11 markets D1, long on each market's own price")

    say("\n== 3 Trendline break through the last two swing points, trailing opposite line (Algovibes / Tori Trades)")
    for tf in ("h4", "h1"):
        for k, lab in ((1, "3-bar swings"), (2, "5-bar swings")):
            rows = []
            for m in MK:
                Bm = R23.load(m, tf)
                rows += run_list(Bm, trendline(Bm, k), tf.upper())
            B1.summarize(f"i_mNexA_9TU_{tf}_{k}", rows, f"11 markets {tf.upper()} {lab}")
            if tf == "h4" and k == 1:
                x = pd.DataFrame(rows)
                g = x.groupby("market").R.agg(["count", "mean"]).round(3)
                say("      by market: " + ", ".join(f"{m} {r['mean']:+.2f} ({int(r['count'])})" for m, r in g.iterrows()))
    (OUT / "batch19_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch19_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
