"""Adaptive strategy picker (plan: results/ADAPTIVE_PLAN.md, written before any result).

  python tools/adaptive.py trades   -> data/adaptive/trades.pkl  (every library entry x market, full history)
  python tools/adaptive.py pick     -> results/adaptive.txt      (walk-forward picker, blind 2019-2026)
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import stats               # noqa: E402
from tools.gold_web import load_m1                 # noqa: E402
from tools.ttc_rules import roll_w                 # noqa: E402

FOCUS = ["GOLD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
OTHER = ["BTCUSD", "ETHUSD", "US500Cash", "US100Cash", "US30Cash", "US2000Cash", "GER40Cash", "UK100Cash", "FRA40Cash",
         "EU50Cash", "JP225Cash", "HK50Cash", "AUS200Cash", "CA60Cash"]
MARKETS = FOCUS + OTHER
FX = set(FOCUS[1:])
CAP = 300
OUT = ROOT / "data/adaptive"
PER = {"2019-22": ("2019-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2027-01-01")}


def make_bars(m1, tf):
    if tf == "D":
        g = m1.resample("1D", offset="17h")
        need = 300
    else:
        g = m1.resample(tf)
        need = {"1h": 30, "4h": 120}[tf]
    b = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(), "sp": g.sp.first(),
                      "n": g.close.count()}).dropna()
    b = b[b.n >= need].drop(columns="n")
    pc = b.c.shift(1)
    b["atr"] = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    return b


def ema(x, n):
    return x.ewm(span=n, adjust=False).mean()


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def library(b):
    """yield (name, entry_long, exit_long, entry_short, exit_short, stop_mult, cap)."""
    c, h, l, A = b.c, b.h, b.l, b.atr
    out = []
    for N in (20, 50, 100):
        hh, ll = h.rolling(N).max().shift(1), l.rolling(N).min().shift(1)
        hx, lx = h.rolling(N // 2).max().shift(1), l.rolling(N // 2).min().shift(1)
        out.append((f"F1 donchian {N}", c > hh, c < lx, c < ll, c > hx, 2.5, CAP))
    for f, s in ((10, 40), (20, 100), (50, 200)):
        ef, es = ema(c, f), ema(c, s)
        up, dn = (ef > es) & (ef.shift(1) <= es.shift(1)), (ef < es) & (ef.shift(1) >= es.shift(1))
        out.append((f"F2 ema {f}/{s}", up, dn, dn, up, 3.0, CAP))
    for L in (20, 50):
        e = ema(c, L)
        for k in (1.5, 2.5):
            out.append((f"F3 keltner {L} {k}", c > e + k * A, c < e, c < e - k * A, c > e, 2.0, CAP))
    e200, r2 = ema(c, 200), rsi(c, 2)
    for th in (5, 15):
        out.append((f"F4 trend dip rsi2<{th}", (c > e200) & (r2 < th), r2 > 70, (c < e200) & (r2 > 100 - th), r2 < 30, 3.0, 20))
    m20, s20 = c.rolling(20).mean(), c.rolling(20).std()
    for k in (2.0, 2.5):
        out.append((f"F5 band revert {k}", c < m20 - k * s20, c > m20, c > m20 + k * s20, c < m20, 2.5, 50))
    for N in (50, 100, 200):
        roc = c / c.shift(N) - 1
        up, dn = (roc > 0) & (roc.shift(1) <= 0), (roc < 0) & (roc.shift(1) >= 0)
        out.append((f"F6 momentum {N}", up, dn, dn, up, 3.0, CAP))
    return out


def next_true(x):
    """index of the first True at or after each position (len if none)."""
    N = len(x)
    idx = np.where(x, np.arange(N), N)
    return np.minimum.accumulate(idx[::-1])[::-1]


def sim(b, E, X, d, sm, cap, sym, econ, rw, sx=1.0):
    o, h, l, c, A = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "atr"))
    sp = b.sp.to_numpy(float) * sx
    N = len(c)
    E = np.asarray(E, bool) & np.isfinite(A)
    X = np.asarray(X, bool)
    t = np.flatnonzero(E[:-2])
    if len(t) == 0:
        return None
    e = t + 1
    px = o[e] + (sp[e] if d > 0 else 0.0)
    stop = px - d * sm * A[t]
    nx = next_true(X)
    xs = nx[e]                                           # first exit-signal bar at/after entry
    # pad so every window has cap bars
    pad = cap + 2
    if d > 0:
        arr = np.r_[l, np.full(pad, np.inf)]
        W = sliding_window_view(arr, cap)[e]
        hit = W <= stop[:, None]
    else:
        arr = np.r_[h + sp, np.full(pad, -np.inf)]
        W = sliding_window_view(arr, cap)[e]
        hit = W >= stop[:, None]
    any_hit = hit.any(1)
    ks = np.where(any_hit, e + hit.argmax(1), N + cap + 10)
    capend = np.minimum(e + cap - 1, N - 1)
    sig_exit = np.where(xs + 1 <= N - 1, xs + 1, N + cap + 10)
    # decide exit: stop at ks (if ks <= xs i.e. before signal-exit bar's open), else signal at open of xs+1, else cap
    use_stop = (ks <= np.minimum(xs, capend))
    use_sig = ~use_stop & (sig_exit <= capend)
    xi = np.where(use_stop, ks, np.where(use_sig, sig_exit, capend)).astype(int)
    xi = np.minimum(xi, N - 1)
    oo = o[xi] + (sp[xi] if d < 0 else 0.0)
    cc = c[xi] + (sp[xi] if d < 0 else 0.0)
    stop_px = np.where(xi > e, (np.minimum(stop, oo) if d > 0 else np.maximum(stop, oo)), stop)
    ex = np.where(use_stop, stop_px, np.where(use_sig, oo, cc))
    # greedy: one trade at a time
    keep, last = [], -1
    for i in range(len(t)):
        if e[i] > last:
            keep.append(i)
            last = xi[i]
    keep = np.array(keep)
    e, t, px, ex, xi = e[keep], t[keep], px[keep], ex[keep], xi[keep]
    dist = sm * A[t]
    swl, sws, ref, scale = econ
    pnl = (ex - px) * d + (rw[xi] - rw[e]) * (swl if d > 0 else sws) * (px / ref if scale else 1.0)
    return pd.DataFrame({"entry": b.index[e], "exit": b.index[xi], "R": pnl / dist})


def one_market(sym):
    m1 = load_m1(sym)
    e_ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    swl = e_["swap_long_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_long_points"] / e_["contract_size"]
    sws = e_["swap_short_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_short_points"] / e_["contract_size"]
    rows = []
    for tf in ("1h", "4h", "D"):
        b = make_bars(m1, tf)
        econ = (swl, sws, float(b.c.iloc[-1]), sym not in FX)
        rw = roll_w(b.index, sym)
        for name, el, xl, es, xs_, sm, cap in library(b):
            for side, E, X, d in (("long", el, xl, 1), ("short", es, xs_, -1)):
                T = sim(b, E, X, d, sm, cap, sym, econ, rw)
                if T is None or not len(T):
                    continue
                T2 = sim(b, E, X, d, sm, cap, sym, econ, rw, sx=2.0)
                T = T.merge(T2[["entry", "R"]].rename(columns={"R": "R2"}), on="entry", how="left")
                T["sym"], T["key"] = sym, f"{tf} {name} {side}"
                rows.append(T)
    print(f"done {sym}", flush=True)
    return pd.concat(rows)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(8) as pool:
        parts = pool.map(one_market, MARKETS)
    T = pd.concat(parts, ignore_index=True)
    T = T[T.entry >= "2016-12-01"]
    T.to_pickle(OUT / "trades.pkl")
    print(len(T), "trades", T.key.nunique(), "entries")


# ---------------------------------------------------------------- picker
def pick_once(T, q, look, top, bar, mkts):
    w = T[(T.entry >= q - pd.DateOffset(months=look)) & (T.exit < q) & T.sym.isin(mkts)]
    g = w.groupby(["sym", "key"]).R.agg(["mean", "count"])
    g["score"] = g["mean"] * np.sqrt(g["count"])
    g = g[(g["count"] >= 15) & (g.score >= bar)].sort_values("score", ascending=False)
    return g.groupby(level=0).head(top)


def walk(T, look=24, top=2, bar=2.0, mkts=MARKETS, rand_seed=None):
    qs = pd.date_range("2019-01-01", T.entry.max(), freq="QS")
    keys = T.groupby("sym").key.unique()
    out, npick = [], []
    rng = np.random.default_rng(rand_seed) if rand_seed is not None else None
    for q in qs:
        P = pick_once(T, q, look, top, bar, mkts)
        if rng is not None:
            sel = []
            for sym, n in P.groupby(level=0).size().items():
                sel += [(sym, k) for k in rng.choice(keys[sym], n, replace=False)]
        else:
            sel = list(P.index)
        npick.append(len(sel))
        if not sel:
            continue
        nxt = q + pd.DateOffset(months=3)
        S = pd.DataFrame(sel, columns=["sym", "key"])
        w = T[(T.entry >= q) & (T.entry < nxt)].merge(S, on=["sym", "key"])
        out.append(w)
    R = pd.concat(out) if out else T.iloc[:0]
    return R, np.mean(npick)


def summ(R, col="R"):
    if len(R) < 20:
        return f"n {len(R)}", {}
    d = R.entry.dt.normalize()
    s = stats(R[col].to_numpy(float), d.to_numpy())
    per = {p: R[(R.entry >= a) & (R.entry < z)][col].mean() for p, (a, z) in PER.items()}
    mo = R.groupby(R.entry.dt.to_period("M"))[col].sum() * 10
    months = pd.period_range(R.entry.min().to_period("M"), R.entry.max().to_period("M"), freq="M")
    mo = mo.reindex(months, fill_value=0)
    eq = mo.cumsum()
    dd = (eq - eq.cummax()).min()
    txt = (f"n {s['n']:5d} ({s['n'] / len(months):5.1f}/mo) avg {s['avg']:+.3f}R t {s['td']:+5.1f} | "
           + " ".join(f"{p} {v:+.3f}" for p, v in per.items())
           + f" | ${mo.mean():+.0f}/mo, worst month ${mo.min():+.0f}, worst drop ${dd:+.0f}, months up {100 * (mo > 0).mean():.0f}%")
    return txt, {**s, **per, "usd": mo.mean()}


def pick():
    T = pd.read_pickle(OUT / "trades.pkl")
    L = [f"library: {T.key.nunique()} entries x {T.sym.nunique()} markets, {len(T)} trades (all, before picking)"]
    allr = T[T.entry >= "2019-01-01"]
    L.append(f"everything, no picking (2019-26): {summ(allr)[0]}")
    L.append("")
    L.append("== DEFAULT picker (24 months, top 2 per market, score >= 2.0), all 22 markets, blind 2019-2026")
    R, npk = walk(T)
    txt, s = summ(R)
    L.append(f"   picker:        {txt}   (avg {npk:.0f} picks a quarter)")
    txt2, s2 = summ(R, "R2")
    L.append(f"   double spread: {txt2}")
    rand = [walk(T, rand_seed=k)[0] for k in range(20)]
    RR = pd.concat(rand)
    _, rs = summ(RR)
    L.append(f"   random picks (20 seeds, same counts): {summ(RR)[0]}")
    beats = bool(s) and bool(rs) and all(s[p] > rs[p] for p in PER)
    ok = bool(s) and s["td"] >= 3 and all(s[p] > 0 for p in PER) and s2 and s2["avg"] > 0 and beats
    L.append(f"   VERDICT: {'PASS' if ok else 'FAIL'} (beats random in every period: {beats})")
    for lab, mk in (("GOLD only", ["GOLD"]), ("7 FX majors only", FOCUS[1:]), ("gold + FX", FOCUS), ("others", OTHER)):
        Rm = R[R.sym.isin(mk)]
        L.append(f"   {lab:18s} {summ(Rm)[0]}")
    L.append("   by market:")
    for sym in MARKETS:
        L.append(f"     {sym:11s} {summ(R[R.sym == sym])[0]}")
    L.append("")
    L.append("== sensitivity (not used to judge)")
    for look, top, bar in ((12, 2, 2.0), (36, 2, 2.0), (24, 1, 2.0), (24, 3, 2.0), (24, 2, 1.5), (24, 2, 2.5)):
        Rv, n = walk(T, look, top, bar)
        L.append(f"   look {look} top {top} bar {bar}: {summ(Rv)[0]}")
    L.append("")
    L.append("== picks for the NEXT quarter (data up to now), default picker")
    q = T.exit.max().normalize() + pd.Timedelta(days=1)
    P = pick_once(T, q, 24, 2, 2.0, MARKETS)
    for (sym, key), r in P.iterrows():
        L.append(f"   {sym:11s} {key:38s} past 24 months: {int(r['count']):4d} trades, {r['mean']:+.3f}R, score {r.score:.1f}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/adaptive.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    {"trades": build, "pick": pick}[sys.argv[1]]()
