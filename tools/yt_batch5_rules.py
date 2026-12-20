"""Hunt batch 5 rule functions (plan: results/yt_hunt/batch5_PLAN.md). Used by tools/yt_batch5_test.py."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch3_test as B3         # noqa: E402


# ------------------------------------------------------------------ Turtle Soup (daily, stop-entry back inside the range)
def turtle_soup(B, look=20, age=4, exit_mode="2d", half_runner=False):
    """Long: today's low breaks the prior `look`-day low (set >= `age` sessions ago), buy stop at that low + 0.05 ATR
    fills the same day if the high gets back there; stop 1 tick (0.01 ATR) under today's low. Mirror short.
    exit_mode: '2d' close after 2 sessions; '3R5' 3R target, max 5 sessions; '10d' close after 10 sessions.
    half_runner: half at day 10, other half at day 20 (the video's phase-2 winner)."""
    o, h, l, c, sp, a, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["atr"], B["n"]
    rows, busy = [], -1
    for i in range(look + 15, n - 1):
        if i <= busy or not np.isfinite(a[i - 1]):
            continue
        off = 0.05 * a[i - 1]
        lo_win, hi_win = l[i - look:i], h[i - look:i]
        jl, jh = int(np.argmin(lo_win)), int(np.argmax(hi_win))
        pl, ph = lo_win[jl], hi_win[jh]
        old_l = (look - jl) >= age if age else True          # bars ago of the prior extreme (1 = yesterday)
        old_h = (look - jh) >= age if age else True
        d = 0
        if old_l and l[i] < pl and h[i] >= pl + off + sp[i]:
            d, fp, st = 1, pl + off + sp[i], l[i] - 0.01 * a[i - 1]
        elif old_h and h[i] > ph and l[i] <= ph - off:
            d, fp, st = -1, ph - off, h[i] + sp[i] + 0.01 * a[i - 1]
        if d == 0 or (fp - st) * d <= 0:
            continue
        risk = abs(fp - st)
        if half_runner:
            r1, x1 = L.walk_custom(B, i, d, fp, st, end=i + 10)
            r2, x2 = L.walk_custom(B, i, d, fp, st, end=i + 20)
            R, ex = 0.5 * r1 + 0.5 * r2, max(x1, x2)
        elif exit_mode == "2d":
            R, ex = L.walk_custom(B, i, d, fp, st, end=i + 2)
        elif exit_mode == "10d":
            R, ex = L.walk_custom(B, i, d, fp, st, end=i + 10)
        else:
            R, ex = L.walk_custom(B, i, d, fp, st, targets=[(fp + d * 3 * risk, 1.0)], end=i + 5)
        if not np.isfinite(R):
            continue
        coin = L.coin_matched(B, i, ex, risk) if i < n else np.nan
        rows.append({"ny": pd.Timestamp(B["t"][i]), "dir": d, "R": R, "coin": coin, "bars": ex - i})
        busy = ex
    return rows


# ------------------------------------------------------------------ Laguerre RSI pullback
def laguerre_rsi(c, g=0.8):
    n = len(c)
    L0 = L1 = L2 = L3 = c[0]
    out = np.zeros(n)
    for i in range(n):
        p0, p1, p2 = L0, L1, L2
        L0 = (1 - g) * c[i] + g * p0
        L1 = -g * L0 + p0 + g * L1
        L2 = -g * L1 + p1 + g * L2
        L3 = -g * L2 + p2 + g * L3
        cu = max(L0 - L1, 0) + max(L1 - L2, 0) + max(L2 - L3, 0)
        cd = max(L1 - L0, 0) + max(L2 - L1, 0) + max(L3 - L2, 0)
        out[i] = cu / (cu + cd) if cu + cd > 0 else 0.0
    return out


def laguerre_pullback(B, stop_atr=None, shorts=False):
    """LRSI(0.8) crosses above 0.15, close > EMA50, signal bar 03:00-10:00 NY (10-18 server) -> long next open;
    stop 120 pips on AUDUSD (elsewhere the same multiple of median H1 ATR), exit after 80 bars."""
    c, n = B["c"], B["n"]
    lr = laguerre_rsi(c)
    e50 = B["ema50"]
    hr = pd.DatetimeIndex(B["t"]).hour
    sig = []
    for i in range(60, n - 1):
        if not (3 <= hr[i] <= 10):
            continue
        if lr[i] > 0.15 >= lr[i - 1] and c[i] > e50[i]:
            sig.append((i, 1, (lambda fp, s=stop_atr: fp - s), [], {}))
        elif shorts and lr[i] < 0.85 <= lr[i - 1] and c[i] < e50[i]:
            sig.append((i, -1, (lambda fp, s=stop_atr: fp + s), [], {}))
    return sig


# ------------------------------------------------------------------ Waddah Attar Explosion + Kijun + SSL (H4)
def ssl_hlv(B, n=10):
    h, l, c = B["h"], B["l"], B["c"]
    sh, sl = L.sma(h, n), L.sma(l, n)
    hlv = np.zeros(len(c))
    for i in range(1, len(c)):
        hlv[i] = 1 if c[i] > sh[i] else (-1 if c[i] < sl[i] else hlv[i - 1])
    return hlv


def wae_kijun_ssl(B):
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    hlv = ssl_hlv(B)
    kij = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()).to_numpy() / 2
    macd = L.ema(c, 20) - L.ema(c, 40)
    t1 = (macd - np.r_[macd[0], macd[:-1]]) * 150
    mid = L.sma(c, 20)
    sd = pd.Series(c).rolling(20).std(ddof=0).to_numpy()
    e1 = 4 * sd                                             # BB upper - lower at 2 sd
    a = B["atr"]
    sig = []
    for i in range(60, n - 1):
        if not np.isfinite(a[i]):
            continue
        if hlv[i] == 1 and hlv[i - 1] != 1 and c[i] > kij[i] and t1[i] > e1[i]:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - 1.5 * x), [(1 / 1.5, 0.5)], {"in_R": True, "be": True}))
        elif hlv[i] == -1 and hlv[i - 1] != -1 and c[i] < kij[i] and -t1[i] > e1[i]:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + 1.5 * x), [(1 / 1.5, 0.5)], {"in_R": True, "be": True}))
    flip_dn = (hlv == -1) & (np.r_[0, hlv[:-1]] != -1)
    flip_up = (hlv == 1) & (np.r_[0, hlv[:-1]] != 1)
    return sig, (lambda d: flip_dn if d > 0 else flip_up)


