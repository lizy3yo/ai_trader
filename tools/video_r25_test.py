"""ROUND 25 (2026-11-23): 7 Trading Lab videos, rules pre-registered in results/R25_PROTOCOL.md.
Engine and costs of rounds 21-24 (tools/r24_lib.py). Results also split by session and by 2025-26.

  python tools/video_r25_test.py [prefix,prefix]   -> results/video_r25/summary.txt
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
from tools.video_r24_test import last_swing_low, sr_levels   # noqa: E402
from tools.session_study import session, ORDER               # noqa: E402

OUT = ROOT / "results/video_r25"
MARKETS = E.MARKETS
EXAM = pd.Timestamp("2025-01-01")


def get_sr(B):
    if "_sr" not in B:
        B["_sr"] = sr_levels(B)
    return B["_sr"]


# ------------------------------------------------------------------ 1 MACD below/above zero + EMA200
def macd_zero(B, need_support=False):
    c, a, e200 = B["c"], B["atr"], B["ema200"]
    m, s = L.macd(c)
    sig = []
    sup, res = get_sr(B) if need_support else (None, None)
    for i in range(210, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        for d in (1, -1):
            cross = (m[i] - s[i]) * d > 0 >= (m[i - 1] - s[i - 1]) * d
            if not (cross and m[i] * d < 0 and s[i] * d < 0 and (c[i] - e200[i]) * d > 0):
                continue
            if need_support:
                lv = sup[i] if d > 0 else res[i]
                ext = B["l"][i - 4:i + 1].min() if d > 0 else B["h"][i - 4:i + 1].max()
                if not (np.isfinite(lv) and abs(ext - lv) <= 0.3 * a[i]):
                    continue
            st = e200[i] - d * 0.1 * a[i]
            sig.append((i, d, st, [(1.5, 1.0)], {"in_R": True}))
    return sig, None


# ------------------------------------------------------------------ 2 Bollinger(30,2) + RSI(13)
def bb_rsi(B, squeeze_filter=False, divergence=False):
    c, h, l, a = B["c"], B["h"], B["l"], B["atr"]
    mid = L.sma(c, 30)
    sd = pd.Series(c).rolling(30).std(ddof=0).to_numpy()
    up, lo = mid + 2 * sd, mid - 2 * sd
    r = R23.rsi(c, 13)
    bw = (up - lo) / mid
    bw20 = pd.Series(bw).rolling(100).quantile(0.2).to_numpy()
    sig = []
    last_ext = {1: None, -1: None}             # (index, extreme price, rsi) of the last band+RSI extreme
    for i in range(130, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        for d in (1, -1):
            outside = (c[i] < lo[i]) if d > 0 else (c[i] > up[i])
            extreme = (r[i] < 25) if d > 0 else (r[i] > 75)
            px = l[i] if d > 0 else h[i]
            if not divergence:
                if outside and extreme:
                    if squeeze_filter and bw[i] <= bw20[i]:
                        continue
                    sig.append((i, d, (lambda fp, a_=a[i], d=d: fp - d * 2 * a_), [], {"dyn_up": mid, "dyn_dn": mid}))
            else:
                prev = last_ext[d]
                if outside and prev is not None and i - prev[0] <= 30 and i - prev[0] >= 3:
                    if (px - prev[1]) * d < 0 and (r[i] - prev[2]) * d > 0:      # lower low, higher RSI low
                        sig.append((i, d, px - d * a[i], [], {"dyn_up": mid, "dyn_dn": mid}))
                if outside and extreme:
                    if prev is None or i - prev[0] > 30 or (px - prev[1]) * d < 0:
                        last_ext[d] = (i, px, r[i])
    return sig, None


# ------------------------------------------------------------------ 3 Williams fractal scalping
def fractal_scalp(B, kind="sma"):
    c, h, l, a, n = B["c"], B["h"], B["l"], B["atr"], B["n"]
    f = L.sma if kind == "sma" else L.ema
    m20, m50, m100 = f(c, 20), f(c, 50), f(c, 100)
    sig = []
    for j in range(110, n - 1):
        p = j - 2                                            # fractal bar, confirmed at j
        for d in (1, -1):
            if d > 0:
                frac = l[p] < min(l[p - 1], l[p - 2], l[p + 1], l[p + 2])
                align = m20[j] > m50[j] > m100[j]
            else:
                frac = h[p] > max(h[p - 1], h[p - 2], h[p + 1], h[p + 2])
                align = m20[j] < m50[j] < m100[j]
            if not (frac and align and np.isfinite(a[j])):
                continue
            w = slice(j - 19, j + 1)
            under20 = (c[w] - m20[w]) * d < 0
            if not under20.any():
                continue
            k0 = j - 19 + int(np.argmax(under20))           # pullback start
            seg = slice(k0, j + 1)
            if ((c[seg] - m100[seg]) * d < 0).any():
                continue                                     # closed beyond the 100 -> disregard
            beyond50 = ((l[seg] if d > 0 else h[seg]) - m50[seg]) * d < 0
            ref = m100[j] if beyond50.any() else m50[j]
            sig.append((j, d, ref - d * 0.1 * a[j], [(1.5, 1.0)], {"in_R": True}))
    return sig, None


# ------------------------------------------------------------------ 4 Heikin Ashi doji + 2 candles (+ stochastic)
def heikin(B):
    o, h, l, c = B["o"], B["h"], B["l"], B["c"]
    hc = (o + h + l + c) / 4
    ho = np.empty_like(hc)
    ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(hc)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return ho, np.maximum(h, np.maximum(ho, hc)), np.minimum(l, np.minimum(ho, hc)), hc


def ha_doji(B, stoch=False):
    ho, hh, hl, hc = heikin(B)
    rng = hh - hl
    body = np.abs(hc - ho)
    col = np.sign(hc - ho)
    upw, low = hh - np.maximum(ho, hc), np.minimum(ho, hc) - hl
    k = pd.Series((B["c"] - pd.Series(B["l"]).rolling(14).min()) /
                  (pd.Series(B["h"]).rolling(14).max() - pd.Series(B["l"]).rolling(14).min()) * 100).rolling(3).mean().to_numpy()
    sig, i, n = [], 20, B["n"]
    while i < n - 1:
        took = False
        for d in (1, -1):
            if not (col[i] == d and (col[i - 3:i] == -d).all() and rng[i] > 0 and body[i] <= 0.25 * rng[i]
                    and upw[i] > 0.15 * rng[i] and low[i] > 0.15 * rng[i]):
                continue
            if stoch:
                kk = k[i - 10:i + 1]
                if not ((kk < 20).any() if d > 0 else (kk > 80).any()):
                    continue
            got = 0
            for j in range(i + 1, min(i + 6, n - 1)):
                if col[j] != d:
                    break
                far = low[j] if d > 0 else upw[j]
                if far <= 1e-12 * max(1.0, abs(hc[j])) and body[j] >= 0.5 * rng[j]:
                    got += 1
                if got == 2:
                    st = B["l"][i:j + 1].min() if d > 0 else B["h"][i:j + 1].max()
                    sig.append((j, d, st, [(1.5, 1.0)], {"in_R": True}))
                    i, took = j, True
                    break
            if took:
                break
        i += 1
    return sig, None


# ------------------------------------------------------------------ 5 price action secrets
def maru_level(B, life=100):
    o, h, l, c, a = B["o"], B["h"], B["l"], B["c"], B["atr"]
    sig = []
    for z in range(20, B["n"] - 2):
        if not np.isfinite(a[z]):
            continue
        rg = h[z] - l[z]
        for d in (1, -1):
            if not ((c[z] - o[z]) * d >= 0.95 * rg and rg >= a[z]):
                continue
            lv = o[z]
            for i in range(z + 2, min(z + life, B["n"] - 1)):
                if (c[i] - lv) * d < 0:
                    break                                    # closed through -> level broken
                if ((l[i] <= lv) if d > 0 else (h[i] >= lv)):
                    sig.append((i, d, lv - d * a[i], [(1.5, 1.0)], {"in_R": True}))
                    break
    return sig, None


def mean_rev50(B, k=3.0):
    c, a = B["c"], B["atr"]
    m50 = L.sma(c, 50)
    sig = []
    for i in range(60, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        for d in (1, -1):
            if (m50[i] - c[i]) * d >= k * a[i] and (m50[i - 1] - c[i - 1]) * d < k * a[i - 1]:
                sig.append((i, d, (lambda fp, a_=a[i], d=d: fp - d * 2 * a_), [], {"dyn_up": m50, "dyn_dn": m50}))
    return sig, None


def pullback_depth(B, weak=True, k=3, min_leg=3.0):
    h, l, a, n = B["h"], B["l"], B["atr"], B["n"]
    sh, sl = L.pivots(h, k)[0], L.pivots(l, k)[1]
    sig = []
    for d in (1, -1):
        tops, bots = (sh, sl) if d > 0 else (sl, sh)
        hi_a, lo_a = (h, l) if d > 0 else (l, h)
        for q in bots:                                       # pullback low (pivot), confirmed at q + k
            jt = np.searchsorted(tops, q) - 1
            if jt < 0:
                continue
            pt = tops[jt]
            jb = np.searchsorted(bots, pt) - 1
            if jb < 0:
                continue
            pb = bots[jb]
            leg = (hi_a[pt] - lo_a[pb]) * d
            conf = q + k
            if conf >= n - 1 or not (np.isfinite(a[conf]) and leg >= min_leg * a[conf]):
                continue
            depth = (hi_a[pt] - lo_a[q]) * d / leg
            if depth <= 0 or depth >= 1:
                continue
            if (depth < 0.382) != weak:
                continue
            sig.append((conf, d, lo_a[q] - d * 0.1 * a[conf], [(1.5, 1.0)], {"in_R": True}))
    return sig, None


# ------------------------------------------------------------------ 6 SuperTrend trend filters
def st_triple(B, rr=None):
    t1, u1, d1 = L.supertrend(B, 12, 3.0)
    t2, _, _ = L.supertrend(B, 10, 1.0)
    t3, _, _ = L.supertrend(B, 11, 2.0)
    allc = np.where((t1 == t2) & (t2 == t3), t1, 0)
    sig = []
    for i in range(20, B["n"] - 1):
        if allc[i] != 0 and allc[i - 1] != allc[i]:
            d = int(allc[i])
            st = u1[i] if d > 0 else d1[i]
            sig.append((i, d, st, [(rr, 1.0)] if rr else [], {"in_R": True} if rr else {}))
    if rr:
        return sig, None
    ex = {1: allc != 1, -1: allc != -1}
    return sig, lambda d: ex[d]


def st_ema(B, rr=None):
    t, u, dn = L.supertrend(B, 10, 3.0)
    c, e = B["c"], B["ema200"]
    ok = np.where((t == 1) & (c > e), 1, np.where((t == -1) & (c < e), -1, 0))
    sig = []
    for i in range(210, B["n"] - 1):
        if ok[i] != 0 and ok[i - 1] != ok[i]:
            d = int(ok[i])
            sig.append((i, d, u[i] if d > 0 else dn[i], [(rr, 1.0)] if rr else [], {"in_R": True} if rr else {}))
    if rr:
        return sig, None
    ex = {1: t == -1, -1: t == 1}
    return sig, lambda d: ex[d]


def st_kumo(B):
    h, l, c = B["h"], B["l"], B["c"]
    tenkan = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()) / 2
    kijun = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()) / 2
    sa = ((tenkan + kijun) / 2).shift(26).to_numpy()            # cloud plotted 26 bars ahead = known now
    sb = ((pd.Series(h).rolling(52).max() + pd.Series(l).rolling(52).min()) / 2).shift(26).to_numpy()
    top, bot = np.maximum(sa, sb), np.minimum(sa, sb)
    t, u, dn = L.supertrend(B, 10, 3.0)
    ok = np.where((t == 1) & (c > top), 1, np.where((t == -1) & (c < bot), -1, 0))
    sig = []
    for i in range(90, B["n"] - 1):
        if ok[i] != 0 and ok[i - 1] != ok[i]:
            d = int(ok[i])
            sig.append((i, d, u[i] if d > 0 else dn[i], [], {}))
    inside = (c <= top) & (c >= bot)
    ex = {1: inside | (c < bot), -1: inside | (c > top)}
    return sig, lambda d: ex[d]


# ------------------------------------------------------------------ 7 momentum-candle breakout, 2-step exit
def momentum_break(B):
    o, h, l, c, a, n = B["o"], B["h"], B["l"], B["c"], B["atr"], B["n"]
    sup, res = get_sr(B)
    ce = L.chandelier(B, 22, 2.0, True)
    sig, busy_lv = [], set()
    for i in range(320, n - 1):
        if not np.isfinite(a[i]):
            continue
        for d in (1, -1):
            lv = res[i - 3] if d > 0 else sup[i - 3]                 # level known before the break
            other = sup[i - 3] if d > 0 else res[i - 3]
            if not (np.isfinite(lv) and np.isfinite(other)) or (d, round(lv, 8)) in busy_lv:
                continue
            body = (c[i] - o[i]) * d
            big = body >= a[i] and (c[i] - lv) * d > 0.5 * body and (o[i] - lv) * d < 0.5 * body
            three = all((c[x] - o[x]) * d > 0 for x in (i - 2, i - 1, i)) and (c[i] - lv) * d > 0 and \
                (c[i - 3] - lv) * d <= 0
            if big or three:
                busy_lv.add((d, round(lv, 8)))
                sig.append((i, d, lv - d * 0.1 * a[i], [(1.5, 0.5)], {"in_R": True, "be": "tp1"}))
    ex = {1: ce == -1, -1: ce == 1}
    return sig, lambda d: ex[d]


TESTS = [
    ("1a MACD cross beyond zero + EMA200, stop past EMA200, 1.5R", ("m5", "m15", "h1", "h4", "d1"), lambda B: macd_zero(B)),
    ("1b same + at a 2-touch support/resistance", ("m5", "m15", "h1", "h4", "d1"), lambda B: macd_zero(B, True)),
    ("2a BB(30,2) + RSI(13) 25/75, target middle band", ("m15", "h1", "h4", "d1"), lambda B: bb_rsi(B)),
    ("2b same, skip narrow bands", ("m15", "h1", "h4", "d1"), lambda B: bb_rsi(B, squeeze_filter=True)),
    ("2c BB + RSI divergence, target middle band", ("m15", "h1", "h4", "d1"), lambda B: bb_rsi(B, divergence=True)),
    ("3a FRACTAL SCALP SMA 20/50/100, 1.5R", ("m1", "m5", "m15", "h1"), lambda B: fractal_scalp(B, "sma")),
    ("3b FRACTAL SCALP EMA 20/50/100, 1.5R", ("m1", "m5", "m15", "h1"), lambda B: fractal_scalp(B, "ema")),
    ("4a HEIKIN ASHI doji + 2 candles, 1.5R", ("m5", "m15", "h1", "h4", "d1"), lambda B: ha_doji(B)),
    ("4b same + stochastic oversold/overbought", ("m5", "m15", "h1", "h4", "d1"), lambda B: ha_doji(B, True)),
    ("5a MARUBOZU level retest, 1.5R", ("m15", "h1", "h4", "d1"), lambda B: maru_level(B)),
    ("5b MEAN REVERSION 3 ATR from SMA50, target SMA50", ("m15", "h1", "h4", "d1"), lambda B: mean_rev50(B)),
    ("5c WEAK pullback (<38.2%) continuation, 1.5R", ("m15", "h1", "h4", "d1"), lambda B: pullback_depth(B, True)),
    ("5d STRONG pullback (>38.2%) continuation, 1.5R (comparison)", ("m15", "h1", "h4", "d1"), lambda B: pullback_depth(B, False)),
    ("6a 3 SUPERTRENDS agree, exit on any flip", ("m15", "h1", "h4", "d1"), lambda B: st_triple(B)),
    ("6b 3 SUPERTRENDS agree, 1.5R", ("m15", "h1", "h4", "d1"), lambda B: st_triple(B, 1.5)),
    ("6c SUPERTREND + EMA200, exit on flip", ("m15", "h1", "h4", "d1"), lambda B: st_ema(B)),
    ("6d SUPERTREND + EMA200, 1.5R", ("m15", "h1", "h4", "d1"), lambda B: st_ema(B, 1.5)),
    ("6e SUPERTREND + outside Ichimoku cloud, exit in cloud", ("m15", "h1", "h4", "d1"), lambda B: st_kumo(B)),
    ("7 MOMENTUM-CANDLE BREAKOUT, half 1.5R + Chandelier", ("m15", "h1", "h4", "d1"), lambda B: momentum_break(B)),
]


def summarize(df):
    out = ["ROUND 25 - 7 Trading Lab videos (A = video exits, B = usual exits). Real XM spread + swap.",
           "Columns: trades, win%, avg R, luck score t, markets positive, halves, coin, 2025-26 (held back).", ""]
    rows = []
    for (rule, tf), g in df.groupby(["rule", "tf"], sort=True):
        for lab, col in (("A", "R"), ("B", "R_usual")):
            gg = g[np.isfinite(g[col])]
            n, mu, t, w = E.stats(gg[col].to_numpy(float))
            if n < 3:
                continue
            mp = gg.groupby("market")[col].mean()
            s = gg.sort_values("ny")[col].to_numpy()
            ex = gg[gg.ny >= EXAM][col]
            ok = t >= 3 and mu > g.coin.mean() + 0.02 and (mp > 0).mean() > 0.5 and s[:n // 2].mean() > 0 and s[n // 2:].mean() > 0
            rows.append(dict(rule=rule[:52], tf=tf, ex=lab, n=n, win=100 * w, avgR=mu, t=t, mk=f"{int((mp > 0).sum())}/{len(mp)}",
                             h1=s[:n // 2].mean(), h2=s[n // 2:].mean(), coin=g.coin.mean(),
                             r2526=ex.mean() if len(ex) else np.nan, PASS=ok))
    P = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    out.append(P.round(3).to_string(index=False))
    out.append(f"\nPASS: {int(P.PASS.sum())} of {len(P)}. Positive average: {int((P.avgR > 0).sum())}.")
    # sessions (intraday, 2016+)
    S = df[(df.tf != "D1") & (df.ny >= "2016-01-01")].copy()
    S["sess"] = session(S.ny.dt.hour)
    out.append("\nBY SESSION (intraday charts, 2016+, A exits): average R per trade (trades)")
    tab = S.groupby(["rule", "sess"]).R.agg(["mean", "size"])
    piv = tab["mean"].unstack().reindex(columns=ORDER)
    cnt = tab["size"].unstack().reindex(columns=ORDER)
    cells = piv.round(3).astype(str) + " (" + cnt.fillna(0).astype(int).astype(str) + ")"
    cells.index = [x[:52] for x in cells.index]
    out.append(cells.to_string())
    best = S.groupby(["rule", "tf", "sess"]).R.agg(["mean", "size"])
    best = best[best["size"] >= 100].sort_values("mean", ascending=False).head(10)
    out.append("\nBest 10 rule x chart x session cells (>= 100 trades), A exits:")
    out.append(best.round(3).to_string())
    return "\n".join(out), P


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    only = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else None
    mk = [x for x in os.environ.get("R25_MARKETS", "").split(",") if x] or MARKETS
    rows = []
    T = [t for t in TESTS if only is None or t[0].startswith(only)]
    for m in mk:
        for tf in ("m1", "m5", "m15", "h1", "h4", "d1"):
            todo = [t for t in T if tf in t[1]]
            if not todo:
                continue
            B = R23.load(m, tf) if tf != "m1" else None
            if tf == "m1":
                B = E.load(m, "m1")
                if B is not None:
                    B["v"], B["tf"] = np.ones(B["n"]), 1
            if B is None:
                continue
            for label, _, fn in todo:
                sig, ex = fn(B)
                for r in L.run_market(B, sig, ex):
                    r.update(rule=label, tf=tf.upper(), market=m)
                    rows.append(r)
        print(f"[r25] {m} done ({len(rows)} rows)", flush=True)
    df = pd.DataFrame(rows)
    tag = "_".join(mk) if len(mk) < len(MARKETS) else "all"
    df.to_csv(OUT / f"trades_{tag}.csv", index=False)
    if tag == "all":
        txt, P = summarize(df)
        print(txt)
        (OUT / "summary.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
