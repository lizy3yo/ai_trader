"""YouTube hunt batch 7 (2026-11-26). Plan: results/yt_hunt/batch7_PLAN.md (written before testing).

  python tools/yt_batch7_test.py     -> results/yt_hunt/batch7_results.txt + batch7_results.json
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
import tools.yt_batch6_test as B6         # noqa: E402

R23.TFMIN.setdefault("m1", 1)
OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def prev(x, k=1):
    return np.r_[np.full(k, np.nan), x[:-k]]


def wma(x, n):
    w = np.arange(1, n + 1, dtype=float)
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = np.convolve(x, w[::-1], mode="valid") / w.sum()
    return out


def hma(x, n):
    a = 2 * wma(x, n // 2) - wma(x, n)
    a = np.nan_to_num(a, nan=np.nan)
    first = np.argmax(np.isfinite(a))
    out = np.full(len(x), np.nan)
    out[first:] = wma(a[first:], int(np.sqrt(n)))
    return out


def ny_minutes(B):
    t = pd.DatetimeIndex(B["t"])
    return (t.hour * 60 + t.minute).to_numpy(), t.normalize().to_numpy()


# ------------------------------------------------------------------ 1 EMA 10/34 + momentum
def ema_mom(B):
    c, h, l, a = B["c"], B["h"], B["l"], B["atr"]
    e10, e34 = L.ema(c, 10), L.ema(c, 34)
    m10, m34 = c - prev(c, 10), c - prev(c, 34)
    mins, day = ny_minutes(B)
    tf = B["tf"]
    sig, used = [], set()
    for i in range(60, B["n"] - 1):
        if not (9 * 60 + 35 <= mins[i] <= 15 * 60 + 30) or day[i] in used or not np.isfinite(a[i]):
            continue
        for d in (1, -1):                                           # d = trade direction
            if not ((e10[i] - e34[i]) * d > 0 and m10[i] * d > 0 and m10[i - 1] * d <= 0):
                continue
            j = i - 1                                                # the counter-move of Mom10
            while j > i - 30 and m10[j - 1] * d <= 0:
                j -= 1
            if j <= i - 30 or (m34[j:i + 1] * d >= 0).any():
                continue
            near = (l[j:i] <= e34[j:i] + 0.25 * a[j:i]).any() if d > 0 else (h[j:i] >= e34[j:i] - 0.25 * a[j:i]).any()
            if not near or (c[i] - e34[i]) * d <= 0 or (c[i] - e10[i]) * d <= 0:
                continue
            st = l[i - 9:i + 1].min() if d > 0 else h[i - 9:i + 1].max()
            sig.append((i, d, st, [(2.0, 1.0)], {"in_R": True}))
            used.add(day[i])
            break
    flat = mins >= 15 * 60 + 55 - tf
    return sig, (lambda d: flat)


# ------------------------------------------------------------------ 2 All-Weather
def all_weather(start="2006-03-01", freq="Y", cost=0.0005):
    W = {"TLT": 0.40, "SPY": 0.30, "IEF": 0.15, "GLD": 0.075, "DBC": 0.075}
    P = pd.concat({t: B2.adj(t) for t in W}, axis=1).dropna()
    P = P[P.index >= start]
    r = P.pct_change().fillna(0.0)
    per = P.index.to_period("Y" if freq == "Y" else "Q")
    first = set(P.index.to_series().groupby(per).min())
    tw = np.array(list(W.values()))
    h, vals = tw.copy(), []
    for dte, rr in r.iterrows():
        h = h * (1 + rr.to_numpy())
        v = h.sum()
        if dte in first:
            tc = cost * np.abs(h / v - tw).sum()
            v *= 1 - tc
            h = tw * v
        vals.append(v)
    eq = pd.Series(vals, index=P.index)
    spy = (1 + B2.adj("SPY").pct_change().reindex(P.index).fillna(0.0)).cumprod()
    return eq / eq.iloc[0], spy


# ------------------------------------------------------------------ 3 Bollinger 200/4 stock portfolio
def load_stocks():
    S = {}
    for p in sorted((ROOT / "data/stocks").glob("*_d1.csv")):
        d = pd.read_csv(p, parse_dates=["time"]).set_index("time")
        if len(d) > 600:
            S[p.stem[:-3]] = d
    return S


def bb_stock_portfolio(cost=0.001, slots=10):
    S = load_stocks()
    idx = sorted(set().union(*[d.index for d in S.values()]))
    idx = pd.DatetimeIndex(idx)
    O = pd.DataFrame({k: d.open for k, d in S.items()}).reindex(idx)
    C = pd.DataFrame({k: d.close for k, d in S.items()}).reindex(idx)
    mid = C.rolling(200).mean()
    sd = C.rolling(200).std(ddof=0)
    ent = C > mid + 4 * sd
    ext = C < mid - 0.5 * sd
    roc = C / C.shift(300) - 1
    U = R23.load("US500Cash", "d1")
    uc = pd.Series(U["c"], index=pd.DatetimeIndex(U["t"]).normalize()).groupby(level=0).last()
    regime = (uc > uc.rolling(300).mean()).reindex(idx).ffill().fillna(False)
    cash, pos, eq, trades = 1.0, {}, [], []
    Ov, Cv = O.to_numpy(), C.to_numpy()
    cols = list(C.columns)
    pend_buy, pend_sell = [], []
    for k, dte in enumerate(idx):
        # fills at today's open (decided yesterday)
        for s in pend_sell:
            j = cols.index(s)
            if s in pos and np.isfinite(Ov[k, j]):
                sh, ep, edt = pos.pop(s)
                cash += sh * Ov[k, j] * (1 - cost)
                trades.append({"ny": edt, "R": Ov[k, j] * (1 - cost) / (ep * (1 + cost)) - 1, "market": s})
        val = cash + sum(sh * (np.nan_to_num(Cv[k - 1, cols.index(s)]) if k else 0) for s, (sh, _, _) in pos.items())
        for s in pend_buy:
            j = cols.index(s)
            if len(pos) >= slots or s in pos or not np.isfinite(Ov[k, j]):
                continue
            amt = min(val / slots, cash)
            if amt <= 0:
                break
            sh = amt / (Ov[k, j] * (1 + cost))
            cash -= amt
            pos[s] = (sh, Ov[k, j], dte)
        # end of day: mark and decide
        mv = 0.0
        for s, (sh, _, _) in pos.items():
            px = Cv[k, cols.index(s)]
            mv += sh * (px if np.isfinite(px) else 0.0)
        eq.append(cash + mv)
        pend_sell = [s for s in pos if bool(ext.iloc[k][s])]
        pend_buy = []
        if regime.iloc[k] and len(pos) - len(pend_sell) < slots:
            cand = [s for s in cols if bool(ent.iloc[k][s]) and s not in pos and np.isfinite(roc.iloc[k][s])]
            pend_buy = sorted(cand, key=lambda s: -roc.iloc[k][s])
    eq = pd.Series(eq, index=idx)
    # benchmark: equal weight of the same stocks, yearly rebalance, same cost
    R = C.pct_change().fillna(0.0)
    first = set(idx.to_series().groupby(idx.to_period("Y")).min())
    w = np.zeros(len(cols))
    vals, v = [], 1.0
    for k, dte in enumerate(idx):
        live = np.isfinite(Cv[k])
        if k:
            w = w * (1 + np.nan_to_num(R.iloc[k].to_numpy()))
            v = w.sum() if w.sum() > 0 else v
        if dte in first or w.sum() == 0:
            tw = live / live.sum() * v
            v -= cost * np.abs(tw - w).sum() if w.sum() > 0 else cost * v
            w = live / live.sum() * v
        vals.append(v)
    ew = pd.Series(vals, index=idx)
    spy = (1 + B2.adj("SPY").pct_change().reindex(idx).fillna(0.0)).cumprod()
    return eq, ew / ew.iloc[0], spy, pd.DataFrame(trades)


# ------------------------------------------------------------------ 4 Fibonacci 0.618 limit
def fib618(B, k=3):
    h, l, c, a, n = B["h"], B["l"], B["c"], B["atr"], B["n"]
    hr = pd.DatetimeIndex(B["t"]).hour.to_numpy()
    highs, lows, orders = [], [], []                    # (bar, price)
    for i in range(2 * k, n - 1):
        p = i - k
        new_h = h[p] > h[p - k:p].max() and h[p] >= h[p + 1:i + 1].max()
        new_l = l[p] < l[p - k:p].min() and l[p] <= l[p + 1:i + 1].min()
        if new_l:
            lows.append((p, l[p]))
        if new_h:
            highs.append((p, h[p]))
        for d, piv, opp in ((1, highs, lows), (-1, lows, highs)):
            if not ((d > 0 and new_h) or (d < 0 and new_l)) or len(piv) < 2 or not (3 <= hr[i] <= 16) or not np.isfinite(a[i]):
                continue
            (pj, X), (pp, Xp) = piv[-1], piv[-2]
            if (X - Xp) * d <= 0:
                continue
            mids = [q for q in opp if pp < q[0] < pj]
            befores = [q for q in opp if q[0] < pp]
            if not mids or not befores:
                continue
            Y = min(q[1] for q in mids) if d > 0 else max(q[1] for q in mids)
            if (Y - befores[-1][1]) * d <= 0 or not ((c[pp + 1:pj + 1] - Xp) * d > 0).any():
                continue
            leg = abs(X - Y)
            limit = X - d * 0.618 * leg
            stop = Y - d * 0.1 * a[i]
            orders.append((i, i + 1, i + 60, i + 600, d, limit, stop, X))
    return orders


def run_orders(markets, tf, fn):
    out = []
    for m in markets:
        B = R23.load(m, tf)
        if B is None:
            continue
        for r in E.run_orders(B, fn(B)):
            r.update(market=m, tf=tf.upper())
            out.append(r)
    return out


# ------------------------------------------------------------------ 5 Ichimoku cloud + Hull 180
def ichi_hull(B):
    h, l, c = B["h"], B["l"], B["c"]
    hh = lambda n: pd.Series(h).rolling(n).max().to_numpy()
    ll = lambda n: pd.Series(l).rolling(n).min().to_numpy()
    ten, kij = (hh(9) + ll(9)) / 2, (hh(26) + ll(26)) / 2
    sa, sb = prev((ten + kij) / 2, 26), prev((hh(52) + ll(52)) / 2, 26)
    top, bot = np.fmax(sa, sb), np.fmin(sa, sb)
    hu = hma(c, 180)
    up, dn = hu > prev(hu, 2), hu < prev(hu, 2)
    sig = []
    for i in range(300, B["n"] - 1):
        if c[i] > top[i] and c[i - 1] <= top[i - 1] and up[i] and c[i] > hu[i]:
            sig.append((i, 1, l[i - 9:i + 1].min(), [(1.5, 1.0)], {"in_R": True}))
        elif c[i] < bot[i] and c[i - 1] >= bot[i - 1] and dn[i] and c[i] < hu[i]:
            sig.append((i, -1, h[i - 9:i + 1].max(), [(1.5, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 6 Wyckoff spring / upthrust
def wyckoff(B, stop_dist_fn):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    H = pd.Series(h).rolling(20).max().to_numpy()
    Lo = pd.Series(l).rolling(20).min().to_numpy()
    Rg = H - Lo
    flag = np.abs(prev(o, 19) - c) < 0.5 * Rg
    rows, busy, j = [], -1, 21
    while j < n - 2:
        i = j - 1
        if j <= busy or not flag[i] or not np.isfinite(Rg[i]):
            j += 1
            continue
        d = 1 if l[j] < Lo[i] else (-1 if h[j] + sp[j] > H[i] else 0)
        if d == 0:
            j += 1
            continue
        lvl = h[j - 5:j].max() if d > 0 else l[j - 5:j].min()
        cancel = Lo[i] - 0.1 * Rg[i] if d > 0 else H[i] + 0.1 * Rg[i]
        fi, fp = None, None
        if (d > 0 and l[j] > cancel) or (d < 0 and h[j] + sp[j] < cancel):
            for k in range(j + 1, min(j + 21, n - 1)):
                if d > 0:
                    if h[k] + sp[k] >= lvl:
                        fi, fp = k, max(lvl, o[k] + sp[k])
                        break
                    if l[k] <= cancel:
                        break
                else:
                    if l[k] <= lvl:
                        fi, fp = k, min(lvl, o[k])
                        break
                    if h[k] + sp[k] >= cancel:
                        break
        if fi is None:
            j += 1
            continue
        sd = stop_dist_fn(fp)
        st, tg = fp - d * sd, fp + d * 4 * sd
        R, ex = L.walk_custom(B, fi, d, fp, st, None, [(tg, 1.0)])
        if np.isfinite(R):
            rows.append({"ny": pd.Timestamp(B["t"][fi]), "dir": d, "R": R, "coin": L.coin_matched(B, fi, ex, sd)})
        busy = ex
        j = ex + 1
    return rows


# ------------------------------------------------------------------ main
def port_line(key, label, eq, bh, bname):
    a, b = B1.stats_equity(bh), B1.stats_equity(eq)
    ok = b[2] > a[2] and b[1] > a[1] and b[0] >= a[0] - 1.0
    say(f"   {label}: CAGR {b[0]:.1f}%, worst drop {b[1]:.0f}%, Sharpe {b[2]:.2f} | {bname} {a[0]:.1f}%, {a[1]:.0f}%, {a[2]:.2f} -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"cagr": round(b[0], 2), "dd": round(b[1], 1), "sharpe": round(b[2], 2), "bh_cagr": round(a[0], 2),
                   "bh_dd": round(a[1], 1), "bh_sharpe": round(a[2], 2), "pass": bool(ok)}


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 7 - results (plan: results/yt_hunt/batch7_PLAN.md)\n")
    say("== 1 EMA 10/34 + momentum zero-line re-cross, NY session, 2R (Trading Test Lab / Trader DNA)")
    for tf in ("m1", "m5"):
        B1.summarize(f"3fJviYYwibU_us100_{tf}", B6.run(["US100Cash"], tf, ema_mom), f"US100 {tf.upper()}")
    B1.summarize("3fJviYYwibU_m5", B6.run(MK, "m5", ema_mom), "11 markets M5")
    B1.summarize("3fJviYYwibU_m1", B6.run(MK, "m1", ema_mom), "10 markets M1")

    say("\n== 2 All-Weather 40 TLT / 30 SPY / 15 IEF / 7.5 GLD / 7.5 DBC (The Honest Backtest)")
    for f, lab in (("Y", "yearly rebalance"), ("Q", "quarterly rebalance")):
        eq, spy = all_weather(freq=f)
        port_line(f"5fnRfgDgcHI_{f}", f"All-Weather {lab} 2006-03+", eq, spy, "SPY")

    say("\n== 3 Bollinger 200/4 breakout, exit below BB 200/0.5, index > SMA300, 10 slots (Rayner Teo)")
    eq, ew, spy, tr = bb_stock_portfolio()
    port_line("LX1dEz_ax7Q_ew", "54 XM US stocks 2012-2026 vs equal-weight hold of the same", eq, ew, "equal-weight 54")
    port_line("LX1dEz_ax7Q_spy", "same vs SPY", eq, spy, "SPY")
    if len(tr):
        n_, mu, tt = tstat(tr.R)
        say(f"      {n_} trades, win {100 * (tr.R > 0).mean():.0f}%, avg {100 * mu:+.1f}% per trade, t {tt:+.1f}")

    say("\n== 4 Fibonacci 0.618 limit after a break of structure, target the swing high, London-NY (The Moving Average)")
    B1.summarize("2GAAK_JhNW0_eur", run_orders(["EURUSD"], "m1", fib618), "EURUSD M1")
    B1.summarize("2GAAK_JhNW0_m1", run_orders(MK, "m1", fib618), "10 markets M1")
    B1.summarize("2GAAK_JhNW0_m5", run_orders(MK, "m5", fib618), "11 markets M5")

    say("\n== 5 Ichimoku cloud break + Hull 180 direction, 10-bar swing stop, 1.5R (Trading Camp)")
    B1.summarize("iHHEL_x5g1k_m1", B6.run(MK, "m1", ichi_hull), "10 markets M1")
    B1.summarize("iHHEL_x5g1k_m5", B6.run(MK, "m5", ichi_hull), "11 markets M5")

    say("\n== 6 Wyckoff spring / upthrust: 20-bar range break, 5-bar stop entry back inside, 0.3% stop, 4R (Profectus AI)")
    G = R23.load("GBPUSD", "h1")
    kg = 0.003 * float(np.nanmedian(G["c"])) / float(np.nanmedian(G["atr"]))
    say(f"   0.3% of GBPUSD = {kg:.1f} x median H1 ATR; same multiple elsewhere")
    for tf in ("h1", "h4"):
        rows = []
        for m in MK:
            B = R23.load(m, tf)
            ma = float(np.nanmedian(R23.load(m, "h1")["atr"]))
            fn = (lambda fp: 0.003 * fp) if m == "GBPUSD" else (lambda fp, x=kg * ma: x)
            for r in wyckoff(B, fn):
                r.update(market=m, tf=tf.upper())
                rows.append(r)
        if tf == "h1":
            B1.summarize("0tU2gfUhPN4_gbp", [r for r in rows if r["market"] == "GBPUSD"], "GBPUSD H1 (video)")
        B1.summarize(f"0tU2gfUhPN4_{tf}", rows, f"11 markets {tf.upper()}")
    (OUT / "batch7_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch7_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
