"""Volatility breakout, unchanged rule, on every XM index (plan: results/VBO_EXPAND_PLAN.md, written before results).

  python tools/vbo_multi.py   -> results/daytrade/vbo_multi.txt + vbo_multi_trades.pkl (trade lists for the portfolio)
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402

SESS = {  # symbol: (exchange tz, open "HH:MM", close "HH:MM")
    "US100Cash": ("America/New_York", "09:30", "15:55"), "US500Cash": ("America/New_York", "09:30", "15:55"),
    "US30Cash": ("America/New_York", "09:30", "15:55"), "GER40Cash": ("Europe/Berlin", "09:00", "17:25"),
    "UK100Cash": ("Europe/London", "08:00", "16:25"), "FRA40Cash": ("Europe/Paris", "09:00", "17:25"),
    "EU50Cash": ("Europe/Paris", "09:00", "17:25"), "JP225Cash": ("Asia/Tokyo", "09:00", "14:55"),
    "HK50Cash": ("Asia/Hong_Kong", "09:30", "15:55"), "AUS200Cash": ("Australia/Sydney", "10:00", "15:55"),
    "CA60Cash": ("America/Toronto", "09:30", "15:55"),
}


def hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def load(key):
    sym = key.split("@")[0]
    tz, a, b = SESS[key]
    s0, s1 = hm(a), hm(b)
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    lt = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert(tz)
    d = d.assign(lct=lt.dt.tz_localize(None)).dropna(subset=["lct"]).sort_values("lct").drop_duplicates("lct")
    mins = (d.lct.dt.hour * 60 + d.lct.dt.minute).to_numpy()
    d = d[(mins >= s0) & (mins < s1)].reset_index(drop=True)
    d["date"] = d.lct.dt.normalize()
    d["sp"] = d.spread.astype(float) * float(econ["point"])
    d["first"] = (d.lct.dt.hour * 60 + d.lct.dt.minute) == s0
    days = []
    for dt, g in d.groupby("date"):
        if len(g) < 0.8 * (s1 - s0) or not g["first"].iloc[0]:
            continue
        days.append({"date": dt, "o": g.open.to_numpy(float), "h": g.high.to_numpy(float), "l": g.low.to_numpy(float),
                     "c": g.close.to_numpy(float), "sp": g.sp.to_numpy(float)})
    rng = np.array([x["h"].max() - x["l"].min() for x in days])
    unit = 0.5 * pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
    prev = np.r_[np.nan, rng[:-1]]
    return days, unit, prev, econ


def run(days, unit, prev, k=0.5, bot_fill=False):
    out = []
    for n, x in enumerate(days):
        if not (np.isfinite(unit[n]) and np.isfinite(prev[n])) or unit[n] <= 0:
            continue
        sp, o0 = x["sp"], x["o"][0]
        bl, sl = o0 + k * prev[n], o0 - k * prev[n]
        hl = np.flatnonzero(x["h"] + sp >= bl)
        hs = np.flatnonzero(x["l"] <= sl)
        jl = hl[0] if len(hl) else 10 ** 9
        js = hs[0] if len(hs) else 10 ** 9
        if jl == js:
            continue
        d, j = (1, jl) if jl < js else (-1, js)
        if bot_fill:
            j += 1
            if j >= len(x["o"]):
                continue
            px = x["o"][j] + (sp[j] if d > 0 else 0.0)
        else:
            px = max(bl, x["o"][j] + sp[j]) if d > 0 else min(sl, x["o"][j])
        stop = max(px - 2 * unit[n], o0) if d > 0 else min(px + 2 * unit[n], o0 + sp[j])
        dist = abs(px - stop)
        if dist <= 0:
            continue
        pnl = None
        for i in range(j + 1, len(x["o"])):
            if d > 0 and x["l"][i] <= stop:
                pnl = min(stop, x["o"][i]) - px
                break
            if d < 0 and x["h"][i] + sp[i] >= stop:
                pnl = px - max(stop, x["o"][i] + sp[i])
                break
        if pnl is None:
            pnl = (x["c"][-1] + (sp[-1] if d < 0 else 0.0) - px) * d
        out.append((x["date"], d, pnl / dist, dist, pnl))
    t = pd.DataFrame(out, columns=["date", "dir", "m", "dist", "pnl"])
    return t[t.date >= "2017-01-01"].reset_index(drop=True)


def main():
    lines, keep = [], {}
    if len(sys.argv) > 1 and sys.argv[1] == "goldfx":           # family C of results/GOLD_FX_PLAN.md
        for m in ("GOLD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"):
            SESS[f"{m}@London"] = ("America/New_York", "03:00", "16:55")
            SESS[f"{m}@NY"] = ("America/New_York", "08:00", "16:55")
        todo = [k for k in SESS if "@" in k]
    else:
        todo = [k for k in SESS if "@" not in k]
    for key in todo:
        sym = key.split("@")[0]
        if not (ROOT / f"data/m1/{sym.lower()}_m1.csv").exists():
            lines.append(f"{key}: no data")
            continue
        days, unit, prev, econ = load(key)
        t = run(days, unit, prev)
        tb = run(days, unit, prev, bot_fill=True)
        full = stats(t.m.to_numpy(), t.date.to_numpy())
        per = {}
        for p, (a, b) in PERIODS.items():
            x = t[(t.date >= a) & (t.date < b)]
            per[p] = x.m.mean() if len(x) else np.nan
        botfill = tb.m.mean()
        joins = full.get("td", 0) >= 2 and all(np.isfinite(v) and v > 0 for v in per.values()) and botfill > 0
        yrs = t.groupby(t.date.dt.year).m.mean()
        lines.append(f"{key}: {full['n']} trades ({full['n'] / max(1, t.date.dt.to_period('M').nunique()):.1f}/month), "
                     f"avg {full['avg']:+.3f} x risk, per-day t {full['td']:+.1f}, years up {int((yrs > 0).sum())}/{len(yrs)} | build "
                     f"{per['build']:+.3f} check {per['check']:+.3f} exam {per['exam']:+.3f} | bot fill {botfill:+.3f} -> "
                     f"{'JOINS' if joins else 'out'}")
        keep[key] = {"trades": tb, "joins": bool(joins), "econ": econ}
    txt = "\n".join(lines)
    print(txt)
    (ROOT / "results/daytrade").mkdir(parents=True, exist_ok=True)
    tag = "_goldfx" if len(sys.argv) > 1 and sys.argv[1] == "goldfx" else ""
    (ROOT / f"results/daytrade/vbo_multi{tag}.txt").write_text(txt, encoding="utf-8")
    pickle.dump(keep, open(ROOT / f"results/daytrade/vbo_multi{tag}_trades.pkl", "wb"))


if __name__ == "__main__":
    main()
