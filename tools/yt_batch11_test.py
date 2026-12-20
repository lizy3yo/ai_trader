"""YouTube hunt batch 11 (2026-11-26). Plan: results/yt_hunt/batch11_PLAN.md (written before testing).

  python tools/yt_batch11_test.py    -> results/yt_hunt/batch11_results.txt + batch11_results.json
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
import tools.yt_batch6_test as B6         # noqa: E402
import tools.yt_batch7_test as B7         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def prev(x, k=1):
    return np.r_[np.full(k, np.nan), x[:-k]]


def vol_rsi(c, v, n=5):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.where(d > 0, v, 0.0)).ewm(alpha=1 / n, adjust=False).mean()
    dn = pd.Series(np.where(d < 0, v, 0.0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()


def cci(B, n):
    tp = (B["h"] + B["l"] + B["c"]) / 3
    s = pd.Series(tp)
    ma = s.rolling(n).mean()
    md = s.rolling(n).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
    return ((s - ma) / (0.015 * md)).to_numpy()


def atr_units(rows):
    return [dict(r, R=r["R"] * B6.NOSTOP, coin=r["coin"] * B6.NOSTOP) for r in rows]


# ------------------------------------------------------------------ 1 volume RSI
def vrsi_xm(B):
    c, h, a = B["c"], B["h"], B["atr"]
    vr = vol_rsi(c, B["v"])
    sig = [(i, 1, (lambda fp, x=a[i]: fp - B6.NOSTOP * x), [], {}) for i in range(30, B["n"] - 1) if vr[i] < 20 and np.isfinite(a[i])]
    return sig, (lambda d: c > prev(h))


# ------------------------------------------------------------------ 2 double CCI
def double_cci(B):
    c, a = B["c"], B["atr"]
    c25, c50 = cci(B, 25), cci(B, 50)
    e34 = L.ema(c, 34)
    up = (c25 > 0) & (c50 > 0) & (c > e34)
    dn = (c25 < 0) & (c50 < 0) & (c < e34)
    sig = []
    for i in range(60, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        if up[i] and not up[i - 1]:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - 2 * x), [(1.5, 1.0)], {"in_R": True}))
        elif dn[i] and not dn[i - 1]:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + 2 * x), [(1.5, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 3 Follow Line + HMA60 + CHOP
def follow_line(B, stop_dist):
    h, l, c = B["h"], B["l"], B["c"]
    mid = L.sma(c, 21)
    sd = pd.Series(c).rolling(21).std(ddof=0).to_numpy()
    ub, lb = mid + sd, mid - sd
    a5 = L.tv_atr(B, 5)
    n = B["n"]
    line, tr = np.full(n, np.nan), np.zeros(n)
    for i in range(22, n):
        p = line[i - 1]
        if c[i] > ub[i]:
            x = l[i] - a5[i]
            if np.isfinite(p) and x < p:
                x = p
        elif c[i] < lb[i]:
            x = h[i] + a5[i]
            if np.isfinite(p) and x > p:
                x = p
        else:
            x = p
        line[i] = x
        if np.isfinite(x) and np.isfinite(p) and x != p:
            tr[i] = 1 if x > p else -1
        else:
            tr[i] = tr[i - 1]
    hm = B7.hma(c, 60)
    tr1 = L.true_range(B)
    rng = pd.Series(h).rolling(14).max() - pd.Series(l).rolling(14).min()
    chop = (100 * np.log10(pd.Series(tr1).rolling(14).sum() / rng) / np.log10(14)).to_numpy()
    sig = []
    for i in range(80, n - 1):
        if tr[i] == 1 and tr[i - 1] == -1 and c[i] > hm[i] and chop[i] < 40:
            sig.append((i, 1, (lambda fp: fp - stop_dist(fp)), [(2.0, 0.5), (4.0, 0.5)], {"in_R": True}))
        elif tr[i] == -1 and tr[i - 1] == 1 and c[i] < hm[i] and chop[i] < 40:
            sig.append((i, -1, (lambda fp: fp + stop_dist(fp)), [(2.0, 0.5), (4.0, 0.5)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 4 overnight crash bounce (S&P 500 members)
def overnight_crash():
    P = pd.read_pickle(ROOT / "data/sp500/prices.pkl", compression="gzip")
    O, C = P["Open"].astype(float), P["Close"].astype(float)
    nxt = O.shift(-1)
    drop = (C < 0.8 * O) & (C > 3)
    rows = []
    for dte in drop.index[drop.any(axis=1)]:
        row = drop.loc[dte]
        names = row[row].index
        top = (O.loc[dte, names] - C.loc[dte, names]).abs().sort_values(ascending=False).index[:5]
        for s in top:
            if np.isfinite(nxt.loc[dte, s]):
                rows.append({"date": dte, "sym": s, "ret": nxt.loc[dte, s] * 0.999 / (C.loc[dte, s] * 1.001) - 1})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ 5 Keltner middle-line exit
def keltner_mid(B, n=24, k=2.0):
    c = B["c"]
    a = L.tv_atr(B, n)
    mid = L.ema(c, n)
    ub = mid + k * a
    sig = [(i, 1, (lambda fp, x=a[i]: fp - B6.NOSTOP * 2 * x), [], {}) for i in range(n + 5, B["n"] - 1) if c[i] > ub[i]]
    return sig, (lambda d: c < mid)


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 11 - results (plan: results/yt_hunt/batch11_PLAN.md)\n")
    say("== 1 Volume RSI(5) < 20 -> buy, sell when close > yesterday's high (Quantified Strategies)")
    say("   video: SPY 1993+ 353 trades, +0.5% per trade, 5.5%/yr, in market 14%")
    for t in ("SPY", "QQQ"):
        d = B1.etf(t)
        c, h = d.AClose.to_numpy(), d.AHigh.to_numpy()
        vr = vol_rsi(c, d.Volume.to_numpy(float))
        tr = B1.etf_long_trades(d, vr < 20, c > np.r_[np.nan, h[:-1]], at_close_entry=True)
        n_, mu, tt = tstat(tr.ret)
        half = len(tr) // 2
        yrs = (d.index[-1] - d.index[0]).days / 365.25
        say(f"   {t}: {n_} trades, win {100 * (tr.ret > 0).mean():.0f}%, avg {100 * mu:+.2f}% per trade, t {tt:+.1f}, halves "
            f"{100 * tr.ret[:half].mean():+.2f}/{100 * tr.ret[half:].mean():+.2f}%, compounded {100 * ((1 + tr.ret).prod() ** (1 / yrs) - 1):.1f}%/yr, "
            f"in market {100 * tr.bars.sum() / len(d):.0f}%")
        B1.RES[f"SXXv3uuc_XQ_{t}"] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2)}
    B1.summarize("SXXv3uuc_XQ_xm", atr_units(B6.run(MK, "d1", vrsi_xm)), "11 markets D1 (tick volume, ATR units)")

    say("\n== 2 Double CCI 25/50 > 0 + close > EMA34, 2 ATR stop, 3 ATR target (backtest graveyard)")
    for tf in ("h1", "h4"):
        B1.summarize(f"q3I0PN12axM_{tf}", B6.run(MK, tf, double_cci), f"11 markets {tf.upper()}")

    say("\n== 3 Follow Line flip + HMA60 + Choppiness < 40, 2% stop, half at 4%, rest at 8% (Tradingade)")
    btc = R23.load("BTCUSD", "m15")
    kk = 0.02 * float(np.nanmedian(btc["c"])) / float(np.nanmedian(btc["atr"]))
    say(f"   2% of BTC = {kk:.1f} x median M15 ATR; same multiple elsewhere")
    rows = []
    for m in ["BTCUSD", "ETHUSD"] + [x for x in MK if x != "BTCUSD"]:
        B = R23.load(m, "m15")
        if B is None:
            continue
        ma = float(np.nanmedian(B["atr"]))
        fn = (lambda fp: 0.02 * fp) if m in ("BTCUSD", "ETHUSD") else (lambda fp, x=kk * ma: x)
        for r in L.run_market(B, follow_line(B, fn), None):
            r.update(market=m, tf="M15")
            rows.append(r)
    B1.summarize("7u41sM2vyjo_crypto", [r for r in rows if r["market"] in ("BTCUSD", "ETHUSD")], "BTC + ETH M15")
    B1.summarize("7u41sM2vyjo", [r for r in rows if r["market"] != "ETHUSD"], "11 markets M15")

    say("\n== 4 Overnight bounce after a > 20% intraday drop (StrategyQuant; video universe Russell 2000 - here S&P 500 members, info only)")
    oc = overnight_crash()
    if len(oc):
        n_, mu, tt = tstat(oc.ret)
        say(f"   {n_} trades 1995-2026, win {100 * (oc.ret > 0).mean():.0f}%, avg {100 * mu:+.2f}% per trade (after 0.1%/side), t {tt:+.1f}")
        B1.RES["mUPzr5MSWjg"] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2)}

    say("\n== 5 Keltner EMA24 +- 2 ATR breakout, exit on a close below the EMA, long only (AlgoTrading Strategies)")
    B1.summarize("DhnwMO6bjQg_crypto", atr_units(B6.run(["BTCUSD", "ETHUSD"], "h4", keltner_mid)), "BTC + ETH H4 (R per 2 ATR)")
    B1.summarize("DhnwMO6bjQg", atr_units(B6.run(MK, "h4", keltner_mid)), "11 markets H4")
    (OUT / "batch11_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch11_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
