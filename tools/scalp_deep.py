"""Scalping deep dive (2026-11-22), plan results/DEEP_DIVE_PLAN.md part A.
A1 cost wall from real ticks, A2 random 1:1 scalps (what costs alone take), A3 dollars per day.

  python tools/scalp_deep.py      -> results/scalp_deep.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402

TICK_MK = ["EURUSD", "GBPUSD", "USDJPY", "GOLD", "US500Cash", "US100Cash", "BTCUSD"]
LINES: list[str] = []


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


def ticks(m):
    fs = sorted((ROOT / "data/ticks").glob(f"{m.lower()}_*.npz"))
    parts = []
    for f in fs:
        z = np.load(f)
        parts.append(pd.DataFrame({"t": z["time_msc"], "bid": z["bid"], "ask": z["ask"]}))
    d = pd.concat(parts, ignore_index=True)
    # tick times are broker server time (Europe/Athens) in ms -> NY
    t = pd.to_datetime(d.t, unit="ms").dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
    d["ny"] = t.dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d.dropna(subset=["ny"])
    d["sp"] = d.ask - d.bid
    return d, len(fs)


def a1():
    say("== A1. COST WALL: real XM Standard spread (ticks) vs the typical 1-minute and 5-minute move")
    say("   (median by hour of the New York day; 'cost share' = spread / median 1-min range)")
    best = {}
    for m in TICK_MK:
        d, nd = ticks(m)
        sp_h = d.groupby(d.ny.dt.hour).sp.median()
        B = E.load(m, "m1")
        r1 = pd.Series(B["h"] - B["l"], index=pd.DatetimeIndex(B["t"]))
        r5 = r1.resample("5min").sum()                          # proxy only for the ratio below
        B5 = E.load(m, "m1", "5min")
        r5 = pd.Series(B5["h"] - B5["l"], index=pd.DatetimeIndex(B5["t"]))
        m1_h = r1.groupby(r1.index.hour).median()
        m5_h = r5.groupby(r5.index.hour).median()
        share = (sp_h / m1_h).dropna()
        h_best = int(share.idxmin())
        best[m] = (h_best, sp_h[h_best], m1_h[h_best], m5_h[h_best])
        say(f"   {m:10s} {nd:3d} days of ticks | best hour {h_best:02d}:00 NY: spread {sp_h[h_best]:.5g}, 1-min range {m1_h[h_best]:.5g}"
            f" ({100 * share.min():.0f}% cost share), 5-min range {m5_h[h_best]:.5g} ({100 * sp_h[h_best] / m5_h[h_best]:.0f}%)"
            f" | worst hour cost share {100 * share.max():.0f}% | all-day median spread {d.sp.median():.5g}")
    say("   Break-even win rate of a 1:1 scalp = (1 + spread/stop) / 2:")
    for m, (h, sp, r1, r5) in best.items():
        cells = [f"stop = {k}x 1-min range: {100 * (1 + sp / (k * r1)) / 2:.0f}%" for k in (1, 2, 4)]
        say(f"   {m:10s} at {h:02d}:00 NY -> " + " | ".join(cells))
    say()
    return best


def a2(best):
    say("== A2. RANDOM 1:1 SCALPS at each market's cheapest hour (Aug-Nov 2026 M1 and M5, real bar spreads)")
    say("   = what costs alone take per trade; a scalping edge must be bigger than this just to break even")
    rng = np.random.default_rng(11)
    for m in TICK_MK:
        h_best = best[m][0]
        for tf, rs in (("M1", None), ("M5", "5min")):
            B = E.load(m, "m1", rs)
            t = pd.DatetimeIndex(B["t"])
            cand = np.flatnonzero((t.hour == h_best) & np.isfinite(B["atr"]))
            cand = cand[cand < B["n"] - 60]
            if len(cand) < 50:
                continue
            pick = rng.choice(cand, size=min(3000, len(cand)), replace=False)
            for k in (1.0, 2.0, 3.0):
                R = []
                for i in pick:
                    d = 1 if rng.random() < 0.5 else -1
                    fi = i + 1
                    a = B["atr"][i]
                    ent = B["o"][fi] + (B["sp"][fi] if d > 0 else 0.0)
                    r, _ = E.trade_R(B, fi, min(fi + 60, B["n"] - 1), d, ent, ent - d * k * a, ent + d * k * a)
                    R.append(r)
                R = np.array(R)
                say(f"   {m:10s} {tf} stop = target = {k:.0f} ATR: {len(R)} trades, win {100 * (R > 0).mean():3.0f}%,"
                    f" avg {R.mean():+.3f}R per trade")
    say()


def a3():
    say("== A3. DOLLARS PER DAY")
    say("   A scalper risking 2% per trade, 5 trades a day, 250 trading days, with an edge of +0.05R per trade AFTER")
    say("   costs (already better than anything found in 24 rounds):")
    for acct in (300, 1000, 5000, 10000, 25000):
        say(f"     ${acct:>6,}: about ${acct * 0.02 * 0.05 * 5:,.2f} a day")
    s = json.loads((ROOT / "results/scaling.json").read_text(encoding="utf-8"))
    say("   Proven bots at 2% risk, average dollars per trading day over their history (results/scaling.json):")
    for key in s:
        rows = s[key].get("rows", [])
        cells = []
        for r in rows:
            if "final" in r and "start" in r and r.get("years"):
                cells.append(f"${r['start']:,}: ${(r['final'] - r['start']) / r['years'] / 250:,.2f}/day")
        if cells:
            say(f"     {key:8s} " + " | ".join(cells))
    say()


def main():
    best = a1()
    a2(best)
    a3()
    (ROOT / "results/scalp_deep.txt").write_text("\n".join(LINES), encoding="utf-8")


if __name__ == "__main__":
    main()
