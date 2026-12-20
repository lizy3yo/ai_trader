"""YouTube hunt batch 15 (2026-11-26). Plan: results/yt_hunt/batch15_PLAN.md (written before testing).

  python tools/yt_batch15_test.py    -> results/yt_hunt/batch15_results.txt + batch15_results.json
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
import tools.yt_batch2_test as B2         # noqa: E402
import tools.yt_batch4_robust as B4R      # noqa: E402
import tools.yt_batch12_test as B12       # noqa: E402
import tools.yt_rayner_sp500 as RS        # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def prev(x, k=1):
    return np.r_[np.full(k, np.nan), x[:-k]]


def squeeze_mom(B, kc_len=10):
    h, l, c = B["h"], B["l"], B["c"]
    hh = pd.Series(h).rolling(kc_len).max().to_numpy()
    ll = pd.Series(l).rolling(kc_len).min().to_numpy()
    return B12.linreg_val(c - ((hh + ll) / 2 + L.sma(c, kc_len)) / 2, kc_len)


# ------------------------------------------------------------------ 1 three-bar momentum
def three_bar(B, filt=False):
    o, h, l, c, a = B["o"], B["h"], B["l"], B["c"], B["atr"]
    rng = h - l
    g = c > o
    mom = squeeze_mom(B)
    sm = L.rma(c, 100)
    r = R23.rsi(c, 14)
    sig = []
    for i in range(110, B["n"] - 1):
        if g[i] and g[i - 1] and g[i - 2] and rng[i] > rng[i - 1] > rng[i - 2] and np.isfinite(a[i]):
            if filt and not (c[i] > sm[i] and r[i] < 65):
                continue
            sig.append((i, 1, (lambda fp, x=a[i]: fp - 10 * x), [], {}))
    ex = (mom < 0) & (prev(mom) >= 0)
    return sig, (lambda d: ex)


def run(markets, tf, fn, resample=None):
    out = []
    for m in markets:
        B = R23.load(m, tf)
        if B is None:
            continue
        if resample:
            B = B4R.resample_B(B, resample)
        res = fn(B)
        sig, exf = res if isinstance(res, tuple) else (res, None)
        for r in L.run_market(B, sig, exf):
            r.update(market=m, tf=(resample or tf).upper(), R=r["R"] * 10, coin=r["coin"] * 10) if isinstance(res, tuple) else r.update(market=m, tf=(resample or tf).upper())
            out.append(r)
    return out


# ------------------------------------------------------------------ 2 StochRSI + triple EMA
def stochrsi_ema(B):
    c, a = B["c"], B["atr"]
    r = pd.Series(R23.rsi(c, 14))
    st = 100 * (r - r.rolling(14).min()) / (r.rolling(14).max() - r.rolling(14).min())
    k = st.rolling(3).mean().to_numpy()
    d = pd.Series(k).rolling(3).mean().to_numpy()
    e8, e14, e50 = L.ema(c, 8), L.ema(c, 14), L.ema(c, 50)
    sig = []
    for i in range(70, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        if c[i] > e8[i] > e14[i] > e50[i] and k[i] > d[i] and k[i - 1] <= d[i - 1] and k[i] > 50 and d[i] > 50:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - 3 * x), [(2 / 3, 1.0)], {"in_R": True}))
        elif c[i] < e8[i] < e14[i] < e50[i] and k[i] < d[i] and k[i - 1] >= d[i - 1] and k[i] < 50 and d[i] < 50:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + 3 * x), [(2 / 3, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 3 DCA vs dip vs lump
def dca_compare(dip=0.10, cash_tbill=False):
    px = B2.adj("SPY")
    px = px[(px.index >= "1996-01-01") & (px.index <= "2025-12-31")]
    bil = B2.adj("BIL").pct_change().reindex(px.index).fillna(0.0)
    cash_r = bil.where(px.index >= "2007-06-01", 0.03 / 252) if cash_tbill else pd.Series(0.0, index=px.index)
    first_m = set(px.index.to_series().groupby(px.index.to_period("M")).min())
    first_y = set(px.index.to_series().groupby(px.index.year).min())
    peak = px.cummax()
    sh_dca = sh_lump = sh_dip = 0.0
    cash = 0.0
    buys = 0
    for dte, p in px.items():
        cash *= 1 + cash_r[dte]
        if dte in first_m:
            sh_dca += 500 / p
        if dte in first_y:
            sh_lump += 6000 / p
            cash += 6000
        if cash > 0 and p <= peak[dte] * (1 - dip):
            sh_dip += cash / p
            cash = 0.0
            buys += 1
    last = px.iloc[-1]
    return sh_dca * last, sh_lump * last, sh_dip * last + cash, buys


# ------------------------------------------------------------------ 4 12-1 momentum top 30
def momentum_top30(cost=0.001):
    C = RS.P["Close"].astype(float)
    idx = C.index
    mom = C.shift(21) / C.shift(252) - 1
    reb = [d for d in idx.to_series().groupby([idx.year, idx.month]).min() if d.month in (1, 7) and d.year >= 1996]
    ret = C.pct_change(fill_method=None).fillna(0.0)
    w = pd.Series(0.0, index=C.columns)
    vals, v = [], 1.0
    rset = set(reb)
    for dte in idx[idx >= reb[0]]:
        v *= 1 + (w * ret.loc[dte]).sum()
        if dte in rset:
            m = mom.loc[dte].dropna()
            top = m.sort_values(ascending=False).index[:30]
            nw = pd.Series(0.0, index=C.columns)
            nw[top] = 1 / 30
            v *= 1 - cost * (nw - w).abs().sum()
            w = nw
        else:
            gr = w * (1 + ret.loc[dte])
            w = gr / gr.sum() if gr.sum() > 0 else w
        vals.append(v)
    eq = pd.Series(vals, index=idx[idx >= reb[0]])
    _, ew, _, _ = RS.run(start=str(reb[0].date()))
    return eq, ew


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 15 - results (plan: results/yt_hunt/batch15_PLAN.md)\n")
    say("== 1 Three expanding green candles -> buy; exit when squeeze momentum turns negative; 10 ATR stop (TradeSmart)")
    say("   (R per 1 ATR: results rescaled from the 10-ATR stop)")
    B1.summarize("zLpzTberr2w_btc2h", run(["BTCUSD"], "h1", three_bar, "2h"), "BTC 2h (video)")
    B1.summarize("zLpzTberr2w_btc4h", run(["BTCUSD"], "h4", three_bar), "BTC 4h")
    B1.summarize("zLpzTberr2w_btcd1", run(["BTCUSD"], "d1", three_bar), "BTC D1")
    B1.summarize("zLpzTberr2w_btc2h_f", run(["BTCUSD"], "h1", lambda B: three_bar(B, True), "2h"), "BTC 2h with SMMA100 + RSI<65 filter")
    B1.summarize("zLpzTberr2w_h4", run(MK, "h4", three_bar), "11 markets H4")
    B1.summarize("zLpzTberr2w_d1", run(MK, "d1", three_bar), "11 markets D1")

    say("\n== 2 StochRSI cross + EMA 8>14>50, stop 3 ATR, target 2 ATR (The Trading Muse; original rule)")
    B1.summarize("ZfCK82BV2ZY_btc", run(["BTCUSD"], "h1", stochrsi_ema), "BTC H1 (video)")
    B1.summarize("ZfCK82BV2ZY", run(MK, "h1", stochrsi_ema), "11 markets H1")

    say("\n== 3 $6,000 a year into SPY 1996-2025: monthly DCA vs buy the dip vs January lump sum (Bald Investor)")
    say("   video: DCA $1,157,127, dip (10%) $1,122,804, lump sum $1,195,345")
    for dip, tb in ((0.10, False), (0.10, True), (0.05, False), (0.15, False), (0.20, False)):
        dca, lump, dp, buys = dca_compare(dip, tb)
        say(f"   dip {100 * dip:.0f}%{' (cash earns T-bills)' if tb else '':22s}: DCA ${dca:,.0f}, lump ${lump:,.0f}, dip ${dp:,.0f} ({buys} buys) -> dip {'beats' if dp > dca else 'trails'} DCA by ${abs(dp - dca):,.0f}")
        B1.RES[f"ITPzA3OUtRM_{dip}_{int(tb)}"] = {"dca": round(dca), "lump": round(lump), "dip": round(dp), "buys": buys}

    say("\n== 4 12-1 month momentum, top 30 equal weight, rebalanced Jan + Jul (Ceta Research)")
    eq, ew = momentum_top30()
    a, s = B1.stats_equity(ew), B1.stats_equity(eq)
    ok = s[2] > a[2] and s[1] > a[1] and s[0] >= a[0] - 1
    say(f"   today's S&P 500 members: CAGR {s[0]:.1f}%, worst drop {s[1]:.0f}%, Sharpe {s[2]:.2f} | equal-weight hold of the same {a[0]:.1f}%, {a[1]:.0f}%, {a[2]:.2f} -> {'PASS' if ok else 'fail'}")
    B1.RES["B82zrq-L30g"] = {"cagr": round(s[0], 2), "dd": round(s[1], 1), "sharpe": round(s[2], 2), "pass": bool(ok)}
    (OUT / "batch15_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch15_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
