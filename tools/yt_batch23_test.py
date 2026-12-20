"""YouTube hunt batch 23 (2026-11-27). Plan: results/yt_hunt/batch23_PLAN.md (written before testing).

  python tools/yt_batch23_test.py    -> results/yt_hunt/batch23_results.txt + batch23_results.json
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
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


# ------------------------------------------------------------------ 1 prior-day range breakout
def pd_breakout(B):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    dk = (t + pd.Timedelta(hours=6)).normalize()                 # 18:00 NY -> new trading day
    mins_ny = (t.hour * 60 + t.minute).to_numpy()
    first = np.r_[True, dk[1:] != dk[:-1]]
    starts = np.where(first)[0]
    ends = np.r_[starts[1:] - 1, n - 1]
    rows = []
    for k in range(1, len(starts)):
        ps, pe = starts[k - 1], ends[k - 1]
        s, e = starts[k], ends[k]
        H, Lo = h[ps:pe + 1].max(), l[ps:pe + 1].min()
        r = H - Lo
        if r <= 0 or not (Lo < o[s] < H):
            continue
        for i in range(s, e + 1):
            if mins_ny[i] >= 12 * 60 and i > s and mins_ny[i] < 18 * 60 and (t[i] - t[s]).total_seconds() > 6 * 3600:
                break                                            # 12:00 NY cancel
            up = h[i] + sp[i] >= H
            dn = l[i] <= Lo
            if not (up or dn):
                continue
            if up and dn:
                break                                            # both in one bar: ambiguous, skip the day
            d = 1 if up else -1
            fp = max(H, o[i] + sp[i]) if d > 0 else min(Lo, o[i])
            stop = (Lo + 0.9 * r) if d > 0 else (Lo + 0.1 * r + sp[i])
            tgt = (H + 0.25 * r) if d > 0 else (Lo - 0.25 * r)
            if (fp - stop) * d <= 0 or (tgt - fp) * d <= 0:
                break
            R, ex = L.walk_custom(B, i, d, fp, stop, None, [(tgt, 1.0)], False, e)
            if np.isfinite(R):
                rows.append({"ny": t[i], "dir": d, "R": R, "market": B["m"], "tf": "", "coin": L.coin_matched(B, i, ex, abs(fp - stop))})
            break
    return rows


# ------------------------------------------------------------------ 2 Market Facilitation Index on SPY
def mfi_rule(t, hold=None, cost=0.0005):
    d = B1.etf(t)
    h, l, c, v = d.AHigh.to_numpy(), d.ALow.to_numpy(), d.AClose.to_numpy(), d.Volume.to_numpy(float)
    mfi = np.where(v > 0, (h - l) / np.where(v > 0, v, 1), np.nan)
    ma = pd.Series(mfi).rolling(21).mean().to_numpy()
    ent = np.r_[False, (mfi[1:] > mfi[:-1]) & (v[1:] < v[:-1])] & (mfi < ma)
    if hold is None:
        ext = c > np.r_[np.nan, h[:-1]]
    else:
        ext = np.zeros(len(c), bool)                              # time exit handled below
    trades, i, n = [], 0, len(c)
    while i < n - 1:
        if ent[i]:
            j = i + 1
            if hold is None:
                while j < n - 1 and not ext[j]:
                    j += 1
            else:
                j = min(i + hold, n - 1)
            trades.append((d.index[i], c[j] * (1 - cost) / (c[i] * (1 + cost)) - 1, j - i))
            i = j + 1
            continue
        i += 1
    tr = pd.DataFrame(trades, columns=["date", "ret", "bars"])
    years = (d.index[-1] - d.index[0]).days / 365.25
    k, mu, tt = tstat(tr.ret)
    eq = (1 + tr.ret).prod()
    cagr = 100 * (eq ** (1 / years) - 1)
    inm = 100 * tr.bars.sum() / len(c)
    h1, h2 = tr.ret[:len(tr) // 2].mean(), tr.ret[len(tr) // 2:].mean()
    lab = "close > yesterday's high" if hold is None else f"{hold}-day exit"
    say(f"   {t} {d.index[0].year}-2026, exit {lab}: {k} trades, win {100 * (tr.ret > 0).mean():.0f}%, avg {100 * mu:+.2f}%, t {tt:+.1f},"
        f" {cagr:.1f}%/yr while invested {inm:.0f}%, halves {100 * h1:+.2f}%/{100 * h2:+.2f}%")
    B1.RES[f"ngV0dGe3eqM_{t}_{hold}"] = {"trades": int(k), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2),
                                         "cagr": round(cagr, 2), "in_market": round(inm, 1)}


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 23 - results (plan: results/yt_hunt/batch23_PLAN.md)\n")
    say("== 1 Prior-day range breakout, stop 10% of the range back inside, 2.5R target, cancel at noon (Rampton FX via Eddy Pips)")
    R23.TFMIN.setdefault("m15", 15)
    B1.summarize("CdkCkHJ_Qfo_m15", pd_breakout(R23.load("GOLD", "m15")), "GOLD M15 2022-26 (video's market)")
    B1.summarize("CdkCkHJ_Qfo_h1", pd_breakout(R23.load("GOLD", "h1")), "GOLD H1 2010-26")
    rows = []
    for m in MK:
        rows += pd_breakout(R23.load(m, "h1"))
    B1.summarize("CdkCkHJ_Qfo_11", rows, "11 markets H1")
    say("\n== 2 Market Facilitation Index rising on falling volume, below its 21-day average (Quantified Strategies)")
    for t in ("SPY", "QQQ"):
        mfi_rule(t)
        mfi_rule(t, hold=5)
    say("   (compare: the proven S&P dip-buyer family wins on SPY with t 4-5; the pass bar here is t >= 3 on SPY and a positive second half)")
    (OUT / "batch23_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch23_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
