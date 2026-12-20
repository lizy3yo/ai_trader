"""YouTube hunt batch 3 (2026-11-26). Plan: results/yt_hunt/batch3_PLAN.md (written before testing).

  python tools/yt_batch3_test.py     -> results/yt_hunt/batch3_results.txt + batch3_results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch2_test as B2         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


def load_any(m, tf):
    if tf == "m1":
        B = E.load(m, "m1")
        if B is not None:
            B["v"], B["tf"] = np.ones(B["n"]), 1
        return B
    if tf == "m30":
        return E.load(m, "m30")
    return R23.load(m, tf)


def rma(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


# ------------------------------------------------------------------ 1 ADX / DMI cross, 3-bar hold
def dmi(B, n=14):
    h, l, c = B["h"], B["l"], B["c"]
    up, dn = np.r_[0, np.diff(h)], -np.r_[0, np.diff(l)]
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = L.true_range(B)
    atr = rma(tr, n)
    pdi, mdi = 100 * rma(pdm, n) / atr, 100 * rma(mdm, n) / atr
    dx = 100 * np.abs(pdi - mdi) / np.where(pdi + mdi > 0, pdi + mdi, np.nan)
    return pdi, mdi, rma(np.nan_to_num(dx), n)


def adx_binary(B):
    pdi, mdi, adx = dmi(B)
    c, o, sp, a, n = B["c"], B["o"], B["sp"], B["atr"], B["n"]
    e150 = L.ema(c, 150)
    out, busy = [], -1
    for i in range(160, n - 4):
        if i <= busy or not np.isfinite(a[i]) or adx[i] <= 20:
            continue
        d = 1 if (pdi[i] > mdi[i] and pdi[i - 1] <= mdi[i - 1]) else (-1 if (pdi[i] < mdi[i] and pdi[i - 1] >= mdi[i - 1]) else 0)
        if d == 0 or (c[i] - e150[i]) * d <= 0:
            continue
        fi, xi = i + 1, i + 3
        ent = o[fi] + (sp[fi] if d > 0 else 0)
        ex = c[xi] + (0 if d > 0 else sp[xi])
        out.append({"ny": pd.Timestamp(B["t"][fi]), "R": (ex - ent) * d / a[i], "raw_up": (c[xi] - o[fi]) * d > 0})
        busy = xi
    return out


# ------------------------------------------------------------------ 2 UT Bot + Donchian ribbon
def ut_bot(B, key=3.0, n=5):
    c = B["c"]
    nloss = key * rma(L.true_range(B), n)
    ts = np.zeros(len(c))
    for i in range(1, len(c)):
        p = ts[i - 1]
        if c[i] > p and c[i - 1] > p:
            ts[i] = max(p, c[i] - nloss[i])
        elif c[i] < p and c[i - 1] < p:
            ts[i] = min(p, c[i] + nloss[i])
        else:
            ts[i] = c[i] - nloss[i] if c[i] > p else c[i] + nloss[i]
    buy = (c > ts) & (np.r_[False, c[:-1] <= ts[:-1]])
    sell = (c < ts) & (np.r_[False, c[:-1] >= ts[:-1]])
    return buy, sell


def ut_dtr(B):
    buy, sell = ut_bot(B)
    rib = L.donchian_ribbon(B)
    h, l, n = B["h"], B["l"], B["n"]
    sig = []
    for d, arr in ((1, buy), (-1, sell)):
        for i in np.flatnonzero(arr):
            if i < 30 or i + 1 >= n:
                continue
            for j in range(i, min(i + 10, n - 1)):
                if (buy if d < 0 else sell)[j] and j > i:
                    break                                   # phase ended before the ribbon agreed
                if rib[j] == d:
                    st = l[i] if d > 0 else h[i]
                    sig.append((j, d, st, [(2.0, 1.0)], {"in_R": True}))
                    break
    return sig


# ------------------------------------------------------------------ 3 approximate RSI-adaptive T3 + Squeeze Momentum
def ema_var(x, lengths):
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        a = 2.0 / (lengths[i] + 1)
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def t3_adaptive(c, rsi, v=0.7):
    lens = 5 + 45 * np.nan_to_num(rsi, nan=50) / 100

    def gd(x):
        e1 = ema_var(x, lens)
        return e1 * (1 + v) - ema_var(e1, lens) * v
    return gd(gd(gd(c)))


def squeeze(B, bb_len=27, kc_len=20):
    h, l, c = B["h"], B["l"], B["c"]
    s = pd.Series(c)
    basis, dev = s.rolling(bb_len).mean(), 2 * s.rolling(bb_len).std(ddof=0)
    ma = s.rolling(kc_len).mean()
    rng = pd.Series(L.true_range(B)).rolling(kc_len).mean()
    sqz_on = ((basis - dev) > (ma - 1.5 * rng)) & ((basis + dev) < (ma + 1.5 * rng))
    mid = (pd.Series(h).rolling(kc_len).max() + pd.Series(l).rolling(kc_len).min()) / 2
    x = s - (mid + ma) / 2
    idx = np.arange(kc_len)

    def lr(w):
        b, a = np.polyfit(idx, w, 1)
        return a + b * (kc_len - 1)
    val = x.rolling(kc_len).apply(lr, raw=True).to_numpy()
    return sqz_on.to_numpy(), val


def t3_squeeze(B):
    c, n = B["c"], B["n"]
    t3 = t3_adaptive(c, R23.rsi(c, 14))
    on, val = squeeze(B)
    released = (~on) & pd.Series(on).rolling(4).max().shift(1).fillna(0).astype(bool).to_numpy()
    up = (t3 > np.r_[np.nan, t3[:-1]]) & (val > 0) & (val > np.r_[np.nan, val[:-1]]) & released
    dn = (t3 < np.r_[np.nan, t3[:-1]]) & (val < 0) & (val < np.r_[np.nan, val[:-1]]) & released
    o, sp = B["o"], B["sp"]
    rows, pos, ent, ei = [], 0, 0.0, 0
    for i in range(60, n - 1):
        d = 1 if up[i] else (-1 if dn[i] else 0)
        if d == 0 or d == pos:
            continue
        k = i + 1
        if pos != 0:                                        # reverse: close the old position at this open
            px = o[k] + (0 if pos > 0 else sp[k])
            nights = int(B["dayi"][k] - B["dayi"][ei])
            C = B["C"]
            sw = (C["swl"] if pos > 0 else C["sws"]) * (ent / C["swref"] if C["swref"] > 0 else 1) * nights
            rows.append({"ny": pd.Timestamp(B["t"][ei]), "pct": ((px - ent) * pos + sw) / ent})
        pos, ei = d, k
        ent = o[k] + (sp[k] if d > 0 else 0)
    return rows


# ------------------------------------------------------------------ 4 Markowitz walk-forward
def max_sharpe(R: pd.DataFrame, rf=0.04, cap=1.0):
    mu, cov = R.mean().to_numpy() * 252, R.cov().to_numpy() * 252
    k = len(mu)

    def neg(w):
        return -(w @ mu - rf) / np.sqrt(w @ cov @ w)
    cons = ({"type": "eq", "fun": lambda w: w.sum() - 1},)
    best = minimize(neg, np.full(k, 1 / k), bounds=[(0, cap)] * k, constraints=cons, method="SLSQP")
    return best.x if best.success else np.full(k, 1 / k)


def walk_forward(tickers, cap, start_year=2008, look_years=3, rf=0.04):
    P = pd.concat({t: B2.adj(t) for t in tickers}, axis=1).dropna()
    r = P.pct_change().dropna()
    vals, val, w_hold, last = [], 1.0, None, None
    weights_log = {}
    for d, rr in r[r.index >= f"{start_year}-01-01"].iterrows():
        if last is None or d.year != last:
            hist = r[(r.index < d) & (r.index >= d - pd.DateOffset(years=look_years))]
            w = max_sharpe(hist, rf=rf, cap=cap)
            if w_hold is not None:
                val -= np.abs(w - w_hold / w_hold.sum()).sum() * 0.0005 * val
            w_hold = w * val
            weights_log[d.year] = dict(zip(tickers, np.round(w, 2)))
        w_hold = w_hold * (1 + rr.to_numpy())
        val = w_hold.sum()
        last = d.year
        vals.append(val)
    return pd.Series(vals, index=r[r.index >= f"{start_year}-01-01"].index), weights_log


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 3 - results (plan: results/yt_hunt/batch3_PLAN.md)\n")
    # 1 ADX binary -------------------------------------------------------------
    say("== 1 ADX(14) > 20 + DMI cross + EMA150, 3-candle trade (Alice | Binary Guides). Binary break-even = 55.6% wins")
    for tf in ("m1", "m5", "m15"):
        rows = []
        for m in E.MARKETS:
            B = load_any(m, tf)
            if B is None:
                continue
            for r in adx_binary(B):
                r["market"] = m
                rows.append(r)
        df = pd.DataFrame(rows)
        n_, mu, tt = tstat(df.R)
        say(f"   {tf.upper()}: {n_} signals, price moved the right way after 3 candles {100 * df.raw_up.mean():.1f}% (need 55.6% for binary),"
            f" CFD after spread {mu:+.3f} ATR per trade (t {tt:+.1f}), markets + {int((df.groupby('market').R.mean() > 0).sum())}/{df.market.nunique()}")
        B1.RES[f"PGX-BznIm7s_{tf}"] = {"trades": int(n_), "dir_pct": round(100 * float(df.raw_up.mean()), 1), "avg_atr": round(float(mu), 3)}
    # 2 UT Bot + DTR -------------------------------------------------------------
    say("\n== 2 UT Bot (3, 5) + Donchian Trend Ribbon, stop at the signal candle, 2R (TradingBrain)")
    for tf in ("m1", "m5", "m15"):
        rows = []
        for m in E.MARKETS:
            B = load_any(m, tf)
            if B is None:
                continue
            for r in L.run_market(B, ut_dtr(B), None):
                r.update(market=m, tf=tf.upper())
                rows.append(r)
        B1.summarize(f"of6vtldEeYY_{tf}", rows, f"11 markets {tf.upper()}")
    # 3 T3 + squeeze --------------------------------------------------------------
    say("\n== 3 APPROXIMATE RSI-adaptive T3 + Squeeze Momentum (BB 27), always in, reverse (Forex Trading Lab)")
    allr = []
    for m in E.MARKETS:
        B = load_any(m, "m30")
        if B is None:
            continue
        rows = t3_squeeze(B)
        df = pd.DataFrame(rows)
        if df.empty:
            continue
        df["market"] = m
        allr.append(df)
        if m == "BTCUSD":
            x = df[df.ny >= "2024-01-01"]
            g, lsum = x.pct[x.pct > 0].sum(), -x.pct[x.pct < 0].sum()
            say(f"   BTC M30 2024-01 -> now (video period+): {len(x)} trades, win {100 * (x.pct > 0).mean():.0f}%, profit factor {g / lsum:.2f},"
                f" growth x{(1 + x.pct).prod():.2f} (video: 181 trades, 47.5% wins, PF 2.06)")
    A = pd.concat(allr)
    by = A.groupby("market").pct.apply(lambda s: (1 + s).prod())
    say("   growth by market (full stake, M30 history): " + ", ".join(f"{k} x{v:.2f}" for k, v in by.items()))
    B1.RES["GX3kMJI3PgU"] = {"markets_up": f"{int((by > 1).sum())}/{len(by)}", "btc_growth": round(float(by.get('BTCUSD', np.nan)), 2)}
    # 4 Markowitz -------------------------------------------------------------------
    say("\n== 4 Markowitz max-Sharpe, walk-forward (weights from the previous 3 years only), QQQ SPY GLD VNQ TLT (AlgoVantages)")
    tk = ["QQQ", "SPY", "GLD", "VNQ", "TLT"]
    spy = (1 + B2.adj("SPY").pct_change().dropna()).cumprod()
    for cap, lab in ((1.0, "uncapped"), (0.35, "35% cap")):
        eq, wl = walk_forward(tk, cap)
        B2.inv_line(f"yJAKpqx0kvg_{int(cap * 100)}", f"walk-forward max-Sharpe {lab} 2008-2026", eq, spy.reindex(eq.index).ffill())
        if cap == 1.0:
            say("      weights picked: " + "; ".join(f"{y}: " + " ".join(f"{k} {v:.0%}" for k, v in w.items() if v >= 0.05) for y, w in list(wl.items())[-4:]))
    eq = B2.portfolio({t: 0.2 for t in tk}, "2008-01-01")
    B2.inv_line("yJAKpqx0kvg_eq", "equal weight 20% each 2008-2026", eq, spy.reindex(eq.index).ffill())
    eq = B2.portfolio({"SPY": 0.6, "TLT": 0.4}, "2008-01-01")
    B2.inv_line("yJAKpqx0kvg_6040", "60/40 SPY/TLT 2008-2026", eq, spy.reindex(eq.index).ffill())
    # 5 ATR candle ---------------------------------------------------------------------
    say("\n== 5 1h candle >= 1.5 ATR -> trade its colour, stop 1 ATR, target 2 ATR (Trading Uncovered)")
    rows = []
    for m in E.MARKETS:
        B = R23.load(m, "h1")
        h, l, o, c, a = B["h"], B["l"], B["o"], B["c"], B["atr"]
        t = pd.DatetimeIndex(B["t"])
        sig = [(i, 1 if c[i] > o[i] else -1, (lambda fp, a_=a[i], d=(1 if c[i] > o[i] else -1): fp - d * a_), [(2.0, 1.0)], {"in_R": True})
               for i in range(20, B["n"] - 1) if np.isfinite(a[i]) and h[i] - l[i] >= 1.5 * a[i] and c[i] != o[i] and t[i] >= pd.Timestamp("2016-01-01")]
        for r in L.run_market(B, sig, None):
            r.update(market=m, tf="H1")
            rows.append(r)
    B1.summarize("r-0gpBTHAKo", rows, "11 markets H1 2016-2026")
    df = pd.DataFrame(rows)
    b = df[df.market == "BTCUSD"]
    say(f"      Bitcoin alone (video market): {len(b)} trades, avg {b.R.mean():+.3f}R, win {100 * (b.R > 0).mean():.0f}%")
    (OUT / "batch3_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch3_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
