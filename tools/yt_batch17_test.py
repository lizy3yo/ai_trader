"""YouTube hunt batch 17 (2026-11-26, search round 4). Plan: results/yt_hunt/batch17_PLAN.md (written before testing).

  python tools/yt_batch17_test.py    -> results/yt_hunt/batch17_results.txt + batch17_results.json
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

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def shift(x, k=1):
    out = np.full(len(x), np.nan)
    out[k:] = x[:-k]
    return out


def run_sig(B, sigs, market, tf):
    """sigs: (sig_i, d, stop or callable(fp), [(target, frac)], end_i, trail_line|None, exit_sig|None).
    Market order at bar sig_i+1's open, one position at a time."""
    rows, busy = [], -1
    o, sp, n = B["o"], B["sp"], B["n"]
    for s in sorted(sigs, key=lambda x: x[0]):
        i, d, stop, tg, end = s[:5]
        trail = s[5] if len(s) > 5 else None
        ex_sig = s[6] if len(s) > 6 else None
        fi = i + 1
        if fi >= n or fi <= busy or fi > end:
            continue
        fp = o[fi] + (sp[fi] if d > 0 else 0.0)
        if callable(stop):
            stop = stop(fp)
        if not np.isfinite(stop) or (fp - stop) * d <= 0 or any((t - fp) * d <= 0 for t, _ in tg):
            continue
        R, ex = L.walk_custom(B, fi, d, fp, stop, ex_sig, tg, False, end, trail)
        if not np.isfinite(R):
            continue
        rows.append({"ny": pd.Timestamp(B["t"][fi]), "dir": d, "R": R, "market": market, "tf": tf,
                     "coin": L.coin_matched(B, fi, ex, abs(fp - stop))})
        busy = ex
    return rows


def over(markets, tf, fn):
    rows = []
    for m in markets:
        B = R23.load(m, tf)
        if B is None:
            continue
        rows += run_sig(B, fn(B), m, tf.upper())
    return rows


# ------------------------------------------------------------------ 1 pivot points
def fx_days(B):
    dk = (pd.DatetimeIndex(B["t"]) + pd.Timedelta(hours=7)).normalize()      # 17:00 NY -> new day
    return dk.to_numpy()


