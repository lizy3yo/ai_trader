"""YouTube hunt batch 25 (2026-11-27). Plan: results/yt_hunt/batch25_PLAN.md (written before testing, robustness included).

  python tools/yt_batch25_test.py    -> results/yt_hunt/batch25_results.txt + batch25_results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_batch1_test as B1          # noqa: E402
import tools.yt_batch18_robust as B18R     # noqa: E402
import tools.yt_batch18_test as T18        # noqa: E402

OUT = ROOT / "results/yt_hunt"
say = B1.say
OFF = ["SPY", "IWM", "EFA", "EEM", "VNQ", "DBC"]


def kda(sma_m=12, vol_d=60, bond="IEF", start="2007-01-01"):
    px = T18.monthly_rets(OFF + [bond, "BIL"], "2004-01-01")
    r = px.pct_change()
    me = px.groupby(px.index.to_period("M")).tail(1)
    W = []
    for d in me.index:
        hist = me.loc[:d]
        if len(hist) < sma_m + 1:
            continue
        pos = hist[OFF].iloc[-1] > hist[OFF].tail(sma_m).mean()
        vol = r.loc[:d, OFF].tail(vol_d).std() * np.sqrt(252)
        w = pd.Series(0.0, index=OFF + [bond, "BIL"])
        breadth = pos.mean()
        if pos.any():
            iv = (1 / vol[pos])
            w[iv.index] = breadth * iv / iv.sum()
        w[bond] = 1 - breadth
        W.append(w.rename(d))
    W = pd.DataFrame(W)
    W = W[W.index >= start]
    p2 = px[px.index >= W.index[0]]
    return T18.curve_from_weights(p2, W), p2.SPY / p2.SPY.iloc[0], p2


def show(key, label, eq, bench, blab):
    a, b = B1.stats_equity(eq / eq.iloc[0]), B1.stats_equity(bench / bench.iloc[0])
    ok = a[2] > b[2] and a[1] > b[1] and a[0] >= b[0] - 1
    say(f"   {label:40s} {a[0]:5.1f}%/yr {a[1]:4.0f}% Sharpe {a[2]:.2f} | {blab} {b[0]:5.1f}%/yr {b[1]:4.0f}% {b[2]:.2f} -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2), "b": [round(x, 2) for x in b], "pass": bool(ok)}
    return ok


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 25 - results (plan: results/yt_hunt/batch25_PLAN.md)\n")
    say("== 1 Breadth-scaled inverse-volatility allocation (Keller style, BestFolio)")
    eq, spy, p2 = kda()
    show("y9VVoOaJy0s", "as coded (12-month avg, 60-day vol, IEF)", eq, spy, "SPY")
    w64 = pd.DataFrame({"SPY": 0.6, "IEF": 0.4}, index=p2.groupby(p2.index.to_period("M")).tail(1).index)
    p64 = p2[["SPY", "IEF"]]
    show("y9VVoOaJy0s_6040", "  vs 60/40 SPY/IEF", eq, T18.curve_from_weights(p64, w64), "60/40")
    say("   robustness")
    res = []
    for lab, kw in (("10-month average", {"sma_m": 10}), ("20-day volatility", {"vol_d": 20}), ("120-day volatility", {"vol_d": 120}),
                    ("TLT instead of IEF", {"bond": "TLT"})):
        e2, s2, _ = kda(**kw)
        res.append(show(f"y9VVoOaJy0s_{lab}", lab, e2, s2, "SPY"))
    for a0, a1 in (("2007", "2017"), ("2017", "2027")):
        m = (eq.index >= a0) & (eq.index < a1)
        res.append(show(f"y9VVoOaJy0s_half_{a0}", f"half {a0}-{int(a1) - 1}", eq[m], spy[m], "SPY"))
    say(f"   -> survives {sum(res)}/{len(res)} checks")
    rp, _ = B18R.rp()
    a = eq.resample("ME").last().pct_change().dropna()
    b = rp.resample("ME").last().pct_change().dropna()
    j = a.index.intersection(b.index)
    rho = float(np.corrcoef(a[j], b[j])[0, 1])
    say(f"   month-by-month correlation with the batch-18 risk-parity pass: {rho:+.2f} over {len(j)} months")
    B1.RES["corr_rp"] = round(rho, 2)
    (OUT / "batch25_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch25_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
