"""Batch 27 robustness for the regression-slope + centre-of-gravity crypto rule (plan in results/yt_hunt/batch27_PLAN.md).

  python tools/yt_batch27_robust.py   -> results/yt_hunt/batch27_robust.txt + .json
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
import tools.yt_batch27_test as T         # noqa: E402
import tools.yt_batch6_test as B6         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say = B1.say


def rows_for(B, n_lr=21, look=10, ema_n=50, sp_mult=1.0, longs_only=False, stop_atr=None):
    B = dict(B, sp=B["sp"] * sp_mult)
    c, a, n = B["c"], B["atr"], B["n"]
    lr = T.linreg_end(c, n_lr)
    sl = (lr - np.r_[np.full(look, np.nan), lr[:-look]]) / look
    sig = pd.Series(sl).rolling(10).mean().to_numpy()
    g = T.cog(c)
    e = L.ema(c, ema_n)
    up = (c > e) & (sl > 0) & (g > np.r_[np.nan, g[:-1]])
    dn = (c < e) & (sl < 0) & (g < np.r_[np.nan, g[:-1]])
    cross_dn = np.r_[False, (sl[1:] < sig[1:]) & (sl[:-1] >= sig[:-1])]
    cross_up = np.r_[False, (sl[1:] > sig[1:]) & (sl[:-1] <= sig[:-1])]
    k = B6.NOSTOP * 2 if stop_atr is None else stop_atr
    sigs = []
    for i in range(60, n - 1):
        if not np.isfinite(a[i]):
            continue
        if up[i] and not up[i - 1]:
            sigs.append((i, 1, (lambda fp, x=a[i]: fp - k * x), [], {}))
        elif dn[i] and not dn[i - 1] and not longs_only:
            sigs.append((i, -1, (lambda fp, x=a[i]: fp + k * x), [], {}))
    rows = L.run_market(B, sigs, lambda d: cross_dn if d > 0 else cross_up)
    scale = B6.NOSTOP if stop_atr is None else stop_atr / 2
    for r in rows:
        r["R"] *= scale
        r["coin"] *= scale
        r["market"] = B["m"]
        r["tf"] = "D1"
    return rows


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 27 - robustness of the regression-slope + centre-of-gravity crypto rule (R = 2 ATR at entry)\n")
    data = {m: R23.load(m, "d1") for m in ("BTCUSD", "ETHUSD")}
    res = []
    for lab, kw in (("as tested", {}), ("regression 14", {"n_lr": 14}), ("regression 30", {"n_lr": 30}), ("slope look-back 5", {"look": 5}),
                    ("slope look-back 15", {"look": 15}), ("EMA 30", {"ema_n": 30}), ("EMA 100", {"ema_n": 100}), ("spread x2", {"sp_mult": 2.0}),
                    ("longs only", {"longs_only": True}), ("2 ATR stop", {"stop_atr": 2.0})):
        rows = sum((rows_for(B, **kw) for B in data.values()), [])
        B1.summarize(f"rb_{lab}", rows, lab)
        res.append(B1.RES[f"rb_{lab}"].get("pass", False))
    for m, B in data.items():
        B1.summarize(f"rb_{m}", rows_for(B), f"{m} alone")
        res.append(B1.RES[f"rb_{m}"].get("pass", False))
    rows = [r for r in sum((rows_for(B) for B in data.values()), []) if r["ny"] >= pd.Timestamp("2021-01-01")]
    B1.summarize("rb_2021", rows, "2021-2026 only")
    res.append(B1.RES["rb_2021"].get("pass", False))
    say(f"\n   -> passes {sum(res)}/{len(res)} versions")
    (OUT / "batch27_robust.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch27_robust.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
