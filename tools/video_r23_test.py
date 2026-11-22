"""ROUND 23 (2026-11-21): 4 Trading Lab videos, rules pre-registered in results/R23_PROTOCOL.md
(written and approved by the user before any test ran). Engine, costs and fill rules shared with
tools/video_r21_test.py: real spread + swap, limit fills only when reached, stop-first, no target
on the fill bar. A = the video's own stop/target, B = usual exits (1.5 ATR stop, 2R, EMA200
direction), coin = the same geometry with a random side.

  python tools/video_r23_test.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402

OUT = ROOT / "results/video_r23"
MARKETS = E.MARKETS                        # 7 FX majors, GOLD, BTCUSD, US500Cash, US100Cash
TFMIN = {"m5": 5, "m15": 15, "m30": 30, "h1": 60, "h4": 240, "d1": 1440}


# ------------------------------------------------------------------ helpers
def load(m, tf):
    B = E.load(m, tf)
    if B is None:
        return None
    d = pd.read_csv(ROOT / f"data/{m.lower()}_{tf}.csv", parse_dates=["time"])
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"]).sort_values("ny").reset_index(drop=True)
    if m not in ("GOLD", "BTCUSD", "US500Cash", "US100Cash"):
        d = d[d.ny >= "1999-01-01"].reset_index(drop=True)       # same cut as E.load
    assert len(d) == B["n"]
    B["v"] = d.tick_volume.to_numpy(float) if "tick_volume" in d else np.ones(B["n"])
    B["tf"] = TFMIN[tf]
    return B


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()


def htf(B, rule):
    """Completed higher-timeframe bars built from B: (end_time, o, h, l, c)."""
    x = pd.DataFrame({"o": B["o"], "h": B["h"], "l": B["l"], "c": B["c"]}, index=pd.DatetimeIndex(B["t"]))
    g = x.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    end = (g.index + pd.Timedelta(rule)).to_numpy()
    return end, g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()


def latest_done(end_times, t_close):
    """Index of the last higher-TF bar completed by time t_close (-1 if none)."""
    return np.searchsorted(end_times, t_close, side="right") - 1


# ------------------------------------------------------------------ 1 MACD anti
def macd_anti(B, life=30):
    c, h, l = B["c"], B["h"], B["l"]
    cs = pd.Series(c)
    m = (cs.rolling(3).mean() - cs.rolling(10).mean()).to_numpy()
    s = pd.Series(m).rolling(16).mean().to_numpy()
    out = []
    for d in (1, -1):
        mm = m * d
        last_sw, nh, touched = np.nan, -1, False
        for i in range(30, B["n"] - 1):
            p = i - 2                                   # confirmed MACD swing (2 bars each side)
            if np.isfinite(mm[p - 2:i + 1]).all() and mm[p] > max(mm[p - 2:p].max(), mm[p + 1:i + 1].max()):
                last_sw = mm[p]
            if not (np.isfinite(mm[i]) and np.isfinite(s[i]) and np.isfinite(s[i - 1])):
                continue
            if np.isfinite(last_sw) and mm[i] > last_sw and (nh < 0 or i - nh > life):
                nh, touched = i, False                  # step 1: MACD line makes a new high
            if nh < 0 or i - nh > life:
                continue
            sd = d * (s[i] - s[i - 1])                  # step 2: signal sloping the trade way
            if mm[i] <= s[i] * d:
                touched = True                          # step 3: MACD back to / through the signal
            if touched and sd > 0 and mm[i] > mm[i - 1] and i > nh:
                if d > 0:
                    stop, tgt = l[nh:i + 1].min(), h[nh:i + 1].max()
                else:
                    stop, tgt = h[nh:i + 1].max(), l[nh:i + 1].min()
                out.append((i, i + 1, i + 1, i + 1 + 3 * life, d, None, stop - d * 0.05 * B["atr"][i], tgt))
                nh = -1
    return out


# ------------------------------------------------------------------ 2 RSI multi-timeframe reversal
def vwap_day(B):
    tp = (B["h"] + B["l"] + B["c"]) / 3
    g = pd.DataFrame({"pv": tp * B["v"], "v": B["v"], "d": B["dayi"]})
    return (g.groupby("d").pv.cumsum() / g.groupby("d").v.cumsum().replace(0, np.nan)).to_numpy()


def rsi_mtf(B, rules):
    c, h, l, o = B["c"], B["h"], B["l"], B["o"]
    r0 = rsi(c)
    tclose = B["t"] + np.timedelta64(B["tf"], "m")
    hr = []
    for rule in rules:
        end, _o, _h, _l, cc = htf(B, rule)
        rr = rsi(cc)
        idx = latest_done(end, tclose)
        hr.append(np.where(idx >= 0, rr[np.maximum(idx, 0)], np.nan))
    vw = vwap_day(B)
    rows, busy, i = [], -1, 30
    while i < B["n"] - 15:
        for d in (-1, 1):                               # -1: overbought -> short
            ext = (r0[i] >= 80 and all(x[i] >= 80 for x in hr)) if d < 0 else (r0[i] <= 20 and all(x[i] <= 20 for x in hr))
            if not ext or i <= busy:
                continue
            for a in range(i, i + 10):                  # two hesitation candles
                if all(abs(c[x] - o[x]) <= 0.5 * (h[x] - l[x]) and h[x] > l[x] for x in (a, a + 1)):
                    lvl = min(l[a], l[a + 1]) if d < 0 else max(h[a], h[a + 1])
                    stop = max(h[a], h[a + 1]) if d < 0 else min(l[a], l[a + 1])
                    for j in range(a + 2, min(a + 8, B["n"] - 1)):
                        sp = B["sp"][j]
                        hit = (l[j] < lvl) if d < 0 else (h[j] + sp > lvl)
                        if not hit:
                            continue
                        fp = min(lvl, o[j]) if d < 0 else max(lvl, o[j] + sp)
                        stop_x = stop + (sp if d < 0 else 0.0)
                        if (fp - stop_x) * d >= 0:
                            break
                        r = trade_rsi(B, j, d, fp, stop_x, r0, vw)
                        if r is not None:
                            busy = r.pop("exit_i")
                            rows.append(r)
                        break
                    break
        i += 1
    return rows


def trade_rsi(B, j, d, fp, stop, r0, vw):
    """Half off when RSI is back at 50 (bar close), rest at the day's VWAP; stop the whole time;
    flat at the end of the NY day. Also B (usual exits) and the coin via E.evaluate."""
    h, l, c, sp = B["h"], B["l"], B["c"], B["sp"]
    risk = abs(fp - stop)
    end = j
    while end + 1 < B["n"] and B["dayi"][end + 1] == B["dayi"][j]:
        end += 1
    half_done, R, k = False, 0.0, j
    for k in range(j, end + 1):
        lo, hi = (l[k], h[k]) if d > 0 else (l[k] + sp[k], h[k] + sp[k])
        if (d > 0 and lo <= stop) or (d < 0 and hi >= stop):
            R += (0.5 if half_done else 1.0) * (-1.0)
            break
        if k > j:
            v = vw[k]
            if half_done and np.isfinite(v) and ((d < 0 and lo <= v < fp) or (d > 0 and hi >= v > fp)):
                R += 0.5 * (v - fp) * d / risk
                break
        cl = c[k] + (0 if d > 0 else sp[k])
        if not half_done and ((d < 0 and r0[k] <= 50) or (d > 0 and r0[k] >= 50)):
            R += 0.5 * (cl - fp) * d / risk
            half_done = True
    else:
        cl = c[end] + (0 if d > 0 else sp[end])
        R += (0.5 if half_done else 1.0) * (cl - fp) * d / risk
    e = E.evaluate(B, j, end, d, fp, stop, fp + d * 2 * risk, j - 1)
    e["R"] = R
    e["exit_i"] = k
    return e


# ------------------------------------------------------------------ 3 RSI pullback
def rsi_pullback(B):
    c, atr = B["c"], B["atr"]
    r = rsi(c)
    e50 = B["ema50"]
    out = []
    for i in range(60, B["n"] - 1):
        a = atr[i]
        if not np.isfinite(a):
            continue
        w = r[i - 20:i]
        if r[i - 1] > 50 >= r[i] and w.min() >= 45 and e50[i] > e50[i - 10]:
            out.append((i, i + 1, i + 1, i + 200, 1, None, c[i] - 1.5 * a, c[i] + 3.0 * a))
        if r[i - 1] < 50 <= r[i] and w.max() <= 55 and e50[i] < e50[i - 10]:
            out.append((i, i + 1, i + 1, i + 200, -1, None, c[i] + 1.5 * a, c[i] - 3.0 * a))
    return out


# ------------------------------------------------------------------ 4 false breakouts
def false_breakout(B, rule, k=2):
    h, l, c, atr = B["h"], B["l"], B["c"], B["atr"]
    shp, shi, slp, sli = E.swings(B, k)
    end, ho, hh, hl, hc = htf(B, rule)
    gaps = {1: [], -1: []}                              # (active_from_time, bottom, top)
    for x in range(2, len(hh)):
        if hl[x] > hh[x - 2]:
            gaps[1].append((end[x], hh[x - 2], hl[x]))
        if hh[x] < hl[x - 2]:
            gaps[-1].append((end[x], hh[x], hl[x - 2]))
    t = B["t"]
    out, used = [], set()
    for i in range(30, B["n"] - 2):
        a = atr[i]
        if not np.isfinite(a):
            continue
        for d in (1, -1):
            idx, lvl = (sli, slp) if d > 0 else (shi, shp)
            b = idx[i]
            if b < 0 or (d, b) in used:
                continue
            prev = idx[:b + k]
            prev = prev[prev < b]
            if not len(prev):
                continue
            pa = prev.max()
            la, lb = (l[pa], l[b]) if d > 0 else (h[pa], h[b])
            if b - pa < 3 or abs(la - lb) > 0.15 * a:
                continue
            eq = min(la, lb) if d > 0 else max(la, lb)
            if not ((d > 0 and l[i] < eq) or (d < 0 and h[i] > eq)):
                continue
            used.add((d, b))
            # nearest untouched higher-timeframe gap beyond the liquidity
            best = None
            for (ft, gb, gt) in gaps[d]:
                if ft > t[i]:
                    break
                j0 = int(np.searchsorted(t, ft))
                if d > 0 and gt < eq and l[j0:i].min() > gt if i > j0 else False:
                    best = (gb, gt) if best is None or gt > best[1] else best
                if d < 0 and gb > eq and h[j0:i].max() < gb if i > j0 else False:
                    best = (gb, gt) if best is None or gb < best[0] else best
            if best is None:
                continue
            gb, gt = best
            limit, stop = (gt, gb - 0.1 * a) if d > 0 else (gb, gt + 0.1 * a)
            tgt = h[pa:i + 1].max() if d > 0 else l[pa:i + 1].min()
            out.append((i, i, i + 50, i + 250, d, limit, stop, tgt))
    return out


# ------------------------------------------------------------------ 5 FVG six factors
def fvg6(B, strict=True, k=2):
    h, l, o, c, atr = B["h"], B["l"], B["o"], B["c"], B["atr"]
    shp, shi, slp, sli = E.swings(B, k)
    rows, busy, cands = [], -1, []
    for d in (1, -1):
        for x in range(30, B["n"] - 3):
            if d > 0 and not l[x] > h[x - 2]:
                continue
            if d < 0 and not h[x] < l[x - 2]:
                continue
            gb, gt = (h[x - 2], l[x]) if d > 0 else (h[x], l[x - 2])
            a = atr[x]
            if not np.isfinite(a):
                continue
            if strict:                                   # (6) gap formed while breaking structure
                lvl = shp[x - 2] if d > 0 else slp[x - 2]
                if not np.isfinite(lvl) or not ((max(c[x - 1], c[x]) > lvl) if d > 0 else (min(c[x - 1], c[x]) < lvl)):
                    continue
                pts = [p for p in (shp[max(x - 100, 0):x - 2].tolist() + slp[max(x - 100, 0):x - 2].tolist())
                       if np.isfinite(p) and gb <= p <= gt]
                if not pts:                              # (3) a prior support/resistance inside the gap
                    continue
            mv_ext = l[max(x - 20, 0):x + 1].min() if d > 0 else h[max(x - 20, 0):x + 1].max()
            far = h[x]
            for j in range(x + 1, min(x + 200, B["n"] - 2)):
                touch = (l[j] <= gt) if d > 0 else (h[j] >= gb)
                if not touch:
                    far = max(far, h[j]) if d > 0 else min(far, l[j])
                    continue
                # (1) first touch only; (2) the candle closes inside or beyond in the gap's favour
                if (d > 0 and c[j] < gb) or (d < 0 and c[j] > gt):
                    break
                if strict:
                    half = mv_ext + 0.5 * (far - mv_ext)
                    if (d > 0 and gt > half) or (d < 0 and gb < half):     # (5) discount / premium half
                        break
                    lower = [y for y in range(x + 1, j) if (d > 0 and l[y] > h[y - 2] and l[y] < gb and l[y + 1:j + 1].min() > l[y]) or
                             (d < 0 and h[y] < l[y - 2] and h[y] > gt and h[y + 1:j + 1].max() < h[y])]
                    if lower:                                              # (4) not the lowest untouched gap
                        break
                stop = l[x - 1] if d > 0 else h[x - 1]
                fi = j + 1
                if fi >= B["n"] - 1:
                    break
                fp = o[fi] + (B["sp"][fi] if d > 0 else 0.0)
                if (fp - stop) * d <= 0 or (far - fp) * d <= 0:
                    break
                cands.append((fi, d, fp, stop, far, j))
                break
    # take trades in the order they FILL, one at a time (choosing by gap age used future
    # information: an older gap filled later blocked the losing trades of newer gaps)
    for fi, d, fp, stop, far, j in sorted(cands):
        if fi <= busy:
            continue
        r = E.evaluate(B, fi, fi + 200, d, fp, stop, far, j)
        busy = r.pop("exit_i")
        rows.append(r)
    return rows


# ------------------------------------------------------------------ main
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []

    def add(rs, rule, tf, m):
        for r in rs:
            r.update(rule=rule, tf=tf, market=m)
            rows.append(r)

    for m in MARKETS:
        for tf in ("m5", "m15", "h1", "h4", "d1"):
            B = load(m, tf)
            if B is None:
                continue
            add(E.run_orders(B, macd_anti(B)), "1 MACD ANTI (3/10/16, Linda Raschke)", tf.upper(), m)
            if tf in ("m15", "h1", "h4", "d1"):
                add(E.run_orders(B, rsi_pullback(B)), "3 RSI PULLBACK (trend, RSI back to 50)", tf.upper(), m)
            if tf in ("m5", "m15", "h1"):
                rules = {"m5": ["15min", "60min"], "m15": ["60min", "240min"], "h1": ["240min", "1D"]}[tf]
                add(rsi_mtf(B, rules), "2 RSI MTF REVERSAL (80/20 on 3 charts, 2-bar break)", tf.upper(), m)
            if tf in ("m15", "h1"):
                add(E.run_orders(B, false_breakout(B, {"m15": "60min", "h1": "240min"}[tf])),
                    "4 FALSE BREAKOUT (equal-lows sweep into HTF FVG)", tf.upper(), m)
            if tf in ("m15", "h1", "h4"):
                add(fvg6(B, True), "5a FVG 6 FACTORS", tf.upper(), m)
                add(fvg6(B, False), "5b FVG PLAIN (first touch only)", tf.upper(), m)
        print(f"[r23] {m} done ({len(rows)} rows)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "trades.csv", index=False)
    L = ["ROUND 23 - Trading Lab videos, exact rules (A = video stop/target, B = usual exits: 1.5 ATR stop,",
         "2R target, EMA200 direction). Real spread + swap, stop-first. coin = random side, same geometry.\n"]
    for (rule, tf), g in df.groupby(["rule", "tf"], sort=True):
        L.append(f"== {rule}  [{tf}]")
        for lab, col in (("A video exits", "R"), ("B usual exits", "R_usual")):
            n, mu, t, w = E.stats(g[col].to_numpy(float))
            gg = g[np.isfinite(g[col])]
            if n < 3:
                L.append(f"   {lab}: {n} trades")
                continue
            mp = gg.groupby("market")[col].mean()
            half = gg.sort_values("ny")
            h1, h2 = half[col].iloc[:len(half) // 2].mean(), half[col].iloc[len(half) // 2:].mean()
            L.append(f"   {lab}: {n:>5} trades  win {100*w:3.0f}%  avg {mu:+.3f}R  t {t:+5.1f}  total {gg[col].sum():+7.1f}R"
                     f"  | 1st half {h1:+.3f} 2nd half {h2:+.3f} | markets + {int((mp > 0).sum())}/{len(mp)}")
        L.append(f"   coin flip on the same entries: {g.coin.mean():+.3f}R | median reward:risk {g.rr.median():.2f}"
                 f" | median spread {g.cost.median():.2f}R | {g.ny.min():%Y-%m} -> {g.ny.max():%Y-%m}")
        best = g.groupby("market").R.agg(["count", "mean"])
        best = best[best["count"] >= 20].sort_values("mean")
        if len(best):
            L.append(f"   best market (video exits): {best.index[-1]} {best['mean'].iloc[-1]:+.3f}R on {int(best['count'].iloc[-1])} trades;"
                     f" worst: {best.index[0]} {best['mean'].iloc[0]:+.3f}R")
        L.append("")
    txt = "\n".join(L)
    print(txt)
    (OUT / "summary.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
