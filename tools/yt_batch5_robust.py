"""Hunt batch 5 robustness: Turtle Soup with fills resolved hour by hour (plan: results/yt_hunt/batch5_PLAN.md).

  python tools/yt_batch5_robust.py   -> results/yt_hunt/batch5_robust.txt + batch5_robust.json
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
CACHE: dict = {}


def daily_from_h1(m, sp_mult=1.0):
    key = (m, sp_mult)
    if key in CACHE:
        return CACHE[key]
    H = R23.load(m, "h1")
    t = pd.DatetimeIndex(H["t"])
    sday = (t + pd.Timedelta(hours=7)).normalize()                # server day
    sp = H["sp"] * sp_mult
    x = pd.DataFrame({"o": H["o"], "h": H["h"], "l": H["l"], "c": H["c"], "sp": sp, "i": np.arange(H["n"])}, index=t)
    x["sd"] = sday
    g = x.groupby("sd").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), sp=("sp", "median"),
                            s=("i", "first"), e=("i", "last"))
    g = g[g.e - g.s >= 3]                                           # skip stub days
    o, h, l, c = (g[k].to_numpy(float) for k in "ohlc")
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    day = g.index.to_numpy()
    Bd = {"m": m, "t": day, "o": o, "h": h, "l": l, "c": c, "sp": g.sp.to_numpy(), "atr": pd.Series(tr).rolling(14).mean().to_numpy(),
          "day": day, "dayi": day.astype("datetime64[D]").astype(np.int64), "C": H["C"], "n": len(g),
          "s": g.s.to_numpy(), "e": g.e.to_numpy()}
    Hx = {"o": H["o"], "h": H["h"], "l": H["l"], "sp": sp}
    CACHE[key] = (Bd, Hx)
    return CACHE[key]


def turtle_h1(m, look=10, age=0, exit_mode="10d", half_runner=False, off_mult=0.05, sp_mult=1.0, side=0):
    Bd, H = daily_from_h1(m, sp_mult)
    l, h, a, n = Bd["l"], Bd["h"], Bd["atr"], Bd["n"]
    ho, hh, hl, hsp = H["o"], H["h"], H["l"], H["sp"]
    rows, busy = [], -1
    for i in range(look + 15, n - 1):
        if i <= busy or not np.isfinite(a[i - 1]):
            continue
        off, tick = off_mult * a[i - 1], 0.01 * a[i - 1]
        lw, hw = l[i - look:i], h[i - look:i]
        jl, jh = int(np.argmin(lw)), int(np.argmax(hw))
        pl, ph = lw[jl], hw[jh]
        ok_l = (side >= 0) and ((look - jl) >= age if age else True) and l[i] < pl
        ok_h = (side <= 0) and ((look - jh) >= age if age else True) and h[i] > ph
        if not (ok_l or ok_h):
            continue
        armed, d, fp, st, stopped, R = 0, 0, np.nan, np.nan, False, np.nan
        lo_sofar, hi_sofar = np.inf, -np.inf
        for k in range(Bd["s"][i], Bd["e"][i] + 1):
            lo_sofar, hi_sofar = min(lo_sofar, hl[k]), max(hi_sofar, hh[k])
            if d == 0:
                if not armed:
                    if ok_l and hl[k] < pl:
                        armed = 1
                    elif ok_h and hh[k] > ph:
                        armed = -1
                if armed == 1 and hh[k] + hsp[k] >= pl + off:
                    d, fp = 1, max(pl + off, ho[k] + hsp[k]) if hl[k] >= pl else pl + off
                    st = lo_sofar - tick
                elif armed == -1 and hl[k] <= ph - off:
                    d, fp = -1, min(ph - off, ho[k]) if hh[k] <= ph else ph - off
                    st = hi_sofar + hsp[k] + tick
                continue
            if d == 1 and hl[k] <= st:
                R, stopped = (min(st, ho[k]) - fp) / (fp - st), True
                break
            if d == -1 and hh[k] + hsp[k] >= st:
                R, stopped = (fp - max(st, ho[k] + hsp[k])) / (st - fp), True
                break
        if d == 0 or (fp - st) * d <= 0:
            continue
        risk = abs(fp - st)
        if stopped:
            ex = i
        elif half_runner:
            r1, x1 = L.walk_custom(Bd, i, d, fp, st, end=i + 10)
            r2, x2 = L.walk_custom(Bd, i, d, fp, st, end=i + 20)
            R, ex = 0.5 * r1 + 0.5 * r2, max(x1, x2)
        elif exit_mode == "2d":
            R, ex = L.walk_custom(Bd, i, d, fp, st, end=i + 2)
        elif exit_mode == "10d":
            R, ex = L.walk_custom(Bd, i, d, fp, st, end=i + 10)
        else:
            R, ex = L.walk_custom(Bd, i, d, fp, st, targets=[(fp + d * 3 * risk, 1.0)], end=i + 5)
        if not np.isfinite(R):
            continue
        rows.append({"ny": pd.Timestamp(Bd["t"][i]), "dir": d, "R": R, "coin": L.coin_matched(Bd, i, ex, risk),
                     "bars": ex - i, "market": m, "tf": "D1", "stopped_day1": stopped})
        busy = ex
    return rows


def run(key, label, markets=None, **kw):
    rows = sum((turtle_h1(m, **kw) for m in (markets or E.MARKETS)), [])
    B1.summarize(key, rows, label)
    return pd.DataFrame(rows)


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 5 - Turtle Soup robustness, fills resolved hour by hour (hourly data 2010/11+)\n")
    say("== exits from the video, 11 markets")
    run("ts_2d", "20-day, 4 old, exit after 2 days", look=20, age=4, exit_mode="2d")
    run("ts_3R5", "20-day, 4 old, 3R or 5 days", look=20, age=4, exit_mode="3R5")
    df = run("ts_10d", "10-day, exit day 10 (best in daily test)")
    say(f"      stopped out on the fill day: {100 * df.stopped_day1.mean():.0f}% of trades")
    run("ts_half", "10-day, half day 10 / half day 20 (video winner)", half_runner=True)
    say("\n== checks on 10-day / exit day 10")
    run("ts_sp2", "spread x2", sp_mult=2.0)
    run("ts_off", "entry offset 0.2 ATR", off_mult=0.2)
    run("ts_long", "longs only", side=1)
    run("ts_short", "shorts only", side=-1)
    d16 = df[df.ny >= "2016-01-01"]
    B1.summarize("ts_2016", d16.to_dict("records"), "2016+ only")
    g = df.groupby(df.ny.dt.normalize()).R.sum()
    n_, mu, tt = tstat(g)
    say(f"   grouped by day: {n_} days, avg {mu:+.3f}R per day, t {tt:+.1f}")
    for m in ("US100Cash", "US500Cash", "GOLD", "BTCUSD"):
        x = df[df.market == m]
        n_, mu, tt = tstat(x.R)
        say(f"   {m:10s} {n_} trades, avg {mu:+.3f}R, t {tt:+.1f}, win {100 * (x.R > 0).mean():.0f}%")
    fx = df[df.market.isin(B1.FX)]
    n_, mu, tt = tstat(fx.R)
    say(f"   7 FX majors {n_} trades, avg {mu:+.3f}R, t {tt:+.1f}")
    (OUT / "batch5_robust.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch5_robust.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
