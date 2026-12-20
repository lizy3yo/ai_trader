"""Breakout Pro 2: hold strong breakout winners overnight. Plan: results/VBO_OVERNIGHT_PLAN.md.

  python tools/vbo_overnight.py   -> results/daytrade/vbo_overnight.txt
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
from tools.vbo_exits import load as load_sessions, pstat      # noqa: E402

SWAP = {"US100Cash": (-4.48, 0.65), "US500Cash": (-1.32, 0.19)}       # %/yr of price, long / short (XM)
VARS = ["H1", "H2", "H3", "H4"]


def load_full(sym):
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    lt = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(t=lt.dt.tz_localize(None)).dropna(subset=["t"]).sort_values("t").drop_duplicates("t").reset_index(drop=True)
    return (d.t.to_numpy("datetime64[m]"), d.open.to_numpy(float), d.high.to_numpy(float), d.low.to_numpy(float),
            d.close.to_numpy(float), d.spread.to_numpy(float) * float(econ["point"]))


def base_trade(x, u, pv, spx, k=0.5):
    o, h, l, c = x["o"], x["h"], x["l"], x["c"]
    sp = x["sp"] * spx
    o0 = o[0]
    bl, sl = o0 + k * pv, o0 - k * pv
    hl, hs = np.flatnonzero(h + sp >= bl), np.flatnonzero(l <= sl)
    jl = hl[0] if len(hl) else 10 ** 9
    js = hs[0] if len(hs) else 10 ** 9
    if jl == js:
        return None
    d, j = (1, jl) if jl < js else (-1, js)
    j += 1
    if j >= len(o):
        return None
    px = o[j] + (sp[j] if d > 0 else 0.0)
    stop = max(px - 2 * u, o0) if d > 0 else min(px + 2 * u, o0 + sp[j])
    dist = abs(px - stop)
    if dist <= 0:
        return None
    for i in range(j, len(o)):
        if d > 0 and l[i] <= stop:
            return dict(d=d, px=px, stop=stop, dist=dist, R=(min(stop, o[i]) - px) / dist, open=False)
        if d < 0 and h[i] + sp[i] >= stop:
            return dict(d=d, px=px, stop=stop, dist=dist, R=(px - max(stop, o[i] + sp[i])) / dist, open=False)
    ex = c[-1] + (sp[-1] if d < 0 else 0.0)
    hi, lo = h.max(), l.min()
    pos = (c[-1] - lo) / (hi - lo) if hi > lo else 0.5
    return dict(d=d, px=px, stop=stop, dist=dist, R=(ex - px) * d / dist, open=True, ex=ex,
                strong=(pos >= 0.8) if d > 0 else (pos <= 0.2))


def walk(F, a, b, d, stop, spx):
    """Check the stop on full minutes a..b-1; return the stop fill or None."""
    t, o, h, l, c, sp = F
    if b <= a:
        return None
    if d > 0:
        hit = np.flatnonzero(l[a:b] <= stop)
        if len(hit):
            i = a + hit[0]
            return min(stop, o[i])
    else:
        hit = np.flatnonzero(h[a:b] + sp[a:b] * spx >= stop)
        if len(hit):
            i = a + hit[0]
            return max(stop, o[i] + sp[i] * spx)
    return None


def run(sym, days, unit, prev, F, spx):
    t, o, h, l, c, sp = F
    lr, sr = SWAP[sym]
    rows = []
    for n in range(len(days) - 1):
        x, nx = days[n], days[n + 1]
        if not (np.isfinite(unit[n]) and np.isfinite(prev[n]) and unit[n] > 0) or x["date"] < pd.Timestamp("2017-01-01"):
            continue
        b = base_trade(x, unit[n], prev[n], spx)
        if b is None:
            continue
        d, px, dist = b["d"], b["px"], b["dist"]
        dt = np.datetime64(x["date"].strftime("%Y-%m-%d") + "T15:54")
        i0 = np.searchsorted(t, dt)
        nd = nx["date"].strftime("%Y-%m-%d")
        i1 = np.searchsorted(t, np.datetime64(nd + "T09:30"))
        i10 = np.searchsorted(t, np.datetime64(nd + "T10:00"))
        i2 = np.searchsorted(t, np.datetime64(nd + "T15:55"))
        ok = i0 < len(t) and t[i0] == dt and i1 < len(t) and t[i1] == np.datetime64(nd + "T09:30") and i2 <= len(t)
        nights = (nx["date"] - x["date"]).days
        swap = px * ((lr if d > 0 else sr) / 100 / 360) * nights          # price units, + = credit
        row = dict(date=x["date"], base=b["R"], ctrl=np.nan)
        if ok:
            # control: close -> next open in the trade direction, every breakout day, no stop
            c_ex = c[i0] + (sp[i0] * spx if d < 0 else 0.0)
            n_ex = o[i1] + (sp[i1] * spx if d < 0 else 0.0)
            row["ctrl"] = ((n_ex - c_ex) * d + swap) / dist
        for v in VARS:
            held = ok and b["open"] and b["R"] > 0 and (b["strong"] if v != "H2" else True)
            if not held:
                row[v], row[v + "_leg"] = b["R"], np.nan
                continue
            end = {"H1": i1, "H2": i1, "H3": i10, "H4": i2}[v]
            fill = walk(F, i0 + 1, end, d, b["stop"], spx)
            if fill is None:
                if v == "H4":
                    fill = c[end - 1] + (sp[end - 1] * spx if d < 0 else 0.0)
                else:
                    fill = o[end] + (sp[end] * spx if d < 0 else 0.0)
            R = ((fill - px) * d + swap) / dist
            row[v], row[v + "_leg"] = R, R - b["R"]
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    L = ["BREAKOUT PRO 2 - hold strong winners overnight (dollars a trade at $10 risk; XM spread + swap; bot fill)", ""]
    verdict = {}
    for sym in ("US100Cash", "US500Cash"):
        days, unit, prev = load_sessions(sym)
        F = load_full(sym)
        for spx in (1.0, 2.0):
            T = run(sym, days, unit, prev, F, spx)
            base = pstat(T.assign(m=T.base))
            L.append(f"== {sym}{' spread x2' if spx > 1 else ''}: BASE " + " | ".join(
                f"{p} {base[p]['n']} tr ${10 * base[p]['avg']:+.2f}/tr Sh {base[p]['sh']:.2f}" for p in PERIODS))
            for v in VARS:
                s = pstat(T.assign(m=T[v]))
                parts, ok = [], True
                for p, (a, z) in PERIODS.items():
                    P = T[(T.date >= a) & (T.date < z)]
                    leg = P[v + "_leg"].dropna()
                    ctrl = P.ctrl.dropna().mean()
                    st = stats(leg.to_numpy(float), P.loc[leg.index, "date"].to_numpy()) if len(leg) > 5 else {}
                    lt = st.get("td", np.nan)
                    good = s[p]["avg"] > base[p]["avg"] and s[p]["sh"] > base[p]["sh"] and len(leg) > 0 \
                        and leg.mean() > 0 and leg.mean() > ctrl and (p != "build" or lt >= 2)
                    ok &= bool(good)
                    parts.append(f"{p} ${10 * s[p]['avg']:+.2f}/tr Sh {s[p]['sh']:.2f}, held {len(leg)} leg ${10 * leg.mean():+.2f} "
                                 f"t {lt:+.1f} (every day ${10 * ctrl:+.2f})")
                verdict.setdefault(v, []).append(ok)
                L.append(f"   {v}: " + " | ".join(parts) + ("  BETTER" if ok else ""))
            L.append("")
    L.append("== verdict (US100 normal, US100 x2, US500 normal, US500 x2 all needed)")
    for v, b in verdict.items():
        L.append(f"   {v}: {['yes' if x else 'no' for x in b]} -> {'PASS' if all(b) else 'fail'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/daytrade/vbo_overnight.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