# ------------------------------------------------------------------ Connors RSI reversal with limit entry
def connors_rsi(c, r=3, s=2, pr=100):
    rsi3 = R23.rsi(c, r)
    st = np.zeros(len(c))
    for i in range(1, len(c)):
        if c[i] > c[i - 1]:
            st[i] = st[i - 1] + 1 if st[i - 1] > 0 else 1
        elif c[i] < c[i - 1]:
            st[i] = st[i - 1] - 1 if st[i - 1] < 0 else -1
    srsi = R23.rsi(st, s) if np.ptp(st) > 0 else np.full(len(c), 50.0)
    roc = pd.Series(c).pct_change()
    prk = roc.rolling(pr + 1).apply(lambda x: 100 * (x[:-1] < x[-1]).mean(), raw=True).to_numpy()
    return (rsi3 + srsi + prk) / 3


def crsi_reversal(B, dist):
    """CRSI(3,2,100) < 10 on this bar and the last, close below the 50-bar low ending the bar before -> buy limit at
    this bar's low, valid 3 bars; target = stop = dist (60 pips on USDCAD). Mirror short. Rows in R."""
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    cr = connors_rsi(c)
    ll = pd.Series(l).rolling(50).min().shift(1).to_numpy()
    hh = pd.Series(h).rolling(50).max().shift(1).to_numpy()
    rows, busy = [], -1
    for i in range(160, n - 4):
        if i <= busy:
            continue
        d = 0
        if cr[i] < 10 and cr[i - 1] < 10 and c[i] < ll[i]:
            d, lim = 1, l[i]
        elif cr[i] > 90 and cr[i - 1] > 90 and c[i] > hh[i]:
            d, lim = -1, h[i]
        if d == 0:
            continue
        for k in range(i + 1, i + 4):
            if d > 0 and l[k] + sp[k] <= lim:
                fp = min(lim, o[k] + sp[k])
            elif d < 0 and h[k] >= lim:
                fp = max(lim, o[k])
            else:
                continue
            st, tp = fp - d * dist, fp + d * dist
            R, ex = L.walk_custom(B, k, d, fp, st, targets=[(tp, 1.0)])
            if np.isfinite(R):
                rows.append({"ny": pd.Timestamp(B["t"][k]), "dir": d, "R": R, "coin": L.coin_matched(B, k, ex, dist), "bars": ex - k})
                busy = ex
            break
    return rows


