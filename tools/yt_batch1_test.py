"""YouTube hunt batch 1 (2026-11-26). Plan: results/yt_hunt/batch1_PLAN.md (written before testing).

  python tools/yt_batch1_test.py      -> results/yt_hunt/batch1_results.txt + batch1_results.json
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
from tools.session_study import session   # noqa: E402

OUT = ROOT / "results/yt_hunt"
LINES: list[str] = []
RES: dict = {}
FX = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


def tstat(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return len(x), (x.mean() if len(x) else np.nan), np.nan
    return len(x), x.mean(), x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))


def summarize(key, rows, label):
    """rows: dicts with ny, R, R_usual?, coin, market. Prints and stores the standard line."""
    df = pd.DataFrame(rows)
    if df.empty:
        say(f"   {label}: no trades")
        RES[key] = {"trades": 0}
        return
    n, mu, t = tstat(df.R)
    mp = df.groupby("market").R.mean()
    s = df.sort_values("ny").R.to_numpy()
    h1, h2 = s[:len(s) // 2].mean(), s[len(s) // 2:].mean()
    coin = df.coin.mean() if "coin" in df else np.nan
    ok = (t >= 3 and mu > coin + 0.02 and (mp > 0).mean() > 0.5 and h1 > 0 and h2 > 0)
    sess = ""
    if "tf" in df and (df.tf != "D1").any():
        x = df[(df.ny >= "2016-01-01")].copy()
        x["s"] = session(x.ny.dt.hour)
        g = x.groupby("s").R.mean()
        if len(g):
            sess = f"{g.idxmax()} ({g.max():+.3f})"
    say(f"   {label}: {n} trades, win {100 * (df.R > 0).mean():.0f}%, avg {mu:+.3f}R, t {t:+.1f}, markets + {int((mp > 0).sum())}/{len(mp)},"
        f" halves {h1:+.3f}/{h2:+.3f}, coin {coin:+.3f}{' | best session ' + sess if sess else ''} -> {'PASS' if ok else 'fail'}")
    RES[key] = {"trades": int(n), "avgR": round(float(mu), 3), "t": round(float(t), 2) if np.isfinite(t) else None,
                "win": round(100 * float((df.R > 0).mean()), 1), "mkts": f"{int((mp > 0).sum())}/{len(mp)}",
                "best_session": sess, "pass": bool(ok)}


def etf(t):
    d = pd.read_csv(ROOT / f"data/etf/{t.lower()}_d1.csv", parse_dates=["Date"]).set_index("Date")
    f = d["Adj Close"] / d["Close"]                     # dividend adjustment factor
    for c in ("Open", "High", "Low"):
        d["A" + c] = d[c] * f
    d["AClose"] = d["Adj Close"]
    return d


def stats_equity(eq: pd.Series):
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    cagr = (eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1
    dd = (eq / eq.cummax() - 1).min()
    r = eq.resample("ME").last().pct_change().dropna()
    sharpe = r.mean() / r.std() * np.sqrt(12) if r.std() > 0 else np.nan
    return cagr * 100, dd * 100, sharpe


# ------------------------------------------------------------------ 1 Williams %R pullback
def wr_pullback(B):
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    hh = pd.Series(h).rolling(14).max().to_numpy()
    ll = pd.Series(l).rolling(14).min().to_numpy()
    wr = (hh - c) / np.where(hh > ll, hh - ll, np.nan) * -100
    s100 = L.sma(c, 100)
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    sig = []
    for i in range(110, n - 1):
        if wr[i - 1] < -90 <= wr[i] and c[i] > s100[i] and np.isfinite(atr[i]):
            sig.append((i, 1, (lambda fp, a=atr[i]: fp - 2 * a), [], {}))
    return sig


# ------------------------------------------------------------------ 2 QS deep pullback
def qs_pullback_sig(c, h):
    ret = np.r_[np.nan, c[1:] / c[:-1] - 1]
    low15 = pd.Series(c).rolling(15).min().to_numpy()
    r10 = pd.Series(ret).rolling(10).min().to_numpy()
    s200 = pd.Series(c).rolling(200).mean().to_numpy()
    return (c <= low15) & (ret <= r10) & (c > s200)


# ------------------------------------------------------------------ 9 z-score
def zsig(c):
    m = pd.Series(c).rolling(5).mean()
    s = pd.Series(c).rolling(5).std(ddof=0)
    return ((pd.Series(c) - m) / s).to_numpy()


def etf_long_trades(d, entry_mask, exit_mask, at_close_entry=False, cost=0.0005):
    """Long-only, one position: entry at the signal close (or next open), exit at the close (QS) or next open."""
    o, c = d.AOpen.to_numpy(), d.AClose.to_numpy()
    idx = d.index
    trades, i, n = [], 0, len(c)
    while i < n - 1:
        if entry_mask[i]:
            ei, ep = (i, c[i]) if at_close_entry else (i + 1, o[i + 1])
            j = ei + 1 if at_close_entry else ei
            while j < n - 1 and not exit_mask[j]:
                j += 1
            xp = c[j] if at_close_entry else (o[j + 1] if j + 1 < n else c[j])
            trades.append((idx[ei], (xp * (1 - cost)) / (ep * (1 + cost)) - 1, j - ei))
            i = j + 1
            continue
        i += 1
    return pd.DataFrame(trades, columns=["date", "ret", "bars"])


def report_etf_trades(key, label, tr, bh_years):
    if tr.empty:
        say(f"   {label}: no trades")
        return
    gains, losses = tr.ret[tr.ret > 0].sum(), -tr.ret[tr.ret < 0].sum()
    eq = (1 + tr.ret).prod()
    cagr = (eq ** (1 / bh_years) - 1) * 100
    say(f"   {label}: {len(tr)} trades, win {100 * (tr.ret > 0).mean():.0f}%, avg {100 * tr.ret.mean():+.2f}% per trade,"
        f" profit factor {gains / losses if losses > 0 else np.inf:.2f}, CAGR {cagr:.1f}% (in market {tr.bars.sum() / (bh_years * 252) * 100:.0f}%)")
    RES[key] = {"trades": len(tr), "win": round(100 * float((tr.ret > 0).mean()), 1),
                "avg_pct": round(100 * float(tr.ret.mean()), 2), "pf": round(float(gains / losses), 2) if losses > 0 else None,
                "cagr": round(cagr, 2)}


def main():
    say("HUNT BATCH 1 - results (plan: results/yt_hunt/batch1_PLAN.md)\n")
    # 1 Williams %R ---------------------------------------------------------
    say("== 1 Williams %R(14) pullback above SMA100, 2 ATR stop, 21-bar exit (SoloQuantTrader)")
    rows = []
    for m in E.MARKETS:
        B = R23.load(m, "d1")
        for r in L.run_market(B, wr_pullback(B), None, max_hold=20):
            r.update(market=m, tf="D1")
            rows.append(r)
    summarize("4FVSFume6TE", rows, "11 markets, daily")
    us100 = [r for r in rows if r["market"] == "US100Cash"]
    if us100:
        n, mu, t = tstat([r["R"] for r in us100])
        say(f"      Nasdaq (US100) alone, the video's market: {n} trades, avg {mu:+.3f}R, t {t:+.1f}")
    # 2 QS pullback ----------------------------------------------------------
    say("\n== 2 QS deep pullback: 15-day closing low + worst 1-day return of 10 days + above SMA200 (Quantified Strategies)")
    d = etf("SPY")
    c, h = d.AClose.to_numpy(), d.AHigh.to_numpy()
    yrs = (d.index[-1] - d.index[200]).days / 365.25
    ent = qs_pullback_sig(c, h)
    ext = c > np.r_[np.inf, h[:-1]]
    report_etf_trades("eV8YhMUpk3Q", "SPY 1993-2026, in at the close, out at the close (as in the video)",
                      etf_long_trades(d, ent, ext, at_close_entry=True), yrs)
    rows = []
    for m in E.MARKETS:
        B = R23.load(m, "d1")
        cc, hh = B["c"], B["h"]
        e = qs_pullback_sig(cc, hh)
        sig = [(i, 1, (lambda fp, a=B["atr"][i]: fp - 3 * a), [], {}) for i in range(210, B["n"] - 1) if e[i] and np.isfinite(B["atr"][i])]
        exs = cc > np.r_[np.inf, hh[:-1]]
        for r in L.run_market(B, sig, (lambda dd: exs)):
            r.update(market=m, tf="D1")
            rows.append(r)
    summarize("eV8YhMUpk3Q_xm", rows, "11 XM markets, next open, 3 ATR disaster stop")
    # 4 London breakout -----------------------------------------------------
    say("\n== 4 London breakout: 6 H1 bars before 03:00 NY, stop-order break, stop other side, 2R, flat 11:00 NY (VantedgeTrading)")
    rows = []
    for m in FX + ["GOLD"]:
        B = E.load(m, "h1")
        t = pd.DatetimeIndex(B["t"])
        keep = t >= "2016-01-01"
        hr = t.hour
        atr100 = pd.Series(L.true_range(B)).rolling(100).mean().to_numpy()
        day = t.normalize()
        for dd in pd.unique(day[keep]):
            dd = pd.Timestamp(dd)
            # range: bars 21:00 (previous day) to 02:59
            m_rng = ((day == dd - pd.Timedelta(days=1)) & (hr >= 21)) | ((day == dd) & (hr < 3))
            ri = np.flatnonzero(m_rng)
            ti = np.flatnonzero((day == dd) & (hr >= 3) & (hr < 11))
            xi = np.flatnonzero((day == dd) & (hr == 11))
            if len(ri) < 5 or len(ti) < 4 or not len(xi):
                continue
            top, bot = B["h"][ri].max(), B["l"][ri].min()
            a = atr100[ri[-1]]
            if not np.isfinite(a) or top - bot > 2 * a or top <= bot:
                continue
            for k in ti:
                sp = B["sp"][k]
                up = B["h"][k] + sp >= top
                dn = B["l"][k] <= bot
                if up and dn:
                    break                                       # both sides in one hour: skip the day
                if up or dn:
                    dr = 1 if up else -1
                    if dr > 0:
                        fp = max(top, B["o"][k] + sp)
                        stop, tgt = bot, fp + 2 * (fp - bot)
                    else:
                        fp = min(bot, B["o"][k])
                        stop, tgt = top + sp, fp - 2 * (top + sp - fp)
                    R, ex = E.trade_R(B, k, int(xi[0]), dr, fp, stop, tgt)
                    rows.append({"ny": t[k], "R": R, "coin": np.nan, "market": m, "tf": "H1"})
                    break
    summarize("JV8OATzSU_I", rows, "7 FX majors + GOLD, H1 2016-2026")
    df = pd.DataFrame(rows)
    say("      by market: " + ", ".join(f"{k} {v:+.3f}" for k, v in df.groupby("market").R.mean().items()))
    # 5 Monday dip -----------------------------------------------------------
    say("\n== 5 Monday dip: Monday 4h close above previous close while below EMA50, +1% target, out Friday (Backtest Everything)")
    for stop_pct, lab in ((None, "no stop (as video)"), (0.02, "2% stop (video variant)")):
        res = []
        for m in ["US500Cash", "US100Cash", "GOLD", "BTCUSD"] + FX:
            B = E.load(m, "h4")
            t = pd.DatetimeIndex(B["t"])
            c, o, hgh, low = B["c"], B["o"], B["h"], B["l"]
            e50 = L.ema(c, 50)
            wk = t.isocalendar().week.to_numpy()
            i = 60
            while i < B["n"] - 2:
                if t[i].weekday() == 0 and c[i] > c[i - 1] and c[i] < e50[i]:
                    fi = i + 1
                    ent = o[fi] + B["sp"][fi]
                    tgt = ent * 1.01
                    stop = ent * (1 - stop_pct) if stop_pct else -np.inf
                    j, px = fi, None
                    while j < B["n"]:
                        if t[j].weekday() > 4 or (wk[j] != wk[fi]):
                            j -= 1
                            px = c[j]
                            break
                        if stop_pct and low[j] <= stop:
                            px = min(stop, o[j]) if j > fi else stop
                            break
                        if j > fi and hgh[j] >= tgt:
                            px = tgt
                            break
                        j += 1
                    if px is None:
                        j, px = B["n"] - 1, c[-1]
                    res.append({"ny": t[fi], "market": m, "ret": px / ent - 1})
                    i = j + 1
                    continue
                i += 1
        df = pd.DataFrame(res)
        n_, mu, tt = tstat(df.ret)
        mp = df.groupby("market").ret.mean()
        say(f"   {lab}: {n_} trades, win {100 * (df.ret > 0).mean():.0f}%, avg {100 * mu:+.2f}% per trade, t {tt:+.1f}, "
            f"markets + {int((mp > 0).sum())}/{len(mp)} | S&P {100 * mp.get('US500Cash', np.nan):+.2f}%, Nasdaq {100 * mp.get('US100Cash', np.nan):+.2f}%")
        RES[f"Kusoick5r0s_{'stop' if stop_pct else 'nostop'}"] = {"trades": int(n_), "win": round(100 * float((df.ret > 0).mean()), 1),
                                                                   "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2), "mkts": f"{int((mp > 0).sum())}/{len(mp)}"}
    # 6 Sell in May ----------------------------------------------------------
    say("\n== 6 Sell in May: SPY only Nov-Apr, 5 bp per order (Quantified Money)")
    d = etf("SPY")
    px = d.AClose
    m_end = px.resample("ME").last()
    eq_bh = px / px.iloc[0]
    inv = pd.Series(0.0, index=px.index)
    month = px.index.month
    inv[(month >= 11) | (month <= 4)] = 1.0
    pos = inv.shift(1).fillna(0)                          # held from the day after the decision close
    r = px.pct_change().fillna(0)
    trades = (pos.diff().abs() > 0)
    eq_s = (1 + r * pos - trades * 0.0005).cumprod()
    a, b = stats_equity(eq_bh), stats_equity(eq_s)
    say(f"   buy and hold: CAGR {a[0]:.1f}%, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f}")
    say(f"   Nov-Apr only: CAGR {b[0]:.1f}%, worst drop {b[1]:.0f}%, Sharpe {b[2]:.2f}  (video: 8.0% vs 10.7%, -36% vs -55%, 0.65 vs 0.64)")
    RES["dMOwMyfYIdA"] = {"cagr": round(b[0], 2), "dd": round(b[1], 1), "sharpe": round(b[2], 2),
                          "bh_cagr": round(a[0], 2), "bh_dd": round(a[1], 1), "bh_sharpe": round(a[2], 2)}
    # 7 VWAP scalp -------------------------------------------------------------
    say("\n== 7 9 AM VWAP +-1 SD + gap close-through scalp on the Nasdaq, 25-pt stop, 100-pt target (Garland Trader)")
    for tf, rs in (("M1", None), ("M5", "5min")):
        B = E.load("US100Cash", "m1", rs) if tf == "M1" else R23.load("US100Cash", "m5")
        if B is None:
            continue
        t = pd.DatetimeIndex(B["t"])
        v = pd.read_csv(ROOT / "data/us100cash_m1.csv").tick_volume.to_numpy(float) if False else None
        o, h, l, c, n = B["o"], B["h"], B["l"], B["c"], B["n"]
        vol = np.ones(n)
        tp = (h + l + c) / 3
        mins = t.hour * 60 + t.minute
        day = t.normalize()
        rows, i = [], 0
        trades_today, cur_day, busy = 0, None, -1
        vw = np.full(n, np.nan)
        sd = np.full(n, np.nan)
        pv = pvv = vv = 0.0
        for k in range(n):
            if day[k] != cur_day:
                cur_day, trades_today = day[k], 0
                pv = pvv = vv = 0.0
            if mins[k] >= 570:
                pv += tp[k] * vol[k]
                vv += vol[k]
                pvv += tp[k] ** 2 * vol[k]
                vw[k] = pv / vv
                sd[k] = np.sqrt(max(pvv / vv - vw[k] ** 2, 0))
        cur_day = None
        armed = {1: False, -1: False}
        gap = {1: None, -1: None}
        for k in range(2, n - 1):
            if day[k] != cur_day:
                cur_day, trades_today = day[k], 0
                armed = {1: False, -1: False}
                gap = {1: None, -1: None}
            if not (570 <= mins[k] < 720) or not np.isfinite(vw[k]) or sd[k] <= 0:
                continue
            if c[k] < vw[k] - sd[k]:
                armed[1] = True
            if c[k] > vw[k] + sd[k]:
                armed[-1] = True
            if h[k] < l[k - 2]:
                gap[1] = l[k - 2]                         # bearish gap top (a close above it flips it)
            if l[k] > h[k - 2]:
                gap[-1] = h[k - 2]
            if k <= busy or trades_today >= 3:
                continue
            for d_ in (1, -1):
                g = gap[d_]
                if armed[d_] and g is not None and (c[k] - g) * d_ > 0:
                    fi = k + 1
                    ent = o[fi] + (B["sp"][fi] if d_ > 0 else 0)
                    endk = k
                    while endk + 1 < n and day[endk + 1] == day[k] and mins[endk + 1] < 960:
                        endk += 1
                    R, ex = E.trade_R(B, fi, endk, d_, ent, ent - d_ * 25, ent + d_ * 100)
                    rows.append({"ny": t[fi], "R": R, "coin": np.nan, "market": "US100Cash", "tf": tf})
                    busy, trades_today = ex, trades_today + 1
                    armed[d_], gap[d_] = False, None
                    break
        summarize(f"9KMY1v9nA7M_{tf}", rows, f"US100 {tf} ({t[0]:%Y-%m} -> {t[-1]:%Y-%m})")
    # 8 3-candle momentum -----------------------------------------------------
    say("\n== 8 3 bullish 8h candles + rising EMA200, exit on RVGI(10) < 0 (Quant Tactics), BTC and ETH")
    rows = []
    for m in ("BTCUSD", "ETHUSD"):
        B = E.load(m, "h1", "8h")
        o, h, l, c, n = B["o"], B["h"], B["l"], B["c"], B["n"]
        e200 = L.ema(c, 200)
        co, hl = c - o, h - l
        num = pd.Series((co + 2 * np.r_[0, co[:-1]] + 2 * np.r_[0, 0, co[:-2]] + np.r_[0, 0, 0, co[:-3]]) / 6).rolling(10).mean()
        den = pd.Series((hl + 2 * np.r_[0, hl[:-1]] + 2 * np.r_[0, 0, hl[:-2]] + np.r_[0, 0, 0, hl[:-3]]) / 6).rolling(10).mean()
        rvgi = (num / den.replace(0, np.nan)).to_numpy()
        exs = (rvgi < 0) & (np.r_[np.nan, rvgi[:-1]] >= 0)
        sig = [(i, 1, (lambda fp: fp * 0.5), [], {}) for i in range(210, n - 1)
               if (co[i - 2:i + 1] > 0).all() and c[i] > e200[i] and e200[i] > e200[i - 1]]
        for r in L.run_market(B, sig, (lambda dd, exs=exs: exs)):
            r.update(market=m, tf="H8")
            rows.append(r)
    df = pd.DataFrame(rows)
    pct = df.R * 0.5                                     # risk unit = 50% of entry -> % return = R x 50%
    gains, losses = pct[pct > 0].sum(), -pct[pct < 0].sum()
    say(f"   {len(df)} trades, win {100 * (pct > 0).mean():.0f}%, avg {100 * pct.mean():+.2f}% per trade, profit factor {gains / losses:.2f}"
        f" (video: 39% wins, PF 1.58) | by market: " + ", ".join(f"{k} {100 * v:+.2f}%" for k, v in (df.R * 0.5).groupby(df.market).mean().items()))
    n_, mu, tt = tstat(pct)
    RES["2WSUCP-m6wA"] = {"trades": int(n_), "win": round(100 * float((pct > 0).mean()), 1), "avg_pct": round(100 * float(mu), 2),
                          "pf": round(float(gains / losses), 2), "t": round(float(tt), 2)}
    # buy-and-hold comparison over the same span
    for m in ("BTCUSD", "ETHUSD"):
        B = E.load(m, "h1", "8h")
        x = df[df.market == m]
        if len(x):
            eqs = float((1 + x.sort_values("ny").R * 0.5).prod())
            i0 = int(np.searchsorted(B["t"], np.datetime64(x.ny.min())))
            bh = B["c"][-1] / B["o"][i0]
            say(f"   {m}: strategy x{eqs:.1f} (full stake each trade) vs buy-and-hold x{bh:.1f} since {x.ny.min():%Y-%m}")
    # 9 z-score -----------------------------------------------------------------
    say("\n== 9 SPY z-score(5) < -1 dip buy, exit when z >= 0 (Algovibes) - duplicate family check")
    d = etf("SPY")
    z = zsig(d.AClose.to_numpy())
    yrs = (d.index[-1] - d.index[5]).days / 365.25
    report_etf_trades("7G8HOUttqIw", "SPY 1993-2026, next open in, next open out", etf_long_trades(d, z < -1, z >= 0), yrs)
    # 10 3-fund portfolio -------------------------------------------------------
    say("\n== 10 3-fund portfolio 50 VTI / 30 BND / 20 VXUS, rebalanced each January (Awalyt)")
    P = pd.concat({t: etf(t).AClose for t in ("VTI", "BND", "VXUS", "SPY")}, axis=1).dropna()
    rets = P.pct_change().dropna()
    w0 = np.array([0.5, 0.3, 0.2])
    val, hold = 1.0, w0.copy()
    vals = []
    last_year = None
    for dt_, rr in rets[["VTI", "BND", "VXUS"]].iterrows():
        if last_year is not None and dt_.year != last_year:
            hold = w0 * hold.sum()                       # rebalance on the first trading day of the year
        hold = hold * (1 + rr.to_numpy())
        last_year = dt_.year
        vals.append(hold.sum())
    eq_p = pd.Series(vals, index=rets.index)
    eq_spy = (1 + rets.SPY).cumprod()
    a, b = stats_equity(eq_spy), stats_equity(eq_p)
    say(f"   {rets.index[0]:%Y-%m} -> {rets.index[-1]:%Y-%m}: 3-fund CAGR {b[0]:.1f}%, worst drop {b[1]:.0f}%, Sharpe {b[2]:.2f} | "
        f"SPY CAGR {a[0]:.1f}%, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f}  (video: ~9% CAGR, -24% drop)")
    RES["XGD4AULgeTU"] = {"cagr": round(b[0], 2), "dd": round(b[1], 1), "sharpe": round(b[2], 2),
                          "bh_cagr": round(a[0], 2), "bh_dd": round(a[1], 1), "bh_sharpe": round(a[2], 2)}
    (OUT / "batch1_results.txt").write_text("\n".join(LINES), encoding="utf-8")
    (OUT / "batch1_results.json").write_text(json.dumps(RES, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
