"""Market Reader: open-type playbook (follow / fade / breakout, buy or sell). Plan: results/MARKET_READER_PLAN.md.

  python tools/market_reader.py   -> results/daytrade/market_reader.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402

MK = {"US100Cash": ("America/New_York", 570, 955), "US500Cash": ("America/New_York", 570, 955),
      "US30Cash": ("America/New_York", 570, 955), "GER40Cash": ("Europe/Berlin", 540, 1045)}
GATE = ("US100Cash", "US500Cash")


def load(sym):
    tz, s0, s1 = MK[sym]
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    lt = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert(tz)
    d = d.assign(lct=lt.dt.tz_localize(None)).dropna(subset=["lct"]).sort_values("lct").drop_duplicates("lct")
    mn = (d.lct.dt.hour * 60 + d.lct.dt.minute).to_numpy()
    d = d.assign(mn=mn)[(mn >= s0) & (mn < s1)].reset_index(drop=True)
    d["date"] = d.lct.dt.normalize()
    d["sp"] = d.spread.astype(float) * float(econ["point"])
    days = []
    for dt, g in d.groupby("date"):
        if len(g) < 0.8 * (s1 - s0) or g.mn.iloc[0] != s0:
            continue
        days.append({"date": dt, "o": g.open.to_numpy(float), "h": g.high.to_numpy(float), "l": g.low.to_numpy(float),
                     "c": g.close.to_numpy(float), "sp": g.sp.to_numpy(float), "mn": g.mn.to_numpy()})
    rng = np.array([x["h"].max() - x["l"].min() for x in days])
    atr = pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
    return days, atr, s0


def run_trade(x, i, d, stop, tgt, sp):
    o, h, l, c = x["o"], x["h"], x["l"], x["c"]
    px = o[i] + (sp[i] if d > 0 else 0.0)
    for k in range(i, len(o)):
        if d > 0:
            if l[k] <= stop:
                return px, min(stop, o[k])
            if tgt is not None and h[k] >= tgt:
                return px, max(tgt, o[k])
        else:
            if h[k] + sp[k] >= stop:
                return px, max(stop, o[k] + sp[k])
            if tgt is not None and l[k] + sp[k] <= tgt:
                return px, min(tgt, o[k] + sp[k])
    return px, c[-1] + (sp[-1] if d < 0 else 0.0)


def day_trade(x, pd_, atr, s0, hi_p=0.75, lo_p=0.25, wq=0.25, spx=1.0):
    o, h, l, c, mn = x["o"], x["h"], x["l"], x["c"], x["mn"]
    sp = x["sp"] * spx
    PDH, PDL, PDC = pd_
    i10 = np.searchsorted(mn, s0 + 30)
    if i10 >= len(o) - 1 or mn[i10] != s0 + 30:
        return None
    O, ORH, ORL, C30 = o[0], h[:i10].max(), l[:i10].min(), c[i10 - 1]
    if ORH <= ORL:
        return None
    P, W = (C30 - ORL) / (ORH - ORL), (ORH - ORL) / atr
    case = None
    if O > PDH and C30 > O and P >= hi_p:
        case, d, i, stop, tgt = "A", 1, i10, ORL, None
    elif O < PDL and C30 < O and P <= lo_p:
        case, d, i, stop, tgt = "A", -1, i10, ORH, None
    elif O > PDH and C30 < O and P <= lo_p:
        case, d, i, stop, tgt = "B", -1, i10, ORH, PDC
    elif O < PDL and C30 > O and P >= hi_p:
        case, d, i, stop, tgt = "B", 1, i10, ORL, PDC
    elif PDL <= O <= PDH and W < wq:
        up = np.flatnonzero(h[i10:] + sp[i10:] >= ORH)
        dn = np.flatnonzero(l[i10:] <= ORL)
        ju = up[0] if len(up) else 10 ** 9
        jd = dn[0] if len(dn) else 10 ** 9
        if ju == jd:
            return None
        d = 1 if ju < jd else -1
        i = i10 + min(ju, jd) + 1
        if i >= len(o):
            return None
        case, stop, tgt = "C", (ORL if d > 0 else ORH), None
    if case is None:
        return None
    px = o[i] + (sp[i] if d > 0 else 0.0)
    dist = (px - stop) * d
    if dist < 0.1 * atr:
        return None
    if dist > atr:
        stop, dist = px - d * atr, atr
    if tgt is not None and (tgt - px) * d <= 0:
        return None
    px, ex = run_trade(x, i, d, stop, tgt, sp)
    return x["date"], case, d, (ex - px) * d / dist


def run(days, atr, s0, **kw):
    rows = []
    for n in range(1, len(days)):
        if not np.isfinite(atr[n]) or atr[n] <= 0:
            continue
        p = days[n - 1]
        r = day_trade(days[n], (p["h"].max(), p["l"].min(), p["c"][-1]), atr[n], s0, **kw)
        if r:
            rows.append(r)
    T = pd.DataFrame(rows, columns=["date", "case", "dir", "m"])
    return T[T.date >= "2017-01-01"].reset_index(drop=True)


def per(T):
    out = {}
    for p, (a, z) in PERIODS.items():
        s = T[(T.date >= a) & (T.date < z)]
        st = stats(s.m.to_numpy(float), s.date.to_numpy())
        out[p] = (len(s), s.m.mean() if len(s) else np.nan, st.get("td", np.nan), (s.m > 0).mean() if len(s) else np.nan)
    return out


def fmt(o):
    return " | ".join(f"{p} {v[0]:4d} tr win {100 * v[3]:3.0f}% ${10 * v[1]:+.2f}/tr t {v[2]:+.1f}" for p, v in o.items())


def main():
    L = ["MARKET READER - open-type playbook (dollars a trade at $10 risk, XM minute spread, bot fill)", ""]
    verdict = {}
    for sym in MK:
        days, atr, s0 = load(sym)
        T = run(days, atr, s0)
        o = per(T)
        L.append(f"== {sym}{'' if sym in GATE else ' (information only)'}")
        L.append(f"   ALL (A+B+C)       {fmt(o)}")
        for cs, nm in (("A", "A open-drive"), ("B", "B gap rejected"), ("C", "C quiet breakout")):
            L.append(f"   {nm:17s} {fmt(per(T[T.case == cs]))}")
        Tp = run(days, atr, s0, hi_p=0.67, lo_p=0.33, wq=0.33)
        Ts = run(days, atr, s0, spx=2.0)
        op, os_ = per(Tp), per(Ts)
        L.append(f"   thresholds moved  {fmt(op)}")
        L.append(f"   double spread     {fmt(os_)}")
        b, c, e = o["build"], o["check"], o["exam"]
        ok = (b[2] >= 3 and b[1] >= 0.05 and c[1] > 0 and c[2] >= 1.5 and e[1] > 0 and op["build"][1] > 0 and os_["build"][1] > 0)
        months = T.date.dt.to_period("M").nunique()
        L.append(f"   {len(T) / months:.1f} trades a month, ${10 * T.m.mean() * len(T) / months:+.0f} a month at $10 risk -> {'PASS' if ok else 'fail'}")
        L.append("")
        if sym in GATE:
            verdict[sym] = ok
    L.append(f"== verdict (needs US100 and US500): {verdict} -> {'PASS' if all(verdict.values()) else 'FAIL'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/daytrade/market_reader.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
