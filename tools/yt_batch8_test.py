"""YouTube hunt batch 8 (2026-11-26). Plan: results/yt_hunt/batch8_PLAN.md (written before testing).

  python tools/yt_batch8_test.py     -> results/yt_hunt/batch8_results.txt + batch8_results.json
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


# ------------------------------------------------------------------ 1 fractal breakout + EMA200
def fractal_breakout(B, tgt=1.5):
    h, l, c, e = B["h"], B["l"], B["c"], B["ema200"]
    up = dn = None                                   # [price, bar, used]
    sig = []
    for i in range(205, B["n"] - 1):
        p = i - 2
        if h[p] > max(h[p - 2], h[p - 1], h[p + 1], h[p + 2]):
            up = [h[p], p, False]
        if l[p] < min(l[p - 2], l[p - 1], l[p + 1], l[p + 2]):
            dn = [l[p], p, False]
        if up and dn and not up[2] and c[i] > up[0] and c[i] > e[i] and c[up[1]] > e[up[1]]:
            up[2] = True
            sig.append((i, 1, dn[0], [(tgt, 1.0)], {"in_R": True}))
        elif up and dn and not dn[2] and c[i] < dn[0] and c[i] < e[i] and c[dn[1]] < e[dn[1]]:
            dn[2] = True
            sig.append((i, -1, up[0], [(tgt, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 2 5 EMA alert candle
def ema5_alert(B, side):
    """side -1: shorts (alert wholly above EMA5, sell stop at its low); +1: longs (mirror)."""
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    e5 = L.ema(c, 5)
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    day = t.normalize().to_numpy()
    tf = B["tf"]
    rows, alert, busy = [], None, -1
    for k in range(10, n - 1):
        if day[k] != day[k - 1]:
            alert = None
        inwin = 9 * 60 + 30 <= mins[k] <= 15 * 60
        # trigger on this bar by the alert set on an earlier bar
        if alert is not None and k > busy and inwin:
            ah, al = alert
            fp = None
            if side < 0 and l[k] < al:
                fp = min(al, o[k])
                st = ah + sp[k]
            elif side > 0 and h[k] + sp[k] > ah:
                fp = max(ah, o[k] + sp[k])
                st = al
            if fp is not None:
                alert = None
                risk = abs(fp - st)
                if risk > 0 and (fp - st) * side > 0:
                    end = k
                    while end + 1 < n and day[end + 1] == day[k] and mins[end + 1] < 15 * 60 + 55:
                        end += 1
                    R, ex = L.walk_custom(B, k, side, fp, st, None, [(fp + side * 3 * risk, 1.0)], end=end)
                    if np.isfinite(R):
                        rows.append({"ny": pd.Timestamp(B["t"][k]), "dir": side, "R": R, "coin": L.coin_matched(B, k, ex, risk)})
                    busy = ex
                continue
        # alert candle (decided on this bar's close)
        if (side < 0 and l[k] > e5[k]) or (side > 0 and h[k] < e5[k]):
            alert = (h[k], l[k])
    return rows


def rows_for(markets, tf, fn):
    out = []
    for m in markets:
        B = R23.load(m, tf)
        if B is None:
            continue
        for r in fn(B):
            r.update(market=m, tf=tf.upper())
            out.append(r)
    return out


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 8 - results (plan: results/yt_hunt/batch8_PLAN.md)\n")
    say("== 1 Fractal breakout with EMA200 filter, stop at the opposite fractal (TRADING RUSH)")
    for tf in ("m15", "h1"):
        for tg in (1.5, 1.0, 2.0):
            B1.summarize(f"f5ZW47Wlaek_{tf}_{tg}", B6.run(MK, tf, lambda B, tg=tg: fractal_breakout(B, tg)), f"11 markets {tf.upper()} target {tg:g}R")
    say("\n== 2 Power of Stocks 5 EMA alert candle, 3R, NY session (Ayudroker; published rules)")
    for m in ("US500Cash", "US100Cash"):
        B1.summarize(f"shd6ppFh-fI_{m}_short", rows_for([m], "m5", lambda B: ema5_alert(B, -1)), f"{m} M5 shorts")
        B1.summarize(f"shd6ppFh-fI_{m}_long", rows_for([m], "m15", lambda B: ema5_alert(B, 1)), f"{m} M15 longs")
    B1.summarize("shd6ppFh-fI_short", rows_for(MK, "m5", lambda B: ema5_alert(B, -1)), "11 markets M5 shorts")
    B1.summarize("shd6ppFh-fI_long", rows_for(MK, "m15", lambda B: ema5_alert(B, 1)), "11 markets M15 longs")
    (OUT / "batch8_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch8_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
