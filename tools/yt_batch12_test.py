"""YouTube hunt batch 12 (2026-11-26). Plan: results/yt_hunt/batch12_PLAN.md (written before testing).

  python tools/yt_batch12_test.py    -> results/yt_hunt/batch12_results.txt + batch12_results.json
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

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def prev(x, k=1):
    return np.r_[np.full(k, np.nan), x[:-k]]


def trade_line(key, label, rets, n_days=None):
    r = pd.Series(rets).dropna()
    n_, mu, tt = tstat(r)
    h = len(r) // 2
    extra = f", in market {100 * n_days:.0f}%" if n_days is not None else ""
    say(f"   {label}: {n_} trades, win {100 * (r > 0).mean():.0f}%, avg {100 * mu:+.3f}% per trade, t {tt:+.1f}, halves "
        f"{100 * r.iloc[:h].mean():+.3f}/{100 * r.iloc[h:].mean():+.3f}%{extra}")
    B1.RES[key] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2),
                   "pass_trade": bool(tt >= 3 and r.iloc[:h].mean() > 0 and r.iloc[h:].mean() > 0)}


def curve_line(key, label, daily_ret, bh):
    eq, b = (1 + daily_ret).cumprod(), (1 + bh).cumprod()
    a, s = B1.stats_equity(b), B1.stats_equity(eq)
    ok = s[2] > a[2] and s[1] > a[1] and s[0] >= a[0] - 1.0
    say(f"      curve: CAGR {s[0]:.1f}%, worst drop {s[1]:.0f}%, Sharpe {s[2]:.2f} | hold {a[0]:.1f}%, {a[1]:.0f}%, {a[2]:.2f} -> {'PASS' if ok else 'fail'} (investing bar)")
    B1.RES[key + "_curve"] = {"cagr": round(s[0], 2), "dd": round(s[1], 1), "sharpe": round(s[2], 2), "pass": bool(ok)}


# ------------------------------------------------------------------ 1 NR7 breakout
def nr7(B, shorts=False):
    h, l, c = B["h"], B["l"], B["c"]
    rng = h - l
    a = pd.Series(L.true_range(B)).rolling(14).mean().to_numpy()
    is_nr7 = rng <= pd.Series(rng).rolling(7).min().to_numpy()
    sig = []
    for i in range(20, B["n"] - 1):
        if not is_nr7[i - 1] or not np.isfinite(a[i]):
            continue
        if c[i] > h[i - 1]:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - 3 * x), [], {}))
        elif shorts and c[i] < l[i - 1]:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + 3 * x), [], {}))
    return sig


def run_hold(markets, tf, fn, hold):
    out = []
    for m in markets:
        B = R23.load(m, tf)
        for r in L.run_market(B, fn(B), None, max_hold=hold):
            r.update(market=m, tf=tf.upper())
            out.append(r)
    return out


# ------------------------------------------------------------------ calendar helpers (ETF)
def month_pos(idx):
    s = pd.Series(np.arange(len(idx)), index=idx)
    per = idx.to_period("M")
    first = s.groupby(per).transform("min").to_numpy()
    last = s.groupby(per).transform("max").to_numpy()
    k = np.arange(len(idx))
    return k - first + 1, last - k + 1           # trading day of month (1 = first), days from end (1 = last)


def window_trades(c, idx, entry_mask, exit_mask, cost):
    rets, days, i, n = [], 0, 0, len(c)
    while i < n - 1:
        if entry_mask[i]:
            j = i + 1
            while j < n - 1 and not exit_mask[j]:
                j += 1
            rets.append((idx[i], c[j] * (1 - cost) / (c[i] * (1 + cost)) - 1))
            days += j - i
            i = j
            continue
        i += 1
    return rets, days


def tom(ticker, first_day_only=False, cost=0.0005):
    d = B1.etf(ticker)
    c, idx = d.AClose.to_numpy(), d.index
    dom, dfe = month_pos(idx)
    if first_day_only:
        ent, ex = dfe == 1, dom == 1
    else:
        ent, ex = dfe == 2, dom == 3
    rets, days = window_trades(c, idx, ent, ex, cost)
    r = pd.Series(c).pct_change().fillna(0.0).to_numpy()
    w = np.zeros(len(c))
    for dte, _ in rets:
        i = idx.get_loc(dte)
        j = i + 1
        while j < len(c) and not ex[j]:
            j += 1
        w[i + 1:j + 1] = 1.0
    daily = pd.Series(w * r, index=idx) - pd.Series(np.r_[0, np.abs(np.diff(w))] * cost, index=idx)
    return [x for _, x in rets], days / len(c), daily, pd.Series(r, index=idx)


def tuesday(ticker, cost=0.0005):
    d = B1.etf(ticker)
    c, h, idx = d.AClose.to_numpy(), d.AHigh.to_numpy(), d.index
    mon = idx.dayofweek.to_numpy() == 0
    ent = mon & (c < prev(c))
    rets, days, i, n = [], 0, 0, len(c)
    w = np.zeros(n)
    while i < n - 1:
        if ent[i]:
            j = i + 1
            while j < n - 1 and not (c[j] > h[j - 1]) and j - i < 5:
                j += 1
            rets.append(c[j] * (1 - cost) / (c[i] * (1 + cost)) - 1)
            w[i + 1:j + 1] = 1.0
            days += j - i
            i = j
            continue
        i += 1
    r = pd.Series(c).pct_change().fillna(0.0).to_numpy()
    daily = pd.Series(w * r, index=idx) - pd.Series(np.r_[0, np.abs(np.diff(w))] * cost, index=idx)
    return rets, days / n, daily, pd.Series(r, index=idx)


def tlt_eom(mode, cost=0.0003):
    d = B1.etf("TLT")
    c, idx = d.AClose.to_numpy(), d.index
    dom, dfe = month_pos(idx)
    r = pd.Series(c).pct_change().fillna(0.0).to_numpy()
    w = np.zeros(len(c))
    rets = []
    for i in range(len(c) - 1):
        if mode in ("long", "both") and dfe[i] == 4:
            j = i + 3 if i + 3 < len(c) else len(c) - 1
            w[i + 1:j + 1] = 1.0
            rets.append(c[j] * (1 - cost) / (c[i] * (1 + cost)) - 1)
        if mode in ("short", "both") and dfe[i] == 1:
            j = i + 1
            while j < len(c) - 1 and dom[j] != 7:
                j += 1
            w[i + 1:j + 1] = -1.0
            rets.append(-(c[j] / c[i] - 1) - 2 * cost)
    daily = pd.Series(w * r, index=idx) - pd.Series(np.r_[0, np.abs(np.diff(w))] * cost, index=idx)
    return rets, (w != 0).mean(), daily, pd.Series(r, index=idx)


# ------------------------------------------------------------------ 3 pairs trading (walk-forward)
def eg_t(y, x):
    X = np.c_[np.ones(len(x)), x]
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    de, el = np.diff(e), e[:-1]
    g = (el @ de) / (el @ el)
    res = de - g * el
    se = np.sqrt((res @ res) / (len(de) - 1) / (el @ el))
    return g / se


def pairs_test(start="2006-01-01", cost=0.0005):
    P = pd.read_pickle(ROOT / "data/sp500/prices.pkl", compression="gzip")["Close"].astype(float)
    idx = P.index
    dates = pd.date_range(start, idx[-1], freq="6MS")
    trades = []
    for d0 in dates:
        k0 = idx.searchsorted(d0)
        if k0 >= len(idx) - 40:
            break
        win = P.iloc[max(0, k0 - 504):k0].dropna(axis=1)
        if win.shape[1] < 50:
            continue
        cm = np.corrcoef(win.to_numpy().T)
        iu = np.argwhere(np.triu(cm, 1) > 0.98)
        cand = []
        for a, b in iu[:4000]:
            t_ = eg_t(win.iloc[:, b].to_numpy(), win.iloc[:, a].to_numpy())
            if t_ < -3.9:
                cand.append((t_, win.columns[a], win.columns[b]))
        cand.sort()
        k1 = idx.searchsorted(d0 + pd.DateOffset(months=6))
        seg = P.iloc[k0 - 60:min(k1, len(idx))]
        for _, s1, s2 in cand[:5]:
            x, y = seg[s1].to_numpy(), seg[s2].to_numpy()
            if np.isnan(x).any() or np.isnan(y).any():
                continue
            xs, ys = pd.Series(x), pd.Series(y)
            cov = xs.rolling(30).cov(ys)
            beta = (cov / xs.rolling(30).var()).to_numpy()
            alpha = (ys.rolling(30).mean() - beta * xs.rolling(30).mean()).to_numpy()
            spr = y - (alpha + beta * x)
            sps = pd.Series(spr)
            z = ((sps - sps.rolling(30).mean()) / sps.rolling(30).std()).to_numpy()
            pos, ent, bt = 0, 0, 0.0
            for i in range(60, len(seg) - 1):
                if pos == 0 and abs(z[i]) > 1.5 and np.isfinite(beta[i]):
                    pos, ent, bt = (1 if z[i] < -1.5 else -1), i + 1, beta[i]
                    continue
                if pos and (abs(z[i]) < 0.5 or abs(z[i]) > 3 or i + 1 - ent >= 30 or i == len(seg) - 2):
                    j = i + 1
                    pnl = pos * (1000 * (y[j] / y[ent] - 1) - bt * 1000 * (x[j] / x[ent] - 1))
                    gross = 1000 * (1 + abs(bt))
                    trades.append({"date": seg.index[ent], "ret": pnl / gross - 2 * cost, "pair": f"{s1}/{s2}"})
                    pos = 0
    return pd.DataFrame(trades)


# ------------------------------------------------------------------ 4 TTM squeeze momentum cross
def linreg_val(x, n):
    w = np.arange(n, dtype=float)
    out = np.full(len(x), np.nan)
    wm = w.mean()
    den = ((w - wm) ** 2).sum()
    s = pd.Series(x)
    for_slope = s.rolling(n).apply(lambda a: ((w - wm) * (a - a.mean())).sum() / den, raw=True).to_numpy()
    mean = s.rolling(n).mean().to_numpy()
    out = mean + for_slope * (n - 1 - wm)
    return out


def ttm(B):
    h, l, c, a = B["h"], B["l"], B["c"], B["atr"]
    hh = pd.Series(h).rolling(20).max().to_numpy()
    ll = pd.Series(l).rolling(20).min().to_numpy()
    mom = linreg_val(c - ((hh + ll) / 2 + L.sma(c, 20)) / 2, 20)
    e200 = B["ema200"]
    sig = []
    for i in range(220, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        if mom[i] > 0 and mom[i - 1] <= 0 and c[i] > e200[i]:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - 2 * x), [(2.0, 1.0)], {"in_R": True}))
        elif mom[i] < 0 and mom[i - 1] >= 0 and c[i] < e200[i]:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + 2 * x), [(2.0, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 5 gap fade
def gap_fade(B):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    day = t.normalize().to_numpy()
    rows = []
    last_close = np.nan
    for i in range(1, n - 2):
        if mins[i] == 955:
            last_close = c[i]
        if mins[i] != 570 or not np.isfinite(last_close):
            continue
        g = o[i] / last_close - 1
        pc = last_close
        last_close = np.nan
        if not (0.0005 <= abs(g) <= 0.003):
            continue
        filled = (l[i] <= pc) if g > 0 else (h[i] + sp[i] >= pc)
        if filled or mins[i + 1] != 575:
            continue
        d = -1 if g > 0 else 1
        k = i + 1
        fp = o[k] + (sp[k] if d > 0 else 0.0)
        dist = abs(fp - pc)
        if (pc - fp) * d <= 0:
            continue
        st = fp - d * dist
        end = k
        while end + 1 < n and day[end + 1] == day[k] and mins[end + 1] < 630:
            end += 1
        R, ex = L.walk_custom(B, k, d, fp, st, None, [(pc, 1.0)], False, end)
        if np.isfinite(R):
            rows.append({"ny": pd.Timestamp(B["t"][k]), "dir": d, "R": R, "coin": L.coin_matched(B, k, ex, dist)})
    return rows


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 12 - results (plan: results/yt_hunt/batch12_PLAN.md)\n")
    say("== 1 NR7 + close above yesterday's high, 3 ATR stop, exit after 21 bars (SoloQuantTrader)")
    B1.summarize("jru82ZF1BKo_us100", run_hold(["US100Cash"], "d1", nr7, 21), "US100 D1 longs (video)")
    B1.summarize("jru82ZF1BKo", run_hold(MK, "d1", nr7, 21), "11 markets D1 longs")
    B1.summarize("jru82ZF1BKo_ls", run_hold(MK, "d1", lambda B: nr7(B, True), 21), "11 markets D1 long + short")

    say("\n== 2 Turn of the month: last trading day + first 3 days (Models And Money)")
    for t in ("SPY", "QQQ"):
        for fd, lab in ((False, "4-day window"), (True, "last day -> first day")):
            rets, inm, daily, bh = tom(t, fd)
            trade_line(f"OX2w8nGU1V4_{t}_{int(fd)}", f"{t} {lab}", rets, inm)
            curve_line(f"OX2w8nGU1V4_{t}_{int(fd)}", lab, daily, bh)

    say("\n== 3 Pairs trading, walk-forward selection every 6 months, S&P 500 members (Algovibes)")
    pt = pairs_test()
    if len(pt):
        trade_line("qOsjfj5z_58", "top-5 cointegrated pairs 2006-2026 (return on gross, 5 bp/leg/side)", pt.ret.to_numpy())

    say("\n== 4 TTM Squeeze momentum crosses zero with the EMA200 trend, 2 ATR stop, 2R (Trade Pro)")
    for tf in ("h1", "h4"):
        B1.summarize(f"Gr1UfCgn9DA_{tf}", B6.run(MK, tf, ttm), f"11 markets {tf.upper()}")

    say("\n== 5 Gap fade 0.05-0.3%, enter at the 2nd 5-min bar, target yesterday's close, out by 10:30 (KNOWN ISSUE)")
    rows = []
    for m in ("US500Cash", "US100Cash"):
        B = R23.load(m, "m5")
        for r in gap_fade(B):
            r.update(market=m, tf="M5")
            rows.append(r)
    B1.summarize("S08cufT-FgQ", rows, "US500 + US100 M5")

    say("\n== 6 Turnaround Tuesday: Monday down -> buy the close, sell on strength or after 5 days (Quantified Strategies)")
    for t in ("SPY", "QQQ"):
        rets, inm, daily, bh = tuesday(t)
        trade_line(f"HClGJJgzv4U_{t}", t, rets, inm)
        curve_line(f"HClGJJgzv4U_{t}", t, daily, bh)

    say("\n== 7 TLT end-of-month: long the last 4 days, short into day 7 of the new month (Quantified Strategies)")
    for mode in ("long", "short", "both"):
        rets, inm, daily, bh = tlt_eom(mode)
        trade_line(f"pgZaqAC7_ks_{mode}", f"TLT {mode}", rets, inm)
        curve_line(f"pgZaqAC7_ks_{mode}", mode, daily, bh)
    (OUT / "batch12_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch12_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
