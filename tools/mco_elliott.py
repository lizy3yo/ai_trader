"""More Crypto Online's Elliott "one-two setup" (plan: results/MCO_ELLIOTT_PLAN.md, written before any result).

  python tools/mco_elliott.py   -> results/mco_elliott.txt
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402
from tools.gold_web import load_m1, roll_weights      # noqa: E402

MARKETS = ["BTCUSD", "ETHUSD", "GOLD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD",
           "US500Cash", "US100Cash"]
FX = {"EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"}
VARIANTS = {"default 1h k3/1 both": ("1h", 3.0, 1.0, "both"), "4h k3/1 both": ("4h", 3.0, 1.0, "both"),
            "1h k4/1.5 both": ("1h", 4.0, 1.5, "both"), "1h k3/1 long only": ("1h", 3.0, 1.0, "long")}


import os
if os.environ.get("MCO_WIDE"):
    MARKETS = MARKETS + ["US30Cash", "US2000Cash", "GER40Cash", "UK100Cash", "FRA40Cash", "EU50Cash", "JP225Cash",
                         "HK50Cash", "AUS200Cash", "CA60Cash"]
    VARIANTS = {f"{tf} k{kM}/{km} both": (tf, kM, km, "both") for tf in ("15min", "1h") for kM in (2.5, 3.0)
                for km in (0.5, 0.75, 1.0)}


def make_bars(m1, rule):
    g = m1.resample(rule)
    b = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(), "sp": g.sp.first(),
                      "n": g.close.count()}).dropna()
    b = b[b.n >= {"15min": 8, "1h": 30, "4h": 120}[rule]].drop(columns="n")
    pc = b.c.shift(1)
    b["atr"] = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    dc = b.c.groupby(b.index.normalize()).last()
    sma = dc.rolling(200).mean()
    above = (dc > sma).shift(1)                      # last COMPLETED day
    below = (dc < sma).shift(1)
    day = b.index.normalize()
    b["up"] = above.reindex(day).to_numpy() == True        # noqa: E712
    b["dn"] = below.reindex(day).to_numpy() == True        # noqa: E712
    return b


def zigzag(h, l, atr, k):
    """causal ATR zigzag: list of (type, pivot index, price, confirm index)."""
    N = len(h)
    s = int(np.argmax(np.isfinite(atr)))
    piv = []
    d, ext, ei = 1, h[s], s
    for i in range(s + 1, N):
        a = atr[i]
        if d == 1:
            if h[i] > ext:
                ext, ei = h[i], i
            elif l[i] <= ext - k * a:
                piv.append((1, ei, ext, i))
                d, ext, ei = -1, l[i], i
        else:
            if l[i] < ext:
                ext, ei = l[i], i
            elif h[i] >= ext + k * a:
                piv.append((-1, ei, ext, i))
                d, ext, ei = 1, h[i], i
    return piv


def setups(b, kmaj, kmin, sides):
    o, h, l, c, A = (b[x].to_numpy(float) for x in ("o", "h", "l", "c", "atr"))
    up, dn = b.up.to_numpy(), b.dn.to_numpy()
    M = zigzag(h, l, A, kmaj)
    m = zigzag(h, l, A, kmin)
    mp = np.array([x[1] for x in m])
    out = []
    for j in range(len(M) - 1):
        t0, i0, p0, c0 = M[j]
        t1, i1, p1_, c1 = M[j + 1]
        if t0 == t1:
            continue
        d = 1 if t0 == -1 else -1                 # low then high = bullish wave 1
        if sides == "long" and d < 0:
            continue
        W1 = (p1_ - p0) * d
        if W1 <= 0:
            continue
        lo, hi = np.searchsorted(mp, i0, side="right"), np.searchsorted(mp, i1, side="left")
        inner = [x for x in m[lo:hi] if x[3] <= c1]
        if len(inner) != 4 or [x[0] for x in inner] != [d, -d, d, -d]:
            continue
        q1, q2, q3, q4 = (x[2] * d for x in inner)
        P0, PH = p0 * d, p1_ * d
        if not (q2 > P0 and q3 > q1 and q4 > q1 and PH >= q3):
            continue
        w_1, w_3, w_5 = q1 - P0, q3 - q2, PH - q4
        if w_3 < min(w_1, w_5):
            continue
        k0 = np.searchsorted(mp, i1, side="right")
        nxt = m[k0:k0 + 3]
        if len(nxt) < 3 or [x[0] for x in nxt] != [-d, d, -d]:
            continue
        (_, ia, pa, ca), (_, ib, pb, cb), (_, ic, pc_, cc) = nxt
        if pb * d >= PH:
            continue
        retr = (PH - pc_ * d) / W1
        if not (0.5 <= retr <= 0.786):
            continue
        lvl = (PH - 0.786 * W1) * d
        trig = None
        for t in range(c1 + 1, min(cc + 100, len(c) - 2)):
            if (c[t] - lvl) * d < 0 or (h[t] if d > 0 else -l[t]) > PH:
                break
            if t >= cc and (c[t] - pb) * d > 0:
                trig = t
                break
        if trig is None:
            continue
        if (d > 0 and not up[trig]) or (d < 0 and not dn[trig]):
            continue
        out.append({"t": trig, "d": d, "lvl": lvl, "C": pc_, "W1": W1})
    return out


def simulate(b, S, sym, sx=1.0, swap_on=True, geometry=None, rng=None):
    e_ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    swl = e_["swap_long_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_long_points"] / e_["contract_size"]
    sws = e_["swap_short_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_short_points"] / e_["contract_size"]
    ref = float(b.c.iloc[-1])
    scale = sym not in FX
    o, h, l, c, sp, A = (b[x].to_numpy(float) for x in ("o", "h", "l", "c", "sp", "atr"))
    sp = sp * sx
    rw = roll_weights(b.index)
    step = pd.Series(b.index).diff().median()
    cap = int(pd.Timedelta(days=30) / step)
    N, res, busy = len(c), [], -1
    for s in sorted(S, key=lambda x: x["t"]):
        t, d = s["t"], s["d"]
        if t <= busy or t + 1 >= N:
            continue
        e = t + 1
        px = o[e] + (sp[e] if d > 0 else 0.0)
        if geometry is None:
            stop = s["lvl"] - d * 0.1 * A[t]
            dist = (px - stop) * d
            T1, T2 = s["C"] + d * s["W1"], s["C"] + d * 1.618 * s["W1"]
            if dist <= 0 or (T2 - px) * d < 2 * dist or (T1 - px) * d <= 0:
                continue
        else:
            dist = s["ratio"] * A[t]
            stop, T1, T2 = px - d * dist, px + d * s["r1"] * dist, px + d * s["r2"] * dist
        half = [None, None]
        xi = min(e + cap - 1, N - 1)
        for k in range(e, xi + 1):
            if d > 0:
                if l[k] <= stop:
                    ex = min(stop, o[k]) if k > e else stop
                    half = [ex if half[0] is None else half[0], ex if half[1] is None else half[1]]
                    xi = k
                    break
                if half[0] is None and h[k] >= T1:
                    half[0] = T1
                if h[k] >= T2:
                    half[1] = T2
                    half[0] = half[0] if half[0] is not None else T1
                    xi = k
                    break
            else:
                if h[k] + sp[k] >= stop:
                    ex = max(stop, o[k] + sp[k]) if k > e else stop
                    half = [ex if half[0] is None else half[0], ex if half[1] is None else half[1]]
                    xi = k
                    break
                if half[0] is None and l[k] + sp[k] <= T1:
                    half[0] = T1
                if l[k] + sp[k] <= T2:
                    half[1] = T2
                    half[0] = half[0] if half[0] is not None else T1
                    xi = k
                    break
        last = c[xi] + (sp[xi] if d < 0 else 0.0)
        half = [x if x is not None else last for x in half]
        pnl = ((half[0] - px) + (half[1] - px)) / 2 * d
        if swap_on:
            pnl += (rw[xi] - rw[e]) * (swl if d > 0 else sws) * (px / ref if scale else 1.0)
        res.append({"date": b.index[e].normalize(), "d": d, "m": pnl / dist, "sym": sym, "t": t,
                    "ratio": dist / A[t], "r1": (T1 - px) * d / dist, "r2": (T2 - px) * d / dist})
        busy = xi
    return pd.DataFrame(res)


def random_like(b, T, sym, seed):
    rng = np.random.default_rng(seed)
    S = []
    n = len(b)
    per = {p: (np.searchsorted(b.index.values, np.datetime64(a)), np.searchsorted(b.index.values, np.datetime64(z)))
           for p, (a, z) in PERIODS.items()}
    for _, r in T.iterrows():
        p = next(p for p, (a, z) in PERIODS.items() if pd.Timestamp(a) <= r.date < pd.Timestamp(z))
        lo, hi = per[p]
        if hi - lo < 10:
            continue
        S.append({"t": int(rng.integers(lo, min(hi, n - 2))), "d": int(r.d), "ratio": r.ratio, "r1": r.r1, "r2": r.r2})
    return simulate(b, S, sym, geometry=True)


def one_market(sym):
    m1 = load_m1(sym)
    out = {}
    cache = {}
    for name, (tf, kM, km, sides) in VARIANTS.items():
        if tf not in cache:
            cache[tf] = make_bars(m1, tf)
        b = cache[tf]
        S = setups(b, kM, km, sides)
        T = simulate(b, S, sym)
        r = {"T": T}
        if name.startswith("default") or os.environ.get("MCO_WIDE"):
            r["T2"] = simulate(b, S, sym, sx=2.0)
            r["T0"] = simulate(b, S, sym, sx=0.0, swap_on=False)
            r["R"] = pd.concat([random_like(b, T, sym, s) for s in range(20)]) if len(T) else T
        out[name] = r
    print(f"done {sym}", flush=True)
    return sym, out


def summ(T):
    T = T[T.date >= "2017-01-01"] if len(T) else T
    if len(T) < 20:
        return f"n {len(T)}", {}
    s = stats(T.m.to_numpy(float), T.date.to_numpy())
    per = {p: T[(T.date >= a) & (T.date < z)].m.mean() for p, (a, z) in PERIODS.items()}
    mo = T.date.dt.to_period("M").nunique()
    return (f"n {s['n']:4d} ({s['n'] / mo:4.1f}/mo) win {100 * s['win']:3.0f}% avg {s['avg']:+.3f}R t {s['td']:+5.1f} | "
            f"build {per['build']:+.3f} check {per['check']:+.3f} exam {per['exam']:+.3f}"), {**s, **per}


def main():
    with Pool(6) as pool:
        R = dict(pool.map(one_market, MARKETS))
    L = []
    for name in VARIANTS:
        L.append(f"== {name}")
        allT = []
        for sym in MARKETS:
            T = R[sym][name]["T"]
            txt, s = summ(T)
            flag = " <- watch" if s and all(s[p] > 0 for p in PERIODS) and s["td"] >= 2.5 else ""
            L.append(f"   {sym:10s} {txt}{flag}")
            if len(T):
                allT.append(T)
        txt, s = summ(pd.concat(allT)) if allT else ("none", {})
        L.append(f"   ALL        {txt}")
        if name.startswith("default") or os.environ.get("MCO_WIDE"):
            T2 = pd.concat([R[x][name]["T2"] for x in MARKETS if len(R[x][name]["T2"])])
            T0 = pd.concat([R[x][name]["T0"] for x in MARKETS if len(R[x][name]["T0"])])
            RR = pd.concat([R[x][name]["R"] for x in MARKETS if len(R[x][name]["R"])])
            L.append(f"   double spread: {summ(T2)[0]}")
            L.append(f"   zero costs:    {summ(T0)[0]}")
            _, rs = summ(RR)
            L.append(f"   random entries, same geometry (20 seeds): {summ(RR)[0]}")
            beats = bool(s) and bool(rs) and all(s[p] > rs[p] for p in PERIODS)
            ok = bool(s) and s["n"] >= (150 if os.environ.get("MCO_WIDE") else 0) and s["td"] >= 3 and all(s[p] > 0 for p in PERIODS) and T2.m.mean() > 0 and beats
            L.append(f"   VERDICT {name}: {'PASS' if ok else 'FAIL'} (beats random every period: {beats})")
    txt = "\n".join(L)
    print(txt)
    (ROOT / ("results/mco_elliott_wide.txt" if os.environ.get("MCO_WIDE") else "results/mco_elliott.txt")).write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