def pivot_sigs(B, mode):
    h, l, c, a, n = B["h"], B["l"], B["c"], B["atr"], B["n"]
    dk = fx_days(B)
    g = pd.DataFrame({"d": dk, "h": h, "l": l, "c": c}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    P = (g.h + g.l + g.c) / 3
    lv = pd.DataFrame({"P": P, "R1": 2 * P - g.l, "S1": 2 * P - g.h, "R2": P + g.h - g.l, "S2": P - (g.h - g.l)}).shift(1)
    s = pd.Series(dk)
    LV = {k: s.map(lv[k]).to_numpy(float) for k in lv}
    first = np.r_[True, dk[1:] != dk[:-1]]
    starts = np.where(first)[0]
    ends = np.r_[starts[1:] - 1, n - 1]
    sigs = []
    for st, en in zip(starts, ends):
        if not np.isfinite(LV["P"][st]):
            continue
        P0, R1, S1, R2, S2 = (LV[k][st] for k in ("P", "R1", "S1", "R2", "S2"))
        tS = tR = False
        for i in range(st, en):
            if not np.isfinite(a[i]):
                continue
            if mode == "fade":
                if not tS and l[i] <= S1:
                    tS = True
                    if c[i] > S1:
                        sigs.append((i, 1, S1 - 0.5 * a[i], [(P0, 1.0)], en))
                if not tR and h[i] >= R1:
                    tR = True
                    if c[i] < R1:
                        sigs.append((i, -1, R1 + 0.5 * a[i], [(P0, 1.0)], en))
            else:
                if not tR and c[i] > R1:
                    tR = True
                    sigs.append((i, 1, R1 - 0.5 * a[i], [(R2, 1.0)], en))
                if not tS and c[i] < S1:
                    tS = True
                    sigs.append((i, -1, S1 + 0.5 * a[i], [(S2, 1.0)], en))
    return sigs


# ------------------------------------------------------------------ 2 KAMA
def kama(c, n=10, f=2, s=30):
    ch = np.abs(c - shift(c, n))
    vol = pd.Series(np.abs(np.diff(c, prepend=c[0]))).rolling(n).sum().to_numpy()
    er = np.where(vol > 0, ch / vol, 0.0)
    sc = (er * (2 / (f + 1) - 2 / (s + 1)) + 2 / (s + 1)) ** 2
    k = np.full(len(c), np.nan)
    k[n] = c[n]
    for i in range(n + 1, len(c)):
        k[i] = k[i - 1] + sc[i] * (c[i] - k[i - 1])
    return k, er


def kama_sigs(B, mode="turn", er_min=0.0):
    h, l, c, a, n = B["h"], B["l"], B["c"], B["atr"], B["n"]
    k, er = kama(c)
    exl, exs = c < k, c > k
    sigs, state, t0 = [], 0, -1
    for i in range(20, n - 1):
        if not (np.isfinite(k[i - 6]) and np.isfinite(a[i])):
            continue
        flat = abs(k[i - 1] - k[i - 6]) < 0.25 * a[i]
        dk = k[i] - k[i - 1]
        turn = 1 if (flat and dk > 0.1 * a[i]) else -1 if (flat and dk < -0.1 * a[i]) else 0
        if turn and er[i] >= er_min:
            if mode == "turn":
                st = l[i - 4:i + 1].min() if turn > 0 else h[i - 4:i + 1].max()
                sigs.append((i, turn, st, [], n - 1, None, exl if turn > 0 else exs))
            else:
                state, t0 = turn, i
            continue
        if mode == "pullback" and state and i > t0:
            if state > 0 and l[i] <= k[i] < c[i]:
                sigs.append((i, 1, l[i], [], n - 1, None, exl))
                state = 0
            elif state < 0 and h[i] >= k[i] > c[i]:
                sigs.append((i, -1, h[i], [], n - 1, None, exs))
                state = 0
            elif (state > 0 and c[i] < k[i]) or (state < 0 and c[i] > k[i]):
                state = 0
    return sigs


# ------------------------------------------------------------------ 3 Darvas box on S&P 500 stocks (weekly)
def darvas(cost=0.001, start="1996-01-01", n_rand=5, seed=7):
    P = pd.read_pickle(ROOT / "data/sp500/prices.pkl", compression="gzip")
    W = {k: getattr(P[k].astype(float).resample("W-FRI"), {"Open": "first", "High": "max", "Low": "min", "Close": "last"}[k])()
         for k in ("Open", "High", "Low", "Close")}
    O, H, Lw, C = W["Open"], W["High"], W["Low"], W["Close"]
    H6 = H.shift(1).rolling(6, min_periods=6).max()
    L6 = Lw.shift(1).rolling(6, min_periods=6).min()
    e20 = C.ewm(span=20, adjust=False, min_periods=20).mean()
    mac = C.ewm(span=12, adjust=False, min_periods=26).mean() - C.ewm(span=26, adjust=False, min_periods=26).mean()
    pos_in_rng = (C - Lw) / (H - Lw).where(H > Lw)
    sig = ((H6 - L6) / L6 >= 0.20) & (C >= 1.04 * H6) & (pos_in_rng >= 0.75) & (C > e20) & (mac > 0)
    idx = C.index
    Ov, Hv, Lv, Cv = O.to_numpy(), H.to_numpy(), Lw.to_numpy(), C.to_numpy()
    k0 = idx.searchsorted(pd.Timestamp(start))

    def walk(i, j, stop_pct=None):
        """Buy stock j at week i+1's open; returns (R, pct, exit week) or None."""
        e = i + 1
        if e >= len(idx) or not np.isfinite(Ov[e, j]):
            return None
        ep = Ov[e, j]
        if stop_pct is None:
            stop = L6.iat[i, j] + 0.33 * (H6.iat[i, j] - L6.iat[i, j])
            stop = max(stop, ep * 0.84)
        else:
            stop = ep * (1 - stop_pct)
        if stop >= ep:
            return None
        risk = ep - stop
        left, pnl, st, mreach = 1.0, 0.0, stop, 1
        sells = {2: 0.10, 3: 0.15, 4: 0.25}
        k = e
        for k in range(e, len(idx)):
            lo, hi, op = Lv[k, j], Hv[k, j], Ov[k, j]
            if not np.isfinite(lo):
                break
            if lo <= st:
                px = min(st, op) if k > e else st
                pnl += left * (px * (1 - cost) - ep * (1 + cost))
                left = 0.0
                break
            while hi >= ep + (mreach + 1) * risk:
                mreach += 1
                fr = min(sells.get(mreach, 0.0), left)
                pnl += fr * ((ep + mreach * risk) * (1 - cost) - ep * (1 + cost))
                left -= fr
                st = max(st, ep + (mreach - 1) * risk)
        if left > 0:
            last = Cv[k, j] if np.isfinite(Cv[k, j]) else Cv[k - 1, j]
            pnl += left * (last * (1 - cost) - ep * (1 + cost))
        return pnl / risk, pnl / ep, k, (ep - stop) / ep

    rng = np.random.default_rng(seed)
    rows, busy = [], {}
    S = sig.to_numpy()
    for i in range(k0, len(idx) - 1):
        for j in np.where(S[i])[0]:
            if busy.get(j, -1) >= i:
                continue
            r = walk(i, j)
            if r is None:
                continue
            R, pct, ex, sp = r
            busy[j] = ex
            live = np.where(np.isfinite(Ov[i + 1]) & np.isfinite(Cv[max(i - 30, 0)]))[0]
            rr = [walk(i, int(q), sp) for q in rng.choice(live, n_rand)]
            rr = [x[0] for x in rr if x is not None]
            rows.append({"ny": idx[i + 1], "R": R, "pct": pct, "coin": np.mean(rr) if rr else np.nan,
                         "weeks": ex - i - 1, "market": P["Close"].columns[j]})
    return pd.DataFrame(rows)


def darvas_line(key, label, df):
    if df.empty:
        say(f"   {label}: no trades")
        return
    n, mu, t = tstat(df.R)
    s = df.sort_values("ny").R.to_numpy()
    h1, h2 = s[:len(s) // 2].mean(), s[len(s) // 2:].mean()
    coin = df.coin.mean()
    ok = t >= 3 and mu > coin + 0.02 and h1 > 0 and h2 > 0
    say(f"   {label}: {n} trades, win {100 * (df.R > 0).mean():.0f}%, avg {mu:+.3f}R ({100 * df.pct.mean():+.1f}% per trade, "
        f"median {100 * df.pct.median():+.1f}%), t {t:+.1f}, halves {h1:+.3f}/{h2:+.3f}, random entries same exits {coin:+.3f}R,"
        f" held {df.weeks.mean():.0f} weeks -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"trades": int(n), "avgR": round(float(mu), 3), "t": round(float(t), 2), "coin": round(float(coin), 3),
                   "win": round(100 * float((df.R > 0).mean()), 1), "pass": bool(ok)}


# ------------------------------------------------------------------ 4 Livermore engine check
def livermore(t, stop=0.10, look=252, cost=0.0005):
    d = B1.etf(t)
    o, c = d.AOpen.to_numpy(), d.AClose.to_numpy()
    hi = pd.Series(c).rolling(look).max().to_numpy()
    n = len(c)
    eq, cash, sh, inpos, peak, trades, pend = [], 1.0, 0.0, False, 0.0, [], 0
    ent = 0.0
    for i in range(n):
        if pend == 1:
            sh, cash, inpos, peak, ent = cash * (1 - cost) / o[i], 0.0, True, c[i], o[i]
        elif pend == -1:
            cash, inpos = sh * o[i] * (1 - cost), False
            trades.append(o[i] / ent - 1)
            sh = 0.0
        pend = 0
        eq.append(cash + sh * c[i])
        if inpos:
            peak = max(peak, c[i])
            if c[i] <= (1 - stop) * peak:
                pend = -1
        elif i >= look and c[i] >= hi[i]:
            pend = 1
    eq = pd.Series(eq, index=d.index)[look:]
    bh = d.AClose[look:]
    a = B1.stats_equity(eq)
    b = B1.stats_equity(bh)
    tr = np.array(trades)
    say(f"   {t} {eq.index[0].year}-{eq.index[-1].year}: rule {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f}, {len(tr)} trades,"
        f" win {100 * (tr > 0).mean():.0f}% | buy-and-hold {b[0]:.1f}%/yr, {b[1]:.0f}%, Sharpe {b[2]:.2f}")
    B1.RES[f"b5IX_PbEkcM_{t}"] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2), "trades": len(tr),
                                  "bh_cagr": round(b[0], 2), "bh_dd": round(b[1], 1), "bh_sharpe": round(b[2], 2)}


