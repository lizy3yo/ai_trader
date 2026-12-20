"""YouTube hunt batch 2 (2026-11-26). Plan: results/yt_hunt/batch2_PLAN.md (written before testing).

  python tools/yt_batch2_test.py     -> results/yt_hunt/batch2_results.txt + batch2_results.json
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
import tools.yt_batch1_test as B1         # noqa: E402  (say, summarize, etf, stats_equity, tstat, RES, LINES)

OUT = ROOT / "results/yt_hunt"
FX = B1.FX
say, tstat = B1.say, B1.tstat


def inv_line(key, label, eq, bh):
    a, b = B1.stats_equity(bh), B1.stats_equity(eq)
    ok = b[2] > a[2] and b[1] > a[1] and b[0] >= a[0] - 1.0
    say(f"   {label}: CAGR {b[0]:.1f}%, worst drop {b[1]:.0f}%, Sharpe {b[2]:.2f} | SPY {a[0]:.1f}%, {a[1]:.0f}%, {a[2]:.2f} -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"cagr": round(b[0], 2), "dd": round(b[1], 1), "sharpe": round(b[2], 2), "bh_cagr": round(a[0], 2),
                   "bh_dd": round(a[1], 1), "bh_sharpe": round(a[2], 2), "pass": bool(ok)}


def adj(t):
    return B1.etf(t).AClose


def psar(h, l, af0=0.02, step=0.02, amax=0.2):
    n = len(h)
    out, trend = np.full(n, np.nan), np.zeros(n, int)
    up, sar, ep, af = True, l[0], h[0], af0
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar:
                up, sar, ep, af = False, ep, l[i], af0
            elif h[i] > ep:
                ep, af = h[i], min(af + step, amax)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar:
                up, sar, ep, af = True, ep, h[i], af0
            elif l[i] < ep:
                ep, af = l[i], min(af + step, amax)
        out[i], trend[i] = sar, 1 if up else -1
    return out, trend


def portfolio(weights: dict, start=None):
    P = pd.concat({t: adj(t) for t in weights}, axis=1).dropna()
    if start:
        P = P[P.index >= start]
    r = P.pct_change().dropna()
    w0 = np.array([weights[t] for t in P.columns])
    hold, vals, last = w0.copy(), [], None
    for d, rr in r.iterrows():
        if last is not None and d.year != last:
            hold = w0 * hold.sum()
        hold = hold * (1 + rr.to_numpy())
        last = d.year
        vals.append(hold.sum())
    return pd.Series(vals, index=r.index)


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 2 - results (plan: results/yt_hunt/batch2_PLAN.md)\n")
    # 1 52-week high on stocks ---------------------------------------------------
    say("== 1 52-week high: buy a 250-day closing high, sell when RSI(2) > 99 or after 75 days (Quantified Strategies)")
    rng = np.random.default_rng(5)
    res, rnd = [], []
    files = sorted((ROOT / "data/stocks").glob("*_d1.csv"))
    for f in files:
        d = pd.read_csv(f, parse_dates=["time"])
        if len(d) < 400:
            continue
        o, c = d.open.to_numpy(float), d.close.to_numpy(float)
        hi = pd.Series(c).rolling(250).max().to_numpy()
        r2 = R23.rsi(c, 2)
        i, n = 251, len(c)
        while i < n - 2:
            if c[i] >= hi[i]:
                fi = i + 1
                j = fi
                while j < n - 1 and j - fi < 75 and not (r2[j] > 99):
                    j += 1
                xp = o[j + 1] if j + 1 < n else c[j]
                ent = o[fi] * 1.001
                res.append((d.time[fi], f.stem, xp * 0.999 / ent - 1, j + 1 - fi))
                k = int(rng.integers(251, n - (j + 1 - fi) - 2))
                rnd.append(o[k + (j + 1 - fi)] * 0.999 / (o[k] * 1.001) - 1)
                i = j + 1
                continue
            i += 1
    df = pd.DataFrame(res, columns=["date", "stock", "ret", "bars"])
    n_, mu, tt = tstat(df.ret)
    by = df.groupby("stock").ret.mean()
    h = df.sort_values("date").ret.to_numpy()
    say(f"   54 stocks: {n_} trades, win {100 * (df.ret > 0).mean():.0f}%, avg {100 * mu:+.2f}% per trade (t {tt:+.1f}), "
        f"stocks + {int((by > 0).sum())}/{len(by)}, halves {100 * h[:len(h) // 2].mean():+.2f}%/{100 * h[len(h) // 2:].mean():+.2f}% | "
        f"random entries with the same holds {100 * np.mean(rnd):+.2f}%")
    for t in ("SPY", "QQQ"):
        e = B1.etf(t)
        c, o = e.AClose.to_numpy(), e.AOpen.to_numpy()
        hi = pd.Series(c).rolling(250).max().to_numpy()
        r2 = R23.rsi(c, 2)
        ex = r2 > 99
        ent = c >= hi
        tr = B1.etf_long_trades(e, ent, ex)
        tr = tr[tr.bars <= 400]
        yrs = (e.index[-1] - e.index[250]).days / 365.25
        B1.report_etf_trades(f"gH4QPEGD_0g_{t}", f"{t} (exit RSI2>99, no 75-day cap)", tr, yrs)
    B1.RES["gH4QPEGD_0g"] = {"trades": int(n_), "win": round(100 * float((df.ret > 0).mean()), 1), "avg_pct": round(100 * float(mu), 2),
                              "t": round(float(tt), 2), "mkts": f"{int((by > 0).sum())}/{len(by)}", "random_pct": round(100 * float(np.mean(rnd)), 2)}
    # 2 PSAR + EMA200 -----------------------------------------------------------
    say("\n== 2 Parabolic SAR flip below price + above EMA200, fixed % stop/target (The Trading Muse)")
    for sl, tp in ((0.13, 0.01), (0.09, 0.10)):
        rows = []
        for m, tf in [("BTCUSD", "m5"), ("BTCUSD", "m15"), ("BTCUSD", "h1")] + [(x, "h1") for x in E.MARKETS if x != "BTCUSD"]:
            B = R23.load(m, tf)
            if B is None:
                continue
            t = pd.DatetimeIndex(B["t"])
            s_, tr = psar(B["h"], B["l"])
            e200 = L.ema(B["c"], 200)
            sig = [(i, 1, (lambda fp, sl=sl: fp * (1 - sl)), [(lambda_fp := None, 1.0)][:0], {}) for i in []]
            sig = []
            for i in range(210, B["n"] - 1):
                if tr[i] == 1 and tr[i - 1] == -1 and B["c"][i] > e200[i] and t[i] >= pd.Timestamp("2016-01-01"):
                    sig.append((i, 1, (lambda fp, sl=sl: fp * (1 - sl)), [(tp / sl, 1.0)], {"in_R": True}))
            for r in L.run_market(B, sig, None):
                r.update(market=m, tf=tf.upper())
                rows.append(r)
        df = pd.DataFrame(rows)
        btc = df[df.market == "BTCUSD"]
        for tf_, g in btc.groupby("tf"):
            pct = g.R * sl
            say(f"   SL {sl:.0%} / TP {tp:.0%} BTC {tf_}: {len(g)} trades, win {100 * (g.R > 0).mean():.0f}%, avg {100 * pct.mean():+.2f}% per trade")
        oth = df[df.market != "BTCUSD"]
        B1.summarize(f"fQoxfGzRsSA_{int(sl * 100)}_{int(tp * 100)}", oth.to_dict("records"), f"SL {sl:.0%}/TP {tp:.0%} other 10 markets H1 (R)")
    # 3a turn of month ------------------------------------------------------------
    say("\n== 3 Quantified Strategies sampler: turn of the month, Fabian timing, Meb Faber momentum")
    px = adj("SPY")
    r = px.pct_change().fillna(0)
    dates = px.index
    mkey = dates.to_period("M")
    first = pd.Series(mkey).ne(pd.Series(mkey).shift()).to_numpy()
    pos1 = pd.Series(first.astype(float), index=dates)                  # return of the first trading day
    rank_in = pd.Series(1, index=dates).groupby(mkey).cumsum().to_numpy()
    rank_out = pd.Series(1, index=dates)[::-1].groupby(mkey[::-1]).cumsum()[::-1].to_numpy()
    pos2 = pd.Series(((rank_in <= 3) | (rank_out <= 4)).astype(float), index=dates)
    bh = (1 + r).cumprod()
    for lab, pos, key in (("first day of the month only", pos1, "a-D-qbFkOeQ_tom1"), ("last 5 + first 3 days", pos2, "a-D-qbFkOeQ_tom8")):
        sw = pos.diff().abs().fillna(0)
        eq = (1 + r * pos - sw * 0.0005).cumprod()
        inv_line(key, f"turn of month, {lab}", eq, bh)
    # 3b Fabian
    W = pd.concat({t: adj(t).resample("W-FRI").last() for t in ("SPY", "DIA", "XLU")}, axis=1).dropna()
    above = (W > W.rolling(39).mean()).astype(int).sum(axis=1)
    hold, st = [], 0
    for k in above.to_numpy():
        if k == 3:
            st = 1
        elif k <= 1:
            st = 0
        hold.append(st)
    hold = pd.Series(hold, index=W.index).shift(1).fillna(0)
    wr = W.SPY.pct_change().fillna(0)
    eq = (1 + wr * hold - hold.diff().abs().fillna(0) * 0.0005).cumprod()
    eq = eq[W.index >= W.index[40]]
    inv_line("a-D-qbFkOeQ_fabian", "Fabian timing (weekly, 1999-2026)", eq, (1 + wr[eq.index]).cumprod())
    # 3c Faber
    M = pd.concat({t: adj(t).resample("ME").last() for t in ("SPY", "TLT", "GLD")}, axis=1).dropna()
    act = (M.rolling(3).mean() > M.rolling(10).mean()).shift(1)
    mr = M.pct_change()
    w = act.div(act.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
    sw = w.diff().abs().sum(axis=1).fillna(0)
    port = (w * mr).sum(axis=1) - sw * 0.0005
    eq = (1 + port.iloc[11:]).cumprod()
    inv_line("a-D-qbFkOeQ_faber", "Meb Faber momentum SPY/TLT/GLD (monthly)", eq, (1 + mr.SPY.iloc[11:]).cumprod())
    # 4 portfolios ------------------------------------------------------------------
    say("\n== 4 Long-term portfolios, rebalanced yearly, common window 2007-06 -> 2026-11 (GeneZ Finance)")
    start = "2007-06-01"
    spy_eq = (1 + adj("SPY")[adj("SPY").index >= start].pct_change().dropna()).cumprod()
    P = {"60/40": {"VTI": .6, "IEF": .4}, "75/25 (Bogle age 25)": {"VTI": .75, "IEF": .25},
         "Buffett 90/10": {"SPY": .9, "SHY": .1},
         "All-Weather": {"VTI": .30, "TLT": .40, "IEF": .15, "GLD": .075, "DBC": .075},
         "Permanent": {"VTI": .25, "TLT": .25, "GLD": .25, "BIL": .25},
         "Golden Butterfly": {"SPY": .2, "IWM": .2, "TLT": .2, "SHY": .2, "GLD": .2}}
    for name, w in P.items():
        eq = portfolio(w, start)
        inv_line(f"FYCmh00SHGA_{name}", name, eq, spy_eq.reindex(eq.index).ffill())
    # 5 Oliver Velez 20 MA ------------------------------------------------------------
    say("\n== 5 Oliver Velez 20 MA pullback (Backtest The Hype rules), 15-minute, 1:1, 09:30-16:00 NY")
    rows = []
    for m in E.MARKETS:
        B = R23.load(m, "m15")
        t = pd.DatetimeIndex(B["t"])
        o, h, l, c, n = B["o"], B["h"], B["l"], B["c"], B["n"]
        s20, s200 = L.sma(c, 20), L.sma(c, 200)
        avgc = pd.Series(h - l).rolling(14).mean().to_numpy()
        mins = t.hour * 60 + t.minute
        day = t.normalize()
        busy, cnt, cur = -1, 0, None
        for i in range(210, n - 4):
            if day[i] != cur:
                cur, cnt = day[i], 0
            if not (570 <= mins[i] < 945) or i <= busy or cnt >= 2 or not np.isfinite(avgc[i]):
                continue
            slope = s20[i] - s20[i - 3]
            if abs(slope) <= 0.1 * avgc[i]:
                continue
            d = 1 if slope > 0 else -1
            if abs(s20[i] - s200[i]) > 1.5 * avgc[i] or abs(c[i] - s20[i]) > avgc[i]:
                continue
            if (c[i] - o[i]) * d >= 0:
                continue                                    # need a red (long) / green (short) candle
            lvl, stop = (h[i], l[i]) if d > 0 else (l[i], h[i])
            for k in range(i + 1, min(i + 4, n - 1)):
                if mins[k] >= 960:
                    break
                sp = B["sp"][k]
                hit = (h[k] + sp >= lvl) if d > 0 else (l[k] <= lvl)
                if hit:
                    fp = max(lvl, o[k] + sp) if d > 0 else min(lvl, o[k])
                    st = stop if d > 0 else stop + sp
                    risk = abs(fp - st)
                    if risk <= 0:
                        break
                    endk = k
                    while endk + 1 < n and day[endk + 1] == day[k] and mins[endk + 1] < 960:
                        endk += 1
                    R, ex = E.trade_R(B, k, endk, d, fp, st, fp + d * risk)
                    rows.append({"ny": t[k], "R": R, "coin": np.nan, "market": m, "tf": "M15"})
                    busy, cnt = ex, cnt + 1
                    break
    B1.summarize("wSF9XsznGak", rows, "11 markets M15 (2022-26)")
    df = pd.DataFrame(rows)
    g = df[df.market == "US100Cash"]
    n_, mu, tt = tstat(g.R)
    say(f"      Nasdaq alone (video market): {n_} trades, win {100 * (g.R > 0).mean():.0f}%, avg {mu:+.3f}R, t {tt:+.1f}"
        f" | by year: " + ", ".join(f"{y} {v:+.3f}" for y, v in g.groupby(g.ny.dt.year).R.mean().items()))
    B1.RES["wSF9XsznGak_nasdaq"] = {"trades": int(n_), "avgR": round(float(mu), 3), "t": round(float(tt), 2), "win": round(100 * float((g.R > 0).mean()), 1)}
    # 6 Asian range breakout ------------------------------------------------------------
    say("\n== 6 Asian range breakout: range 17:00-19:59 NY, break 20:00-02:59 NY, stop other side (Lach Quant)")
    for rr in (1.0, 3.0):
        rows = []
        for m in FX + ["GOLD"]:
            B = E.load(m, "h1")
            t = pd.DatetimeIndex(B["t"])
            hr, day = t.hour, t.normalize()
            for dd in pd.unique(day[t >= "2016-01-01"]):
                dd = pd.Timestamp(dd)
                ri = np.flatnonzero((day == dd) & (hr >= 17) & (hr < 20))
                ti = np.flatnonzero(((day == dd) & (hr >= 20)) | ((day == dd + pd.Timedelta(days=1)) & (hr < 3)))
                xi = np.flatnonzero((day == dd + pd.Timedelta(days=1)) & (hr == 3))
                if len(ri) < 2 or len(ti) < 3 or not len(xi):
                    continue
                top, bot = B["h"][ri].max(), B["l"][ri].min()
                if top <= bot:
                    continue
                for k in ti:
                    sp = B["sp"][k]
                    up, dn = B["h"][k] + sp >= top, B["l"][k] <= bot
                    if up and dn:
                        break
                    if up or dn:
                        d = 1 if up else -1
                        if d > 0:
                            fp = max(top, B["o"][k] + sp)
                            st = bot
                        else:
                            fp = min(bot, B["o"][k])
                            st = top + sp
                        risk = abs(fp - st)
                        R, ex = E.trade_R(B, k, int(xi[0]), d, fp, st, fp + d * rr * risk)
                        rows.append({"ny": t[k], "R": R, "coin": np.nan, "market": m, "tf": "H1"})
                        break
        B1.summarize(f"F8iJURzgOKg_{int(rr)}", rows, f"7 FX + GOLD, target {rr:.0f}R")
    (OUT / "batch2_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch2_results.json").write_text(json.dumps(B1.RES, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
