"""YouTube hunt batch 16 (2026-11-26, final batch). Plan: results/yt_hunt/batch16_PLAN.md (written before testing).

  python tools/yt_batch16_test.py    -> results/yt_hunt/batch16_results.txt + batch16_results.json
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
import tools.yt_batch4_robust as B4R      # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def weekly(m):
    return B4R.resample_B(R23.load(m, "d1"), "W-SUN")


def sfp_signals(B):
    h, l, c = B["h"], B["l"], B["c"]
    sh = sl = None                                  # [level, swept]
    sig = []
    for i in range(3, B["n"] - 1):
        q = i - 2
        if h[q] > h[q - 1] and h[q] > h[q + 1]:
            sh = [h[q], False]
        if l[q] < l[q - 1] and l[q] < l[q + 1]:
            sl = [l[q], False]
        if sh and not sh[1] and h[i] > sh[0]:
            sh[1] = True
            if c[i] < sh[0]:
                sig.append((i, -1, h[i], [], {}))
        if sl and not sl[1] and l[i] < sl[0]:
            sl[1] = True
            if c[i] > sl[0]:
                sig.append((i, 1, l[i], [], {}))
    return sig


def sfp(B):
    sig = sfp_signals(B)
    n = B["n"]
    lo = np.zeros(n, bool)
    sh = np.zeros(n, bool)
    for i, d, *_ in sig:
        (lo if d > 0 else sh)[i] = True
    return sig, (lambda d: sh if d > 0 else lo)


def sfp_hit10(B):
    """Video's measure: share of SFPs followed by a 10% move in the trade direction before the stop."""
    o, h, l = B["o"], B["h"], B["l"]
    hits = []
    for i, d, st, _, _ in sfp_signals(B):
        fp = o[i + 1]
        tgt = fp * (1 + 0.10 * d)
        res = None
        for k in range(i + 1, min(i + 53, B["n"])):
            if (d > 0 and l[k] <= st) or (d < 0 and h[k] >= st):
                res = False
                break
            if (d > 0 and h[k] >= tgt) or (d < 0 and l[k] <= tgt):
                res = True
                break
        if res is not None:
            hits.append(res)
    return hits


def fifty(B, stop_lvl=1.0, tgt=1.0):
    o, h, l, c, a = B["o"], B["h"], B["l"], B["c"], B["atr"]
    orders = []
    for i in range(20, B["n"] - 1):
        if not np.isfinite(a[i]) or abs(c[i] - o[i]) < 1.5 * a[i]:
            continue
        d = 1 if c[i] > o[i] else -1
        rng = h[i] - l[i]
        far, near = (l[i], h[i]) if d > 0 else (h[i], l[i])       # level 1 = far (open side), level 0 = near (close side)
        limit = near - d * 0.5 * rng
        stop = near - d * stop_lvl * rng
        risk = abs(limit - stop)
        orders.append((i, i + 1, i + 10, i + 200, d, limit, stop, limit + d * tgt * risk))
    return orders


def run_orders(markets, tf, fn):
    out = []
    for m in markets:
        B = R23.load(m, tf)
        for r in E.run_orders(B, fn(B)):
            r.update(market=m, tf=tf.upper())
            out.append(r)
    return out


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 16 - results (plan: results/yt_hunt/batch16_PLAN.md) - final batch\n")
    say("== 1 Weekly swing failure pattern, stop beyond the wick, exit on the opposite SFP or 26 weeks (Trader Mayne)")
    btc = weekly("BTCUSD")
    hits = sfp_hit10(btc)
    say(f"   BTC weekly, video's measure: {sum(hits)} of {len(hits)} SFPs reached a 10% move before the stop ({100 * np.mean(hits):.0f}%)")
    for lab, mk in (("BTC weekly", ["BTCUSD"]), ("11 markets weekly", MK)):
        rows = []
        for m in mk:
            B = weekly(m)
            sig, exf = sfp(B)
            for r in L.run_market(B, sig, exf, max_hold=26):
                r.update(market=m, tf="W1")
                rows.append(r)
        B1.summarize(f"pmiSf7txM60_{lab}", rows, lab)

    say("\n== 2 50% retracement limit after a strong candle (body >= 1.5 ATR) (Twisted Trading)")
    for sl, tg, lab in ((1.0, 1.0, "stop at the candle end, 1R"), (1.0, 1.2, "stop at the candle end, 1.2R"), (0.75, 2.0, "stop at 0.75, 2R")):
        B1.summarize(f"JrdEQwOhCA0_jpy_{tg}", run_orders(["USDJPY"], "h4", lambda B, s=sl, t=tg: fifty(B, s, t)), f"USDJPY H4 {lab}")
        B1.summarize(f"JrdEQwOhCA0_{tg}", run_orders(MK, "h4", lambda B, s=sl, t=tg: fifty(B, s, t)), f"11 markets H4 {lab}")
    (OUT / "batch16_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch16_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