# ------------------------------------------------------------------ 5 QQE + Connors RSI
def qqe(c, rsi_n=14, sf=5, q=4.236):
    rs = L.ema(np.nan_to_num(R23.rsi(c, rsi_n), nan=50.0), sf)
    atr_rsi = np.abs(np.diff(rs, prepend=rs[0]))
    dar = L.ema(L.ema(atr_rsi, 27), 27) * q
    n = len(c)
    lb, sb, tl = np.zeros(n), np.zeros(n), np.zeros(n)
    tr = 0
    for i in range(1, n):
        nl, ns = rs[i] - dar[i], rs[i] + dar[i]
        lb[i] = max(lb[i - 1], nl) if (rs[i - 1] > lb[i - 1] and rs[i] > lb[i - 1]) else nl
        sb[i] = min(sb[i - 1], ns) if (rs[i - 1] < sb[i - 1] and rs[i] < sb[i - 1]) else ns
        if rs[i] > sb[i - 1] >= rs[i - 1]:
            tr = 1
        elif rs[i] < lb[i - 1] <= rs[i - 1]:
            tr = -1
        tl[i] = lb[i] if tr == 1 else sb[i]
    return rs, tl


def connors_rsi(c, n_rsi=3, n_streak=28, n_rank=96):
    st = np.zeros(len(c))
    for i in range(1, len(c)):
        st[i] = (st[i - 1] + 1 if st[i - 1] > 0 else 1) if c[i] > c[i - 1] else \
                (st[i - 1] - 1 if st[i - 1] < 0 else -1) if c[i] < c[i - 1] else 0
    r1 = np.r_[np.nan, c[1:] / c[:-1] - 1]
    rank = pd.Series(r1).rolling(n_rank + 1).apply(lambda w: (w[:-1] < w[-1]).mean() * 100, raw=True).to_numpy()
    return (R23.rsi(c, n_rsi) + R23.rsi(st, n_streak) + rank) / 3


