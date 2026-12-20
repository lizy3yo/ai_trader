"""YouTube hunt batch 18 (2026-11-26, from the round-4 transcript screen). Plan: results/yt_hunt/batch18_PLAN.md.

  python tools/yt_batch18_test.py    -> results/yt_hunt/batch18_results.txt + batch18_results.json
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
import tools.yt_batch17_test as B17       # noqa: E402

OUT = ROOT / "results/yt_hunt"
say = B1.say
MK = E.MARKETS


# ------------------------------------------------------------------ 1 failed opening-range fade + Williams VIX Fix
def wvf(c, l, h, inverse=False, pd_=22, bbl=20, mult=2.0, lb=50, ph=0.85):
    if inverse:
        lo = pd.Series(c).rolling(pd_).min().to_numpy()
        w = (h - lo) / lo * 100
    else:
        hi = pd.Series(c).rolling(pd_).max().to_numpy()
        w = (hi - l) / hi * 100
    s = pd.Series(w)
    up = (s.rolling(bbl).mean() + mult * s.rolling(bbl).std(ddof=0)).to_numpy()
    rh = s.rolling(lb).max().to_numpy() * ph
    return (w >= up) | (w >= rh)


def orb_fade(B):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    tfm = B["tf"]
    e = {k: L.ema(c, k) for k in (20, 50, 100, 200)}
    upt = (e[20] > e[50]) & (e[50] > e[100]) & (e[100] > e[200])
    dnt = (e[20] < e[50]) & (e[50] < e[100]) & (e[100] < e[200])
    gL, gS = wvf(c, l, h), wvf(c, l, h, inverse=True)
    rows = []
    for _, ix in pd.Series(np.arange(n), index=t.normalize()).groupby(level=0):
        ix = ix.to_numpy()
        mm = mins[ix]
        box = ix[(mm >= 570) & (mm < 585)]
        if len(box) != max(15 // tfm, 1) or not (mm >= 950).any():
            continue
        rh, rl = h[box].max(), l[box].min()
        rng = rh - rl
        end = ix[mm + tfm <= 955].max()
        scan = ix[(mm >= 585) & (mm < 720)]
        if not len(scan):
            continue
        poked_lo = poked_hi = False
        pinkL = pinkS = None
        for i in scan:
            if l[i] <= rl + 0.1 * rng:
                poked_lo = True
            if h[i] >= rh - 0.1 * rng:
                poked_hi = True
            if i > 0 and gL[i - 1] and not gL[i]:
                pinkL = i
            if i > 0 and gS[i - 1] and not gS[i]:
                pinkS = i
            d = 0
            if upt[i] and poked_lo and pinkL is not None and i > pinkL and i - pinkL <= 6 and c[i] > h[pinkL]:
                d, stop, tgt = 1, l[box[0]:i + 1].min(), rh
            elif dnt[i] and poked_hi and pinkS is not None and i > pinkS and i - pinkS <= 6 and c[i] < l[pinkS]:
                d, stop, tgt = -1, h[box[0]:i + 1].max() + sp[i], rl
            if not d:
                continue
            fi = i + 1
            if fi > end:
                break
            fp = o[fi] + (sp[fi] if d > 0 else 0.0)
            if (fp - stop) * d <= 0 or (tgt - fp) * d <= 0:
                break
            R, ex = L.walk_custom(B, fi, d, fp, stop, None, [(tgt, 1.0)], False, end)
            if np.isfinite(R):
                rows.append({"ny": t[fi], "dir": d, "R": R, "market": B["m"], "tf": f"M{tfm}",
                             "coin": L.coin_matched(B, fi, ex, abs(fp - stop))})
            break
    return rows


# ------------------------------------------------------------------ 2 Gann Square of 9
def scale_of(m):
    return 100.0 if m.endswith("JPY") else 10000.0 if len(m) == 6 and m[:3] in ("EUR", "GBP", "USD", "AUD", "NZD") else 1.0


def gann_sigs(B, ema_filter=False):
    h, l, c, a, n = B["h"], B["l"], B["c"], B["atr"], B["n"]
    sc = scale_of(B["m"])
    hs, ls = L.pivots(h, 2)[0], L.pivots(l, 2)[1]
    hi_at = np.full(n, np.nan)
    lo_at = np.full(n, np.nan)
    for p in hs:
        if p + 2 < n:
            hi_at[p + 2:] = h[p]
    for p in ls:
        if p + 2 < n:
            lo_at[p + 2:] = l[p]
    # forward fill is implicit: later swings overwrite from their confirmation onward
    ks = np.arange(1, 5) / 4.0
    sigs = []
    for i in range(210, n - 1):
        if not np.isfinite(a[i]):
            continue
        if ema_filter:
            up_ok, dn_ok = c[i] > B["ema200"][i], c[i] < B["ema200"][i]
        else:
            up_ok = dn_ok = True
        done = False
        if up_ok and np.isfinite(hi_at[i]):
            for lv in (np.sqrt(hi_at[i] * sc) - ks) ** 2 / sc:
                if l[i] < lv < c[i]:
                    sigs.append((i, 1, l[i] - 0.5 * a[i], [], i + 31))
                    done = True
                    break
        if not done and dn_ok and np.isfinite(lo_at[i]):
            for lv in (np.sqrt(lo_at[i] * sc) + ks) ** 2 / sc:
                if c[i] < lv < h[i]:
                    sigs.append((i, -1, h[i] + 0.5 * a[i] + B["sp"][i], [], i + 31))
                    break
    out = []
    for i, d, st, tg, end in sigs:
        out.append((i, d, st, [], end, None, None, "2R"))
    return out


def run_2r(B, sigs, market, tf):
    """Like B17.run_sig, but the target is 2R from the actual fill."""
    rows, busy = [], -1
    o, sp, n = B["o"], B["sp"], B["n"]
    for s in sigs:
        i, d, stop, _, end = s[:5]
        fi = i + 1
        if fi >= n or fi <= busy:
            continue
        fp = o[fi] + (sp[fi] if d > 0 else 0.0)
        if (fp - stop) * d <= 0:
            continue
        risk = abs(fp - stop)
        R, ex = L.walk_custom(B, fi, d, fp, stop, None, [(fp + d * 2 * risk, 1.0)], False, min(end, n - 1))
        if np.isfinite(R):
            rows.append({"ny": pd.Timestamp(B["t"][fi]), "dir": d, "R": R, "market": market, "tf": tf,
                         "coin": L.coin_matched(B, fi, ex, risk)})
            busy = ex
    return rows


def gann_rows(tf, ema_filter=False):
    rows = []
    for m in MK:
        B = R23.load(m, tf)
        rows += run_2r(B, gann_sigs(B, ema_filter), m, tf.upper())
    return rows


# ------------------------------------------------------------------ 3 + 4 investing rules on ETFs
def monthly_rets(tickers, start):
    px = pd.concat({t: B1.etf(t).AClose for t in tickers}, axis=1).dropna()
    px = px[px.index >= pd.Timestamp(start)]
    return px


def curve_from_weights(px, w_month, cost=0.0005, borrow=None):
    """w_month: DataFrame of target weights decided at each month end (index = month-end dates in px)."""
    r = px.pct_change().fillna(0.0)
    w = w_month.reindex(px.index).shift(1).ffill().fillna(0.0)       # decided at the close, held from the next day
    turn = w.diff().abs().sum(axis=1).fillna(0.0)
    lev = w.sum(axis=1) - 1.0
    fin = (lev.clip(lower=0) * borrow.reindex(px.index).fillna(0.0)) if borrow is not None else 0.0
    dr = (w * r).sum(axis=1) - turn * cost - fin
    return (1 + dr).cumprod()


def line(key, label, eq, bench, bench_lab):
    a, b = B1.stats_equity(eq), B1.stats_equity(bench)
    ok = a[2] > b[2] and a[1] > b[1] and a[0] >= b[0] - 1
    say(f"   {label}: {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f} | {bench_lab} {b[0]:.1f}%/yr, {b[1]:.0f}%,"
        f" Sharpe {b[2]:.2f} -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2), "bench": bench_lab,
                   "b_cagr": round(b[0], 2), "b_dd": round(b[1], 1), "b_sharpe": round(b[2], 2), "pass": bool(ok)}


def gold_bonds():
    px = monthly_rets(["GLD", "IEF", "BIL"], "2005-01-01")
    me = px.groupby(px.index.to_period("M")).tail(1)
    mom = me / me.shift(12) - 1
    both = ((mom.GLD > 0) & (mom.IEF > 0)).astype(float)
    gonly = (mom.GLD > 0).astype(float)
    start = mom.dropna().index[0]
    px2 = px[px.index >= start]
    gld = px2.GLD / px2.GLD.iloc[0]
    for key, lab, sw in (("3FOB45B8IAk_both", "gold only when gold AND 10y bonds 12m return > 0", both),
                         ("3FOB45B8IAk_gold", "gold only when gold 12m return > 0", gonly)):
        w = pd.DataFrame({"GLD": sw, "IEF": 0.0, "BIL": 1 - sw}).loc[start:]
        line(key, lab, curve_from_weights(px2, w), gld, "GLD hold")
    for d0 in ("2005", "2016"):
        w = pd.DataFrame({"GLD": both, "IEF": 0.0, "BIL": 1 - both}).loc[f"{d0}-01-01":]
        p3 = px2[px2.index >= w.index[0]]
        line(f"3FOB45B8IAk_both_{d0}", f"  same, from {w.index[0].year}", curve_from_weights(p3, w), p3.GLD / p3.GLD.iloc[0], "GLD hold")


def risk_parity_vt(target=0.10, cap=2.0):
    px = monthly_rets(["SPY", "TLT", "GLD", "BIL"], "2007-06-01")
    r = px.pct_change()
    me_idx = px.groupby(px.index.to_period("M")).tail(1).index
    W = []
    for d in me_idx:
        win = r.loc[:d, ["SPY", "TLT", "GLD"]].tail(60)
        if len(win) < 60:
            continue
        vol = win.std() * np.sqrt(252)
        w = (1 / vol) / (1 / vol).sum()
        pv = float(np.sqrt(w.values @ (win.cov().values * 252) @ w.values))
        k = min(cap, target / pv) if pv > 0 else 1.0
        W.append(pd.Series({**(w * k).to_dict(), "BIL": 0.0}, name=d))
    W = pd.DataFrame(W)
    bil_d = r.BIL.fillna(0.0)
    p2 = px[px.index >= W.index[0]]
    eq = curve_from_weights(p2, W, borrow=bil_d)
    spy = p2.SPY / p2.SPY.iloc[0]
    line("AQV4B8jR9Rw_spy", "risk parity SPY/TLT/GLD, 10% vol target, max 2x", eq, spy, "SPY")
    w64 = pd.DataFrame({"SPY": 0.6, "TLT": 0.4, "GLD": 0.0, "BIL": 0.0}, index=W.index)
    line("AQV4B8jR9Rw_6040", "  same vs 60/40 SPY/TLT (monthly rebalance)", eq, curve_from_weights(p2, w64), "60/40")
    lev = W[["SPY", "TLT", "GLD"]].sum(axis=1)
    say(f"      leverage used: median {lev.median():.2f}x, max {lev.max():.2f}x")


# ------------------------------------------------------------------ 5 crypto weekly 4-week momentum
def crypto_mom(m, cost=0.001):
    d = pd.read_csv(ROOT / f"data/{m.lower()}_d1.csv", parse_dates=["time"]).set_index("time").close
    w = d.resample("W-SUN").last().dropna()
    sig = (w / w.shift(4) - 1 > 0).astype(float)
    r = w.pct_change().fillna(0.0)
    pos = sig.shift(1).fillna(0.0)
    dr = pos * r - pos.diff().abs().fillna(0.0) * cost
    eq = (1 + dr).cumprod()
    bh = w / w.iloc[0]
    eq, bh = eq[4:], bh[4:]
    a, b = B1.stats_equity(eq), B1.stats_equity(bh)
    ok = a[2] > b[2] and a[1] > b[1] and a[0] >= b[0] - 1
    say(f"   {m} {eq.index[0].year}-{eq.index[-1].year}: 4-week momentum {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f},"
        f" in market {100 * pos.mean():.0f}% | hold {b[0]:.1f}%/yr, {b[1]:.0f}%, Sharpe {b[2]:.2f} -> {'PASS' if ok else 'fail'}")
    for y0 in (2021,):
        e2, b2 = eq[eq.index >= f"{y0}-01-01"], bh[bh.index >= f"{y0}-01-01"]
        a2, c2 = B1.stats_equity(e2 / e2.iloc[0]), B1.stats_equity(b2 / b2.iloc[0])
        say(f"      since {y0}: momentum {a2[0]:.1f}%/yr, {a2[1]:.0f}%, Sharpe {a2[2]:.2f} | hold {c2[0]:.1f}%/yr, {c2[1]:.0f}%, Sharpe {c2[2]:.2f}")
    B1.RES[f"C_h6WzGDyuA_{m}"] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2),
                                  "b_cagr": round(b[0], 2), "b_dd": round(b[1], 1), "b_sharpe": round(b[2], 2), "pass": bool(ok)}


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 18 - results (plan: results/yt_hunt/batch18_PLAN.md) - round-4 transcript screen\n")
    say("== 1 Failed opening-range fade with Williams VIX Fix (Chad Trades)")
    for tf in ("m5", "m15"):
        rows = []
        for m in ("US100Cash", "US500Cash"):
            rows += orb_fade(R23.load(m, tf))
        B1.summarize(f"VNQbHIa5KE8_{tf}", rows, f"US100 + US500 {tf.upper()}")

    say("\n== 2 Gann Square of 9 levels from the last swing, close back through a level, 2R, 30 bars (Equity Global)")
    for tf in ("h1", "h4", "d1"):
        B1.summarize(f"16kGbl7p2JY_{tf}", gann_rows(tf), f"11 markets {tf.upper()}")
    B1.summarize("16kGbl7p2JY_h4_ema", gann_rows("h4", True), "11 markets H4 with the EMA200")

    say("\n== 3 Gold trend with a Treasury filter (Quantified Strategies)")
    gold_bonds()

    say("\n== 4 Risk parity with volatility targeting (Perspicium Analytics)")
    risk_parity_vt()

    say("\n== 5 Crypto weekly 4-week momentum, spot, no swaps (screened video C_h6WzGDyuA)")
    for m in ("BTCUSD", "ETHUSD"):
        crypto_mom(m)
    (OUT / "batch18_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch18_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
