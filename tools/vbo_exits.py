"""Breakout Pro: exit variants for the US100 / US500 volatility breakout. Plan: results/VBO_EXITS_PLAN.md.

  python tools/vbo_exits.py   -> results/daytrade/vbo_exits.txt (+ vbo_exits_trades.pkl)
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

S0, S1 = 9 * 60 + 30, 15 * 60 + 55
VARIANTS = ["BASE", "BE1", "TP1", "TP2", "TP3", "TRAIL1", "TRAIL_AFTER1", "HALF", "HALF_TP2", "TIME12", "TIME14", "VWAP"]


def load(sym):
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    lt = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(lct=lt.dt.tz_localize(None)).dropna(subset=["lct"]).sort_values("lct").drop_duplicates("lct")
    mins = (d.lct.dt.hour * 60 + d.lct.dt.minute).to_numpy()
    d = d.assign(mn=mins)[(mins >= S0) & (mins < S1)].reset_index(drop=True)
    d["date"] = d.lct.dt.normalize()
    d["sp"] = d.spread.astype(float) * float(econ["point"])
    days = []
    for dt, g in d.groupby("date"):
        if len(g) < 0.8 * (S1 - S0) or g.mn.iloc[0] != S0:
            continue
        days.append({"date": dt, "o": g.open.to_numpy(float), "h": g.high.to_numpy(float), "l": g.low.to_numpy(float),
                     "c": g.close.to_numpy(float), "sp": g.sp.to_numpy(float), "v": g.tick_volume.to_numpy(float),
                     "mn": g.mn.to_numpy()})
    rng = np.array([x["h"].max() - x["l"].min() for x in days])
    unit = 0.5 * pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
    prev = np.r_[np.nan, rng[:-1]]
    return days, unit, prev


def trade(x, u, pv, var, spx=1.0, k=0.5):
    o, h, l, c, mn = x["o"], x["h"], x["l"], x["c"], x["mn"]
    sp = x["sp"] * spx
    o0 = o[0]
    bl, sl = o0 + k * pv, o0 - k * pv
    hl = np.flatnonzero(h + sp >= bl)
    hs = np.flatnonzero(l <= sl)
    jl = hl[0] if len(hl) else 10 ** 9
    js = hs[0] if len(hs) else 10 ** 9
    if jl == js:
        return None
    d, j = (1, jl) if jl < js else (-1, js)
    j += 1                                                   # bot fill: next minute's open
    if j >= len(o):
        return None
    px = o[j] + (sp[j] if d > 0 else 0.0)
    stop = max(px - 2 * u, o0) if d > 0 else min(px + 2 * u, o0 + sp[j])
    dist = abs(px - stop)
    if dist <= 0:
        return None
    if var.startswith("HALF"):
        dist *= 0.5
        stop = px - d * dist
    tgt = {"TP1": 1, "TP2": 2, "TP3": 3, "HALF_TP2": 2}.get(var)
    tgt = px + d * tgt * dist if tgt else None
    tend = {"TIME12": 12 * 60, "TIME14": 14 * 60}.get(var)
    if var == "VWAP":
        tp = (h + l + c) / 3
        vw = np.cumsum(tp * x["v"]) / np.maximum(np.cumsum(x["v"]), 1e-9)
    best = px
    armed = var == "TRAIL1"
    exit_px = None
    for i in range(j, len(o)):
        if tend is not None and mn[i] >= tend:
            exit_px = o[i] + (sp[i] if d < 0 else 0.0)
            break
        if d > 0:
            if l[i] <= stop:
                exit_px = min(stop, o[i])
                break
            if tgt is not None and h[i] >= tgt:
                exit_px = max(tgt, o[i])
                break
            best = max(best, h[i])
        else:
            if h[i] + sp[i] >= stop:
                exit_px = max(stop, o[i] + sp[i])
                break
            if tgt is not None and l[i] + sp[i] <= tgt:
                exit_px = min(tgt, o[i] + sp[i])
                break
            best = min(best, l[i] + sp[i])
        gain = (best - px) * d
        if var == "BE1" and gain >= dist:
            stop = max(stop, px) if d > 0 else min(stop, px)
        if var == "TRAIL_AFTER1" and gain >= dist:
            armed = True
        if armed:
            ns = best - d * dist
            stop = max(stop, ns) if d > 0 else min(stop, ns)
        if var == "VWAP" and i + 1 < len(o) and (c[i] - vw[i]) * d < 0:
            exit_px = o[i + 1] + (sp[i + 1] if d < 0 else 0.0)
            break
    if exit_px is None:
        exit_px = c[-1] + (sp[-1] if d < 0 else 0.0)
    pnl = (exit_px - px) * d
    return x["date"], d, pnl / dist


def pstat(T):
    out = {}
    for p, (a, z) in PERIODS.items():
        s = T[(T.date >= a) & (T.date < z)]
        st = stats(s.m.to_numpy(float), s.date.to_numpy())
        yrs = (min(pd.Timestamp(z), T.date.max() + pd.Timedelta(days=1)) - pd.Timestamp(a)).days / 365.25
        sh = s.m.mean() / s.m.std() * np.sqrt(len(s) / yrs) if len(s) > 2 else np.nan
        out[p] = dict(n=len(s), avg=s.m.mean(), t=st.get("td", np.nan), sh=sh, mo=len(s) / (yrs * 12),
                      win=(s.m > 0).mean())
    return out


def main():
    L = ["BREAKOUT PRO - exit variants (dollars a trade at $10 risk; Sh = avg/sd x sqrt(trades a year); bot fill, XM spread)", ""]
    res, keep = {}, {}
    for sym in ("US100Cash", "US500Cash"):
        days, unit, prev = load(sym)
        L.append(f"== {sym}")
        base = None
        for spx in (1.0, 2.0):
            for var in VARIANTS:
                rows = [r for n, x in enumerate(days)
                        if np.isfinite(unit[n]) and np.isfinite(prev[n]) and unit[n] > 0
                        and (r := trade(x, unit[n], prev[n], var, spx)) is not None]
                T = pd.DataFrame(rows, columns=["date", "dir", "m"])
                T = T[T.date >= "2017-01-01"].reset_index(drop=True)
                s = pstat(T)
                if var == "BASE":
                    base = s
                    keep[(sym, spx)] = {}
                keep[(sym, spx)][var] = T
                better = var != "BASE" and all(s[p]["avg"] > base[p]["avg"] and s[p]["sh"] > base[p]["sh"] for p in PERIODS) \
                    and s["build"]["t"] >= 3
                res.setdefault((var, spx), []).append(better)
                L.append(f"  {'spread x2 ' if spx > 1 else ''}{var:13s} " + " | ".join(
                    f"{p} {s[p]['n']:4d} tr win {100 * s[p]['win']:3.0f}% ${10 * s[p]['avg']:+.2f}/tr t {s[p]['t']:+.1f} Sh {s[p]['sh']:.2f}"
                    for p in PERIODS) + f"  ${10 * s['exam']['avg'] * s['exam']['mo']:+.0f}/mo exam {'BETTER' if better else ''}")
            L.append("")
    L.append("== verdict: better than BASE in all 3 periods on BOTH indices, and still better with double spread")
    for var in VARIANTS[1:]:
        a, b = res[(var, 1.0)], res[(var, 2.0)]
        ok = all(a) and all(b)
        L.append(f"  {var:13s} normal spread US100 {'yes' if a[0] else 'no '} US500 {'yes' if a[1] else 'no '} | "
                 f"double spread US100 {'yes' if b[0] else 'no '} US500 {'yes' if b[1] else 'no '} -> {'PASS' if ok else 'fail'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/daytrade/vbo_exits.txt").write_text(txt, encoding="utf-8")
    pickle.dump(keep, open(ROOT / "results/daytrade/vbo_exits_trades.pkl", "wb"))


if __name__ == "__main__":
    main()