def qqe_crsi(B, start=None, stop_=None):
    o, h, l, c, sp, a, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["atr"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    rs, tl = qqe(c)
    cr = connors_rsi(c)
    tp = L.ema((h + l + c) / 3, 20)
    fri = (t.weekday == 4) & (t.hour >= 15)
    late = fri | (t.weekday == 5) | ((t.weekday == 6) & (t.hour < 17))
    nxt_late = np.r_[late[1:], True]
    gap = np.r_[(t[1:] - t[:-1]) > pd.Timedelta(hours=12), True]
    exit_sig = ((~late) & nxt_late) | gap
    rows, busy = [], -1
    for i in range(130, n - 4):
        if late[i] or i <= busy or (start and t[i] < pd.Timestamp(start)) or (stop_ and t[i] >= pd.Timestamp(stop_)):
            continue
        d = 1 if (rs[i - 1] <= tl[i - 1] and rs[i] > tl[i] and cr[i] < 70) else \
            -1 if (rs[i - 1] >= tl[i - 1] and rs[i] < tl[i] and cr[i] > 30) else 0
        if not d or not np.isfinite(a[i]):
            continue
        lvl, fi, fp = tp[i], None, None
        for k in range(i + 1, i + 4):
            if late[k]:
                break
            if d > 0:
                if o[k] + sp[k] >= lvl:
                    fi, fp = k, o[k] + sp[k]
                elif h[k] + sp[k] >= lvl:
                    fi, fp = k, lvl
            else:
                if o[k] <= lvl:
                    fi, fp = k, o[k]
                elif l[k] <= lvl:
                    fi, fp = k, lvl
            if fi is not None:
                break
        if fi is None:
            continue
        stop = fp - d * 2 * a[i]
        R, ex = L.walk_custom(B, fi, d, fp, stop, exit_sig, [], False, n - 1)
        if np.isfinite(R):
            rows.append({"ny": t[fi], "dir": d, "R": R, "coin": L.coin_matched(B, fi, ex, 2 * a[i]), "market": B["m"], "tf": "H1"})
            busy = ex
    return rows


# ------------------------------------------------------------------ 6 Patrick Wieland opening range
def wieland(B, box_stop=False):
    o, h, l, c, n = B["o"], B["h"], B["l"], B["c"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    tfm = B["tf"]
    day = t.normalize()
    hs, ls = L.pivots(h, 2)[0], L.pivots(l, 2)[1]
    rows = []
    for dte, ix in pd.Series(np.arange(n), index=day).groupby(level=0):
        ix = ix.to_numpy()
        mm = mins[ix]
        box = ix[(mm >= 570) & (mm < 585)]
        if len(box) != max(15 // tfm, 1) or not (mm >= 950).any():
            continue
        bh, bl = h[box].max(), l[box].min()
        end = ix[mm + tfm <= 955].max()
        scan = ix[(mm >= 585) & (mm < 720)]
        for i in scan:
            d = 1 if c[i] > bh else -1 if c[i] < bl else 0
            if not d:
                continue
            fi = i + 1
            if fi > end:
                break
            fp = o[fi] + (B["sp"][fi] if d > 0 else 0.0)
            stop = (bl if d > 0 else bh) if box_stop else (l[i] if d > 0 else h[i] + B["sp"][i])
            if (fp - stop) * d <= 0:
                break
            piv = ls if d > 0 else hs
            vals = l if d > 0 else h
            trail = np.full(n, np.nan)
            cur = np.nan
            for p in piv[(piv >= fi) & (piv <= end)]:
                if p + 2 <= end:
                    trail[p + 2:end + 1] = vals[p] + (0.0 if d > 0 else B["sp"][p])
            R, ex = L.walk_custom(B, fi, d, fp, stop, None, [], False, end, trail)
            if np.isfinite(R):
                rows.append({"ny": t[fi], "dir": d, "R": R, "market": B["m"], "tf": f"M{tfm}",
                             "coin": L.coin_matched(B, fi, ex, abs(fp - stop))})
            break
    return rows


# ------------------------------------------------------------------ 7 grid trading
def grid_year(B, g, t0, t1):
    """One run of the grid from t0 to t1 (positions keep growing by one per level hit, as in the video).
    Returns (closed profit, result after closing everything, worst floating result, max open positions) in grid steps."""
    tt = pd.DatetimeIndex(B["t"])
    keep = (tt >= t0) & (tt < t1)
    o, h, l, c, sp, dayi = (B[k][keep] for k in ("o", "h", "l", "c", "sp", "dayi"))
    C = B["C"]
    scale = (lambda px: px / C["swref"]) if C["swref"] > 0 else (lambda px: 1.0)
    buys, sells = [], []                         # open prices, oldest first
    real, last_lvl, worst, peak_n = 0.0, None, 0.0, 0
    prev_day = dayi[0]
    for k in range(len(o)):
        if dayi[k] != prev_day:
            nights = dayi[k] - prev_day
            real += nights * (C["swl"] * sum(scale(p) for p in buys) + C["sws"] * sum(scale(p) for p in sells))
            prev_day = dayi[k]
        path = [o[k], l[k], h[k], c[k]] if c[k] >= o[k] else [o[k], h[k], l[k], c[k]]
        for a, b in zip(path[:-1], path[1:]):
            if last_lvl is None:
                last_lvl = int(np.floor(a / g))
                buys.append(last_lvl * g + sp[k])
                sells.append(last_lvl * g)
                continue
            step = 1 if b > a else -1
            while True:
                x = (last_lvl + step) * g
                if not ((step > 0 and b >= x) or (step < 0 and b <= x)):
                    break
                last_lvl += step
                if step > 0:                     # close the oldest buy in profit, then open a buy and a sell
                    q = next((q for q, p in enumerate(buys) if x - p > 0), None)
                    if q is not None:
                        real += x - buys.pop(q)
                else:
                    q = next((q for q, p in enumerate(sells) if p - (x + sp[k]) > 0), None)
                    if q is not None:
                        real += sells.pop(q) - (x + sp[k])
                buys.append(x + sp[k])
                sells.append(x)
        flo = (c[k] * len(buys) - sum(buys)) + (sum(sells) - (c[k] + sp[k]) * len(sells))
        worst = min(worst, real + flo)
        peak_n = max(peak_n, len(buys) + len(sells))
    flo = (c[-1] * len(buys) - sum(buys)) + (sum(sells) - (c[-1] + sp[-1]) * len(sells))
    return real / g, (real + flo) / g, worst / g, peak_n


def grid(m, g, y0, y1):
    """The grid restarted every January, run for one year each (an uncapped multi-year run grows to 100,000+ positions)."""
    B = R23.load(m, "h1")
    res = [grid_year(B, g, pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y + 1}-01-01")) for y in range(y0, y1 + 1)]
    r = np.array(res)
    say(f"   {m} grid {g:g}, one year at a time {y0}-{y1}: closed profit avg {r[:, 0].mean():+.0f} steps, after closing everything"
        f" avg {r[:, 1].mean():+.0f} steps (median {np.median(r[:, 1]):+.0f}, {int((r[:, 1] > 0).sum())}/{len(r)} years positive),"
        f" worst floating avg {r[:, 2].mean():+.0f} / worst {r[:, 2].min():+.0f} steps, up to {int(r[:, 3].max())} open positions")
    B1.RES[f"3dAs980enns_{m}"] = {"years": len(r), "closed_avg": round(float(r[:, 0].mean())), "final_avg": round(float(r[:, 1].mean())),
                                  "years_pos": int((r[:, 1] > 0).sum()), "worst_float": round(float(r[:, 2].min())),
                                  "max_positions": int(r[:, 3].max())}


# ------------------------------------------------------------------ 8 small-cap value ETFs
def scv(start=None, end=None):
    spy = B1.etf("SPY").AClose
    for t in ("IJS", "IWN", "VBR"):
        x = B1.etf(t).AClose
        j = x.index.intersection(spy.index)
        if start:
            j = j[j >= pd.Timestamp(start)]
        if end:
            j = j[j < pd.Timestamp(end)]
        a, b = B1.stats_equity(x[j]), B1.stats_equity(spy[j])
        ok = a[2] > b[2] and a[1] > b[1] and a[0] >= b[0] - 1
        say(f"   {t} {j[0].date()} -> {j[-1].date()}: {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f} | SPY {b[0]:.1f}%/yr,"
            f" {b[1]:.0f}%, Sharpe {b[2]:.2f} -> {'PASS' if ok else 'fail'}")
        B1.RES[f"4IYOCz4vsHk_{t}_{start or 'all'}"] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2),
                                                      "spy_cagr": round(b[0], 2), "spy_dd": round(b[1], 1), "spy_sharpe": round(b[2], 2),
                                                      "pass": bool(ok)}


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 17 - results (plan: results/yt_hunt/batch17_PLAN.md) - search round 4\n")
    say("== 1 Pivot points: first-touch fade of S1/R1 back to P, and first close beyond R1/S1 to R2/S2 (Quantum Algo)")
    for tf in ("m15", "h1"):
        B1.summarize(f"3M6yT6Byad0_fade_{tf}", over(MK, tf, lambda B: pivot_sigs(B, "fade")), f"11 markets {tf.upper()} fade S1/R1 -> P")
        B1.summarize(f"3M6yT6Byad0_brk_{tf}", over(MK, tf, lambda B: pivot_sigs(B, "break")), f"11 markets {tf.upper()} breakout R1 -> R2")

    say("\n== 2 KAMA(10,2,30) slope turn after a flat stretch, exit on a close back through KAMA (Quantum Algo)")
    for tf in ("h1", "h4"):
        B1.summarize(f"KJFzzS0pvhA_turn_{tf}", over(MK, tf, kama_sigs), f"11 markets {tf.upper()} slope turn")
        B1.summarize(f"KJFzzS0pvhA_er_{tf}", over(MK, tf, lambda B: kama_sigs(B, "turn", 0.6)), f"11 markets {tf.upper()} slope turn, ER > 0.6")
        B1.summarize(f"KJFzzS0pvhA_pb_{tf}", over(MK, tf, lambda B: kama_sigs(B, "pullback")), f"11 markets {tf.upper()} first pullback")

    say("\n== 3 Darvas box breakout, weekly, today's S&P 500 stocks (Financial Wisdom; no quality/growth/volume filter)")
    dv = darvas()
    darvas_line("NMSnIl8qqMU_all", "1996-2026", dv)
    darvas_line("NMSnIl8qqMU_2022", "2022-2026 (video's window)", dv[dv.ny >= "2022-01-01"])

    say("\n== 4 Livermore breakout (duplicate family; engine check vs the video: SPY 6.3%/yr vs 10.9%, -21% vs -55%, 15 trades)")
    for t in ("SPY", "QQQ", "IWM", "GLD", "TLT"):
        livermore(t)

    say("\n== 5 QQE cross + Connors RSI filter, buy/sell stop at EMA20 typical, 2 ATR stop, Friday exit (Trading Tact)")
    B1.summarize("3iPZbudKK9Y_video", qqe_crsi(R23.load("EURUSD", "h1"), "2013-01-01", "2023-01-01"), "EURUSD H1 2013-2022 (video's data)")
    rows = []
    for m in MK:
        rows += qqe_crsi(R23.load(m, "h1"))
    B1.summarize("3iPZbudKK9Y_all", rows, "11 markets H1 all data")

    say("\n== 6 Patrick Wieland opening range: first close outside the 9:30-9:45 box, swing trail, out 15:55 (Backtest The Hype)")
    R23.TFMIN.setdefault("m5", 5)
    for tf in ("m5", "m15"):
        for bs, lab in ((False, "stop at the breakout candle"), (True, "stop at the box")):
            rows = []
            for m in ("US100Cash", "US500Cash"):
                B = R23.load(m, tf)
                rows += wieland(B, bs)
            B1.summarize(f"h5Arf5VcVdc_{tf}_{int(bs)}", rows, f"US100 + US500 {tf.upper()} {lab}")
            if not bs and rows:
                x = pd.DataFrame(rows).sort_values("R")
                say(f"      without the 5 best days: {x.R.iloc[:-5].sum():+.1f}R total (all days {x.R.sum():+.1f}R)")

    say("\n== 7 Grid trading: buy + sell at every level, close the oldest winner, XM spread + swaps (EcoEngineering)")
    say("   (1 step = the grid size; on EURUSD 1 step = $1 per 0.01 lot)")
    grid("EURUSD", 0.0010, 2011, 2026)
    grid("USDJPY", 0.10, 2011, 2026)
    grid("GOLD", 2.0, 2021, 2026)

    say("\n== 8 Small-cap value: ETF proxies vs SPY (Ceta Research's 30-stock screen is not testable here)")
    scv()
    scv("2000-07-28", "2026-01-01")
    (OUT / "batch17_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch17_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
