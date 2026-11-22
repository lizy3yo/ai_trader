"""ROUND 24 extra checks (2026-11-22): video claims that are about yearly returns vs buy-and-hold or about
stock screens, not per-trade R. Pre-registered in results/R24_PROTOCOL.md.

  MACD_GAME  "I Tested The MACD": daily MACD(12,26,9); long-only while the histogram is > 0, short-only while
             < 0; entered/exited at the next day's open; spread + swap charged. Compared with buy-and-hold of
             the same market (price only). Claims: S&P long-only < buy-and-hold, gold long-only > buy-and-hold,
             dollar short-only best.
  MACD_EXT   histogram / price; a reading in the top (bottom) 5% of all PAST readings -> average next-10-day
             return vs all days. Claims: S&P extremes bullish, gold no edge, dollar extremes continue.
  MACD_BEST  the video's optimised settings: daily 2/60/2 and weekly 30/57/27, long while histogram > 0, on the
             S&P 500; claim 9.41%/yr (daily) and 6.12%/yr (weekly) vs 5.78%/yr buy-and-hold (their 1928-2018
             sample). Our 2011-2026 data, split 2011-2018 and 2019-2026 (2019+ is after their sample).
  BUFFETT    "Warren Buffett How To Invest": keep buying an index fund monthly no matter what, vs a
             Buffett-style "wait in cash while the market is overvalued" proxy (price > 10% above its 200-day
             average; cash earns nothing) that invests the pile when the market is back below that line.
  FINVIZ     "Best Finviz Screener Settings": the technical parts of three presets on our 54 US stocks
             (daily, real volume): oversold bounce (price > $5, RSI14 < 30, up day, relative volume > 2),
             breakout (above SMA20/50/200, new 50-day high, average volume > 100k), moving-average bounce
             (above SMA20, below SMA50, average volume > 400k, relative volume > 1, volume > 2M). The video gives
             no exits -> usual exits (stop 1.5 ATR, target 2R). Cost 0.10% of price per side; random-entry twin.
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

OUT = ROOT / "results/video_r24"
LINES: list[str] = []


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


def cagr(eq_end, years):
    return (eq_end ** (1 / years) - 1) * 100 if eq_end > 0 and years > 0 else np.nan


def hold_returns(B, pos, i0=0, i1=None, costs=True):
    """pos[i] in {-1,0,1}: wanted position after bar i's close, traded at bar i+1's open.
    Returns (equity multiple, trades, years) with spread on each entry/exit and swap per night."""
    o, C = B["o"], B["C"]
    sp = B["sp"] if costs else np.zeros(B["n"])
    if not costs:
        C = dict(C, swl=0.0, sws=0.0)
    n = B["n"] if i1 is None else i1
    eq, cur, ent, trades, nights = 1.0, 0, 0.0, 0, 0
    for i in range(max(i0, 1), n):
        want = int(pos[i - 1])
        if want != cur:
            if cur != 0:                                       # close at this open
                px = o[i] + (sp[i] if cur < 0 else 0.0)
                sw = (C["swl"] if cur > 0 else C["sws"]) * (ent / C["swref"] if C["swref"] > 0 else 1) * nights
                eq *= 1 + ((px - ent) * cur + sw) / ent
            if want != 0:
                ent = o[i] + (sp[i] if want > 0 else 0.0)
                trades += 1
            cur, nights = want, 0
        if cur != 0 and i + 1 < n:
            nights += int(B["dayi"][i + 1] - B["dayi"][i])
    if cur != 0:
        px = B["c"][n - 1] + (sp[n - 1] if cur < 0 else 0.0)
        sw = (C["swl"] if cur > 0 else C["sws"]) * (ent / C["swref"] if C["swref"] > 0 else 1) * nights
        eq *= 1 + ((px - ent) * cur + sw) / ent
    yrs = (pd.Timestamp(B["t"][n - 1]) - pd.Timestamp(B["t"][max(i0, 0)])).days / 365.25
    return eq, trades, yrs


def macd_game():
    say("== MACD_GAME (daily MACD 12/26/9 histogram; long-only / short-only vs buy-and-hold, price only)")
    for m in E.MARKETS:
        B = E.load(m, "d1")
        if B is None:
            continue
        mm, s = L.macd(B["c"])
        hist = mm - s
        i0 = 60
        bh = B["c"][-1] / B["o"][i0]
        yrs = (pd.Timestamp(B["t"][-1]) - pd.Timestamp(B["t"][i0])).days / 365.25
        eqL, nL, _ = hold_returns(B, np.where(hist > 0, 1, 0), i0)
        eqS, nS, _ = hold_returns(B, np.where(hist < 0, -1, 0), i0)
        gL = hold_returns(B, np.where(hist > 0, 1, 0), i0, costs=False)[0]
        gS = hold_returns(B, np.where(hist < 0, -1, 0), i0, costs=False)[0]
        say(f"   {m:10s} {pd.Timestamp(B['t'][i0]):%Y}-{pd.Timestamp(B['t'][-1]):%Y}: buy&hold {cagr(bh, yrs):+6.2f}%/yr"
            f" | long-only {cagr(gL, yrs):+6.2f}% no costs, {cagr(eqL, yrs):+6.2f}% XM costs ({nL})"
            f" | short-only {cagr(gS, yrs):+6.2f}% / {cagr(eqS, yrs):+6.2f}%")
    say()


def macd_ext():
    say("== MACD_EXT (histogram/price in the top / bottom 5% of all past readings -> next 10 days)")
    for m in ("US500Cash", "GOLD", "EURUSD", "USDJPY"):
        B = E.load(m, "d1")
        mm, s = L.macd(B["c"])
        x = pd.Series((mm - s) / B["c"])
        hi = x.expanding(250).quantile(0.95).shift(1)
        lo = x.expanding(250).quantile(0.05).shift(1)
        c = pd.Series(B["c"])
        fwd = (c.shift(-10) / c - 1) * 100
        ok = hi.notna() & fwd.notna()
        say(f"   {m:10s} all days {fwd[ok].mean():+.2f}% | top-5% days {fwd[ok & (x > hi)].mean():+.2f}% (n {int((ok & (x > hi)).sum())})"
            f" | bottom-5% days {fwd[ok & (x < lo)].mean():+.2f}% (n {int((ok & (x < lo)).sum())})")
    say("   (EURUSD up = dollar down; USDJPY up = dollar up)")
    say()


def macd_best():
    say("== MACD_BEST (video's optimised settings, S&P 500, long while histogram > 0)")
    B = E.load("US500Cash", "d1")
    t = pd.DatetimeIndex(B["t"])
    cut = int(np.searchsorted(t, pd.Timestamp("2019-01-01")))
    mm, s = L.macd(B["c"], 2, 60, 2)
    posD = np.where(mm - s > 0, 1, 0)
    mm, s = L.macd(B["c"], 12, 26, 9)
    posDef = np.where(mm - s > 0, 1, 0)
    # weekly 30/57/27 on Friday closes, applied from the next Monday open
    w = pd.Series(B["c"], index=t).resample("W-FRI").last().dropna()
    mw, sw = L.macd(w.to_numpy(), 30, 57, 27)
    hw = pd.Series(mw - sw, index=w.index)
    posW = (hw.reindex(t, method="ffill").shift(1).fillna(0).to_numpy() > 0).astype(int)
    for lab, a, b in (("2011-2026 (all)", 120, B["n"]), ("2011-2018 (inside their sample)", 120, cut),
                      ("2019-2026 (after their sample)", cut, B["n"])):
        bh = B["c"][b - 1] / B["o"][a]
        yrs = (t[b - 1] - t[a]).days / 365.25
        r = [cagr(hold_returns(B, p, a, b, costs=False)[0], yrs) for p in (posD, posW, posDef)]
        q = [cagr(hold_returns(B, p, a, b)[0], yrs) for p in (posD, posW, posDef)]
        say(f"   {lab:32s} buy&hold {cagr(bh, yrs):+6.2f}%/yr | daily 2/60/2 {r[0]:+6.2f}% ({q[0]:+.2f}% XM costs)"
            f" | weekly 30/57/27 {r[1]:+6.2f}% ({q[1]:+.2f}%) | default 12/26/9 {r[2]:+6.2f}% ({q[2]:+.2f}%)")
    say("   (no-cost figures compare with the video; video claim 1928-2018: daily 2/60/2 +9.41%/yr, weekly +6.12%/yr,"
        " buy&hold +5.78%/yr)")
    say()


def buffett():
    say("== BUFFETT (S&P 500, $200 every month-start, 2012-2026, price only, cash earns 0%)")
    B = E.load("US500Cash", "d1")
    c = pd.Series(B["c"], index=pd.DatetimeIndex(B["t"]))
    ma = c.rolling(200).mean()
    days = c.index[200:]
    month_first = days[np.r_[True, days.month[1:] != days.month[:-1]]]
    for lab, thr in (("always buy (Buffett: index fund, ignore headlines)", None), ("wait in cash while > 10% above 200-day", 0.10),
                     ("wait in cash while > 5% above 200-day", 0.05)):
        units, cash, paid = 0.0, 0.0, 0.0
        for d in month_first:
            cash += 200
            paid += 200
            if thr is None or c[d] <= ma[d] * (1 + thr):
                units += cash / c[d]
                cash = 0.0
        val = units * c.iloc[-1] + cash
        say(f"   {lab:52s} paid {paid:8,.0f} -> {val:10,.0f} ({val / paid:.2f}x), cash left {cash:,.0f}")
    say()


def finviz():
    say("== FINVIZ presets on 54 US stocks (daily, usual exits: stop 1.5 ATR, target 2R; 0.10%/side cost)")
    files = sorted((ROOT / "data/stocks").glob("*_d1.csv"))
    res = {k: [] for k in ("oversold bounce", "breakout 50-day high", "MA bounce (20 < price < 50)")}
    rng = np.random.default_rng(7)
    rand = []
    for f in files:
        d = pd.read_csv(f, parse_dates=["time"])
        if len(d) < 400:
            continue
        o, h, l, c, v = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "tick_volume"))
        pc = np.r_[c[0], c[:-1]]
        tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
        atr = pd.Series(tr).rolling(14).mean().to_numpy()
        r = R23.rsi(c)
        s20, s50, s200 = (pd.Series(c).rolling(n).mean().to_numpy() for n in (20, 50, 200))
        av = pd.Series(v).rolling(63).mean().shift(1).to_numpy()
        rv = np.divide(v, av, out=np.zeros_like(v), where=av > 0)
        hh50 = pd.Series(h).rolling(50).max().to_numpy()
        conds = {"oversold bounce": (c > 5) & (r < 30) & (c > pc) & (rv > 2),
                 "breakout 50-day high": (c > s20) & (c > s50) & (c > s200) & (h >= hh50) & (av > 1e5),
                 "MA bounce (20 < price < 50)": (c > s20) & (c < s50) & (av > 4e5) & (rv > 1) & (v > 2e6)}

        def trade(i):
            fi = i + 1
            ent = o[fi] * 1.001
            a = atr[i]
            st, tg = ent - 1.5 * a, ent + 3.0 * a
            for j in range(fi, len(c)):
                if l[j] <= st:
                    px = min(st, o[j]) if j > fi else st
                    return ((px * 0.999) - ent) / (1.5 * a)
                if j > fi and h[j] >= tg:
                    return (tg * 0.999 - ent) / (1.5 * a)
            return (c[-1] * 0.999 - ent) / (1.5 * a)
        for k, cond in conds.items():
            busy = -1
            for i in np.flatnonzero(cond):
                if i < 210 or i + 1 >= len(c) or i <= busy or not np.isfinite(atr[i]):
                    continue
                R = trade(i)
                res[k].append(R)
                busy = i + 5
        for i in rng.choice(np.arange(210, len(c) - 1), size=60, replace=False):
            if np.isfinite(atr[i]):
                rand.append(trade(i))
    for k, rs in list(res.items()) + [("random long entries (same exits)", rand)]:
        n, mu, t, w = E.stats(np.array(rs))
        say(f"   {k:34s} {n:5d} trades  win {100 * w:3.0f}%  avg {mu:+.3f}R  t {t:+5.1f}")
    say()


def stock_strats():
    """BNF ("Made Him 153 Million") and Kullamagi ("Made Him 82 Million") on the 54 US stocks, daily, long only,
    0.10% of price per side.
      BNF: close >= 20% (and 35%) below its 25-day average, RSI14 < 30, then the MACD histogram turns positive
           within 10 days -> buy next open; stop below the 5-day low; target the 25-day average (mean reversion).
      KULLAMAGI: a >= 30% rise within the last 63 days; then a 10-40 day consolidation whose range is <= 3 ATR...
           defined as: the last N days (N = 10-40) stay within 15% and around the 10/20-day SMAs (close within
           1 ATR of the 20-day SMA at the signal); buy when the high breaks the consolidation high (buy-stop
           fill at max(open, level)); stop below that day's low; sell 1/3 at the close of day 5, stop to entry;
           the rest exits at the next open after a close below the 20-day SMA."""
    files = sorted((ROOT / "data/stocks").glob("*_d1.csv"))
    out = {"BNF 20% below 25-day": [], "BNF 35% below 25-day": [], "KULLAMAGI momentum base breakout": []}
    pct = {k: [] for k in out}
    for f in files:
        d = pd.read_csv(f, parse_dates=["time"])
        if len(d) < 400:
            continue
        o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        n = len(c)
        pc = np.r_[c[0], c[:-1]]
        atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
        m25 = pd.Series(c).rolling(25).mean().to_numpy()
        s10 = pd.Series(c).rolling(10).mean().to_numpy()
        s20 = pd.Series(c).rolling(20).mean().to_numpy()
        r = R23.rsi(c)
        mm, sg = L.macd(c)
        hist = mm - sg
        for dev, key in ((0.20, "BNF 20% below 25-day"), (0.35, "BNF 35% below 25-day")):
            armed, busy = -999, -1
            for i in range(40, n - 1):
                if c[i] <= m25[i] * (1 - dev) and r[i] < 30:
                    armed = i
                if i - armed <= 10 and hist[i] > 0 >= hist[i - 1] and c[i] < m25[i] and i > busy:
                    ent, st, tg = o[i + 1] * 1.001, l[i - 4:i + 1].min(), m25[i]
                    if not (st < ent < tg):
                        continue
                    for j in range(i + 1, n):
                        if l[j] <= st:
                            px = min(st, o[j]) if j > i + 1 else st
                            break
                        if j > i + 1 and h[j] >= tg:
                            px = tg
                            break
                    else:
                        px = c[-1]
                    out[key].append((px * 0.999 - ent) / (ent - st))
                    pct[key].append((px * 0.999 / ent - 1) * 100)
                    armed, busy = -999, j
        busy = -1
        for i in range(103, n - 1):
            if i <= busy or not np.isfinite(atr[i]):
                continue
            hit = None
            for N in range(10, 41):
                lo_b, hi_b = l[i - N:i].min(), h[i - N:i].max()
                if hi_b / lo_b - 1 > 0.15:
                    break
                prior = c[i - N - 63:i - N + 1]
                if c[i - N] / prior.min() - 1 >= 0.30 and abs(c[i - 1] - s20[i - 1]) <= atr[i - 1] and h[i] > hi_b:
                    hit = hi_b
            if hit is None:
                continue
            ent = max(o[i], hit) * 1.001
            st = l[i]
            if st >= ent:
                continue
            risk, left, R, stp = ent - st, 1.0, 0.0, st
            j = i + 1
            for j in range(i + 1, n):
                if l[j] <= stp:
                    R += left * ((min(stp, o[j]) * 0.999) - ent) / risk
                    left = 0
                    break
                if j == i + 5 and left == 1.0:
                    R += (1 / 3) * (c[j] * 0.999 - ent) / risk
                    left, stp = 2 / 3, max(stp, ent)
                if c[j] < s20[j] and j + 1 < n:
                    R += left * (o[j + 1] * 0.999 - ent) / risk
                    left = 0
                    j += 1
                    break
            if left > 0:
                R += left * (c[-1] * 0.999 - ent) / risk
            out["KULLAMAGI momentum base breakout"].append(R)
            busy = j
    say("== STOCK STRATEGIES on 54 US stocks (daily, long only, 0.10%/side)")
    for k, rs in out.items():
        n_, mu, t, w = E.stats(np.array(rs))
        extra = f" | avg {np.mean(pct[k]):+.2f}% per trade" if pct[k] else ""
        say(f"   {k:34s} {n_:5d} trades  win {100 * w if n_ >= 3 else float('nan'):3.0f}%  avg {mu:+.3f}R  t {t:+5.1f}{extra}")
    say()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    macd_game()
    macd_ext()
    macd_best()
    buffett()
    finviz()
    stock_strats()
    (OUT / "extra.txt").write_text("\n".join(LINES), encoding="utf-8")


if __name__ == "__main__":
    main()