# ------------------------------------------------------------------ S&P 5-min momentum pullback (intraday, long only)
def spx_momentum(B, k=0.002, stop_pts=3.0, tgt_pts=5.0, tf_min=5):
    o, c, n = B["o"], B["c"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    day = t.normalize()
    s50 = L.sma(c, 50)
    lag = max(1, round(60 / tf_min))                 # 12 bars on M5 = 1 hour; same hour on M15
    rows, busy, cnt, cur = [], -1, 0, None
    for i in range(60, n - 1):
        if day[i] != cur:
            cur, cnt = day[i], 0
        close_t = mins[i] + tf_min                      # signal decided at the bar's close
        if i <= busy or cnt >= 3 or not (585 <= close_t <= 839):
            continue
        if not (c[i] > s50[i] and s50[i] > s50[i - 3] and c[i] - c[i - lag] > k * c[i] and c[i] < o[i]):
            continue
        fi = i + 1
        end = fi
        while end + 1 < n and day[end + 1] == day[fi] and mins[end + 1] + tf_min <= 955:
            end += 1
        fp = o[fi] + B["sp"][fi]
        R, ex = L.walk_custom(B, fi, 1, fp, fp - stop_pts, targets=[(fp + tgt_pts, 1.0)], end=end)
        if np.isfinite(R):
            rows.append({"ny": t[fi], "dir": 1, "R": R, "coin": L.coin_matched(B, fi, ex, stop_pts), "bars": ex - fi})
            busy, cnt = ex, cnt + 1
    return rows


# ------------------------------------------------------------------ BB mean reversion, 4h RSI direction, dual ADX (1h)
def bb_mr_4h(B):
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    mid = L.sma(c, 20)
    sd = pd.Series(c).rolling(20).std(ddof=0).to_numpy()
    ub, lb = mid + 2 * sd, mid - 2 * sd
    _, _, adx1 = B3.dmi(B)
    end, o4, h4, l4, c4 = R23.htf(B, "4h")
    B4 = {"h": h4, "l": l4, "c": c4, "o": o4}
    rsi4 = R23.rsi(c4, 14)
    _, _, adx4 = B3.dmi(B4)
    tclose = pd.DatetimeIndex(B["t"]) + pd.Timedelta("1h")
    j = R23.latest_done(end, tclose.to_numpy())
    a = L.tv_atr(B, 14) if hasattr(L, "tv_atr") else B["atr"]
    sig = []
    for i in range(300, n - 1):
        jj = j[i]
        if jj < 30 or not np.isfinite(a[i]) or adx1[i] <= 20 or adx4[jj] <= 25:
            continue
        if c[i] < lb[i] and rsi4[jj] > 55:
            sig.append((i, 1, c[i] - 4.5 * a[i], [], {}))
        elif c[i] > ub[i] and rsi4[jj] < 45:
            sig.append((i, -1, c[i] + 4.5 * a[i], [], {}))
    ex_long, ex_short = c > ub, c < lb
    return sig, (lambda d: ex_long if d > 0 else ex_short)


# ------------------------------------------------------------------ TQQQ DCA plans
def tqqq_dca(plan, start="2010-03-01", init=1000.0, monthly=150.0, cost=0.0005, ticker="TQQQ"):
    import tools.yt_batch2_test as B2
    p = B2.adj(ticker)
    p = p[p.index >= pd.Timestamp(start) - pd.Timedelta(days=400)]
    sma = p.rolling(200).mean()
    p, sma = p[p.index >= start], sma[sma.index >= start]
    first = set(p.index.to_series().groupby(p.index.to_period("M")).min())
    cash, units, vals, invested = 0.0, 0.0, [], 0.0
    for k, (d, px) in enumerate(p.items()):
        if k == 0 or d in first:
            add = init if k == 0 else monthly
            cash += add
            invested += add
        above = px > sma[d]
        if plan == "plain":
            if cash > 0:
                units += cash * (1 - cost) / px
                cash = 0.0
        elif plan == "A":
            if above and cash > 0:
                units += cash * (1 - cost) / px
                cash = 0.0
            elif not above and units > 0:
                cash += units * px * (1 - cost)
                units = 0.0
        elif plan == "B":
            if not above and cash > 0:
                units += cash * (1 - cost) / px
                cash = 0.0
        vals.append((d, cash + units * px, invested))
    df = pd.DataFrame(vals, columns=["d", "v", "inv"]).set_index("d")
    return df
