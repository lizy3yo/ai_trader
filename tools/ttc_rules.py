"""The Trading Channel rules (plan: results/TTC_PLAN.md, written before any result).

  python tools/ttc_rules.py   -> results/ttc_rules.txt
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
from tools.gold_web import load_m1                 # noqa: E402
from tools.mco_elliott import zigzag               # noqa: E402

MARKETS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "US500Cash",
           "US100Cash"]
FX = {"EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"}
TFS = ["15min", "1h", "4h"]
RULES = ["R1 pullback+candle", "R2 break+retest", "R3 false-break fade", "R4 harmonic"]
CAP = 200


def make_bars(m1, rule):
    g = m1.resample(rule)
    b = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(), "sp": g.sp.first(),
                      "n": g.close.count()}).dropna()
    b = b[b.n >= {"15min": 8, "1h": 30, "4h": 120}[rule]].drop(columns="n")
    pc = b.c.shift(1)
    b["atr"] = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    b["e20"] = b.c.ewm(span=20, adjust=False).mean()
    b["e50"] = b.c.ewm(span=50, adjust=False).mean()
    return b


def roll_w(times, sym):
    """cumulative swap nights at each timestamp (17:00 NY rollovers)."""
    t0, t1 = times.min().normalize() - pd.Timedelta(days=2), times.max().normalize() + pd.Timedelta(days=2)
    rolls = pd.date_range(t0 + pd.Timedelta(hours=17), t1 + pd.Timedelta(hours=17), freq="D")
    dw = rolls.dayofweek
    if sym in ("BTCUSD", "ETHUSD"):
        w = np.ones(len(rolls))
    elif sym.endswith("Cash"):
        w = np.where(dw >= 5, 0, np.where(dw == 4, 3, 1)).astype(float)
    else:
        w = np.where(dw >= 5, 0, np.where(dw == 2, 3, 1)).astype(float)
    cw = np.r_[0, np.cumsum(w)]
    return cw[np.searchsorted(rolls.values, np.asarray(times, dtype="datetime64[ns]"), side="right")]


# ---------------------------------------------------------------- signals
def sig_r1(b):
    o, h, l, c, A, e20, e50 = (b[x].to_numpy(float) for x in ("o", "h", "l", "c", "atr", "e20", "e50"))
    po, pcl = np.r_[np.nan, o[:-1]], np.r_[np.nan, c[:-1]]
    body, rng = np.abs(c - o), h - l
    out = []
    for d in (1, -1):
        if d > 0:
            trend = (c > e50) & (e20 > e50) & (l <= e20)
            eng = (c > o) & (pcl < po) & (c >= po) & (o <= pcl)
            ham = (np.minimum(o, c) - l >= 2 * body) & (c >= h - rng / 3) & (rng > 0)
            stop = l - A
        else:
            trend = (c < e50) & (e20 < e50) & (h >= e20)
            eng = (c < o) & (pcl > po) & (c <= po) & (o >= pcl)
            ham = (h - np.maximum(o, c) >= 2 * body) & (c <= l + rng / 3) & (rng > 0)
            stop = h + A
        for t in np.flatnonzero(trend & (eng | ham) & np.isfinite(A)):
            out.append({"t": int(t), "d": d, "stop": float(stop[t]), "rr": 1.4})
    return out


def swings(h, l, w):
    """confirmed swing highs / lows: (index, price, confirm index)."""
    N = len(h)
    sh, sl = [], []
    for i in range(w, N - w):
        win_h, win_l = h[i - w:i + w + 1], l[i - w:i + w + 1]
        if h[i] == win_h.max() and (win_h == h[i]).sum() == 1:
            sh.append((i, h[i], i + w))
        if l[i] == win_l.min() and (win_l == l[i]).sum() == 1:
            sl.append((i, l[i], i + w))
    return sh, sl


def latest(sw, N):
    """price of the latest confirmed swing at each bar (NaN if none), and its id."""
    px, idx = np.full(N, np.nan), np.full(N, -1)
    for k, (i, p, cf) in enumerate(sw):
        if cf < N:
            px[cf:] = p
            idx[cf:] = k
    return px, idx


def sig_r2(b):
    h, l, c, o, A, e50 = (b[x].to_numpy(float) for x in ("h", "l", "c", "o", "atr", "e50"))
    N = len(c)
    sh, sl = swings(h, l, 5)
    out = []
    for d, sw in ((1, sh), (-1, sl)):
        lv, li = latest(sw, N)
        used = set()
        t = 1
        while t < N - 1:
            k = li[t]
            if k < 0 or k in used or not np.isfinite(lv[t]) or not np.isfinite(A[t]):
                t += 1
                continue
            L = lv[t]
            if (c[t] - L) * d > 0 and (c[t - 1] - L) * d <= 0:      # break by close
                used.add(k)
                for u in range(t + 1, min(t + 21, N - 1)):
                    near = (l[u] <= L + 0.2 * A[u]) if d > 0 else (h[u] >= L - 0.2 * A[u])
                    good = (c[u] > L and c[u] > o[u] and c[u] > e50[u]) if d > 0 else \
                           (c[u] < L and c[u] < o[u] and c[u] < e50[u])
                    if near and good:
                        out.append({"t": u, "d": d, "stop": float(l[u] - A[u] if d > 0 else h[u] + A[u]), "rr": 1.4})
                        break
                    if (c[u] - L) * d < 0:                         # closed back through: failed break
                        break
            t += 1
    return out


def sig_r3(b):
    h, l, A = (b[x].to_numpy(float) for x in ("h", "l", "atr"))
    N = len(h)
    sh, sl = swings(h, l, 2)
    out = []
    rng = h - l
    size = (rng >= A) & (rng <= 2 * A)
    for d, sw in ((1, sl), (-1, sh)):
        lv, li = latest(sw, N)
        used = set()
        for t in range(1, N - 1):
            k = li[t]
            if k < 0 or k in used or not np.isfinite(lv[t]) or not np.isfinite(A[t]):
                continue
            brk = l[t] < lv[t] if d > 0 else h[t] > lv[t]
            if brk:
                used.add(k)
                if size[t]:
                    out.append({"t": t, "d": d, "stop": float(l[t] - A[t] if d > 0 else h[t] + A[t]), "rr": 1.0})
    return out


def sig_r4(b):
    o, h, l, c, sp, A = (b[x].to_numpy(float) for x in ("o", "h", "l", "c", "sp", "atr"))
    N = len(c)
    Z = zigzag(h, l, A, 2.0)
    out = []
    for j in range(3, len(Z)):
        X, Ap, B, C = Z[j - 3], Z[j - 2], Z[j - 1], Z[j]
        d = 1 if X[0] == -1 else -1                  # X low -> bullish
        x, a, bb, cc = (p[2] * d for p in (X, Ap, B, C))
        XA = a - x
        if XA <= 0:
            continue
        kind = None
        ab = (a - bb) / XA
        if 0.55 <= ab <= 0.70 and cc < a and a - bb > 0 and 0.382 <= (cc - bb) / (a - bb) <= 0.886:
            D, tgt_base, kind = a - 0.786 * XA, a, "gartley"
        elif 0.382 <= ab <= 0.618 and 1.272 <= (cc - x) / XA <= 1.414:
            D, tgt_base, kind = cc - 0.786 * (cc - x), cc, "cypher"
        if kind is None:
            continue
        stop = x - 0.1 * A[C[3]]
        if stop >= D:
            continue
        T = D + 0.382 * (tgt_base - D)
        cf = C[3]
        for u in range(cf + 1, min(cf + 101, N - 1)):
            # long: buy limit at ask = D -> bid low must reach D - sp ; short: sell limit at bid -D(neg) -> high reaches D
            if d > 0:
                if h[u] > cc:
                    break
                if l[u] + sp[u] <= D:
                    px = min(D, o[u] + sp[u])
                    out.append({"t": u - 1, "d": 1, "stop": stop, "tgt": T, "px": px, "e": u, "kind": kind})
                    break
            else:
                if -l[u] > cc:
                    break
                if -h[u] <= D:
                    px = max(-D, o[u])
                    out.append({"t": u - 1, "d": -1, "stop": -stop, "tgt": -T, "px": px, "e": u, "kind": kind})
                    break
    return out


SIG = {"R1 pullback+candle": sig_r1, "R2 break+retest": sig_r2, "R3 false-break fade": sig_r3, "R4 harmonic": sig_r4}


# ---------------------------------------------------------------- simulation
def simulate(b, S, sym, sx=1.0, swap_on=True):
    e_ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    swl = e_["swap_long_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_long_points"] / e_["contract_size"]
    sws = e_["swap_short_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_short_points"] / e_["contract_size"]
    ref = float(b.c.iloc[-1])
    scale = sym not in FX
    o, h, l, c, sp, A = (b[x].to_numpy(float) for x in ("o", "h", "l", "c", "sp", "atr"))
    sp_raw = sp
    sp = sp * sx
    rw = roll_w(b.index, sym)
    N, res, busy = len(c), [], -1
    for s in sorted(S, key=lambda x: x.get("e", x["t"] + 1)):
        d = s["d"]
        e = s.get("e", s["t"] + 1)
        if e <= busy or e >= N:
            continue
        if "px" in s:                                 # limit order fill
            px = s["px"] + ((sx - 1.0) * sp_raw[e] if d > 0 else 0.0)     # long limit fills at the ask
            stop, tgt = s["stop"], s["tgt"]
            dist = (px - stop) * d
            if dist <= 0 or (tgt - px) * d <= 0:
                continue
        else:
            px = o[e] + (sp[e] if d > 0 else 0.0)
            if "ratio" in s:
                dist = s["ratio"] * A[s["t"]]
                stop = px - d * dist
            else:
                stop = s["stop"]
                dist = (px - stop) * d
            if not np.isfinite(dist) or dist <= 0:
                continue
            tgt = px + d * s["rr"] * dist
        xi, ex = min(e + CAP - 1, N - 1), None
        for k in range(e, xi + 1):
            if d > 0:
                if l[k] <= stop:
                    ex = min(stop, o[k]) if k > e else stop
                    xi = k
                    break
                if h[k] >= tgt:
                    ex = max(tgt, o[k]) if k > e else tgt
                    xi = k
                    break
            else:
                if h[k] + sp[k] >= stop:
                    ex = max(stop, o[k] + sp[k]) if k > e else stop
                    xi = k
                    break
                if l[k] + sp[k] <= tgt:
                    ex = min(tgt, o[k] + sp[k]) if k > e else tgt
                    xi = k
                    break
        if ex is None:
            ex = c[xi] + (sp[xi] if d < 0 else 0.0)
        pnl = (ex - px) * d
        if swap_on:
            pnl += (rw[xi] - rw[e]) * (swl if d > 0 else sws) * (px / ref if scale else 1.0)
        res.append({"date": b.index[e].normalize(), "d": d, "m": pnl / dist, "sym": sym, "t": s["t"],
                    "ratio": dist / A[s["t"]] if A[s["t"]] > 0 else np.nan, "rr": (tgt - px) * d / dist})
        busy = xi
    return pd.DataFrame(res)


def random_like(b, T, sym, seed):
    rng = np.random.default_rng(seed)
    n = len(b)
    vals = b.index.values
    per = {p: (np.searchsorted(vals, np.datetime64(a)), np.searchsorted(vals, np.datetime64(z))) for p, (a, z) in PERIODS.items()}
    S = []
    for r in T.itertuples():
        if not np.isfinite(r.ratio):
            continue
        p = next((p for p, (a, z) in PERIODS.items() if pd.Timestamp(a) <= r.date < pd.Timestamp(z)), None)
        if p is None:
            continue
        lo, hi = per[p]
        lo = max(lo, 20)
        if hi - lo < 10:
            continue
        S.append({"t": int(rng.integers(lo, min(hi, n - 2))), "d": int(r.d), "ratio": r.ratio, "rr": r.rr})
    return simulate(b, S, sym)


def one_market(sym):
    m1 = load_m1(sym)
    out = {}
    for tf in TFS:
        b = make_bars(m1, tf)
        for rule in RULES:
            S = SIG[rule](b)
            T = simulate(b, S, sym)
            r = {"T": T, "T2": simulate(b, S, sym, sx=2.0), "T0": simulate(b, S, sym, sx=0.0, swap_on=False)}
            r["R"] = pd.concat([random_like(b, T, sym, s) for s in range(20)]) if len(T) else T
            out[(rule, tf)] = r
        print(f"done {sym} {tf}", flush=True)
    return sym, out


def summ(T):
    T = T[T.date >= "2017-01-01"] if len(T) else T
    if len(T) < 20:
        return f"n {len(T)}", {}
    s = stats(T.m.to_numpy(float), T.date.to_numpy())
    per = {p: T[(T.date >= a) & (T.date < z)].m.mean() for p, (a, z) in PERIODS.items()}
    mo = T.date.dt.to_period("M").nunique()
    return (f"n {s['n']:5d} ({s['n'] / mo:5.1f}/mo) win {100 * s['win']:3.0f}% avg {s['avg']:+.3f}R t {s['td']:+5.1f} | "
            f"build {per['build']:+.3f} check {per['check']:+.3f} exam {per['exam']:+.3f}"), {**s, **per}


def main():
    with Pool(6) as pool:
        R = dict(pool.map(one_market, MARKETS))
    L = []
    for rule in RULES:
        for tf in TFS:
            key = (rule, tf)
            L.append(f"== {rule} {tf}")
            allT = []
            for sym in MARKETS:
                T = R[sym][key]["T"]
                txt, s = summ(T)
                flag = " <- watch" if s and all(s[p] > 0 for p in PERIODS) and s["td"] >= 2.5 else ""
                L.append(f"   {sym:10s} {txt}{flag}")
                if len(T):
                    allT.append(T)
            if not allT:
                L.append("   ALL        none")
                continue
            txt, s = summ(pd.concat(allT))
            L.append(f"   ALL        {txt}")
            cat = lambda k: pd.concat([R[x][key][k] for x in MARKETS if len(R[x][key][k])])   # noqa: E731
            T2, T0, RR = cat("T2"), cat("T0"), cat("R")
            L.append(f"   double spread: {summ(T2)[0]}")
            L.append(f"   zero costs:    {summ(T0)[0]}")
            _, rs = summ(RR)
            L.append(f"   random entries, same geometry (20 seeds): {summ(RR)[0]}")
            beats = bool(s) and bool(rs) and all(s[p] > rs[p] for p in PERIODS)
            ok = bool(s) and s["n"] >= 150 and s["td"] >= 3 and all(s[p] > 0 for p in PERIODS) and T2.m.mean() > 0 and beats
            L.append(f"   VERDICT {rule} {tf}: {'PASS' if ok else 'FAIL'} (beats random every period: {beats})")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/ttc_rules.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
