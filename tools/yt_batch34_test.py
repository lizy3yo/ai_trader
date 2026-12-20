"""YouTube hunt batch 34 (plan: results/yt_hunt/batch34_PLAN.md, written before testing)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, UNIVERSE, load, stats      # noqa: E402

# reference spread (points) and long swap (points/day) at a reference price; point = 0.01
CRY = {"BTCUSD": (4000, -3220.34, 75930.0), "ETHUSD": (490, -93.43, 2235.8)}
rng = np.random.default_rng(34)


def bars(sym, tf):
    d = pd.read_csv(ROOT / f"data/{sym.lower()}_{tf}.csv", parse_dates=["time"])
    spr, swp, ref = CRY[sym]
    d["sp"] = np.maximum(d.spread.astype(float), spr * d.close / ref) * 0.01
    d["swap"] = swp * 0.01 * d.close / ref                 # price units per day per unit, long (negative)
    return d.reset_index(drop=True)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def sim_long(d, entries, stop_fn, tgt_fn=None, exit_sig=None, per=4 / 24):
    """Long trades entered at the open of bar i. Returns list of (date, R, hold_bars)."""
    o, h, l, c, sp, sw = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp", "swap"))
    out = []
    i_free = 0
    for i in entries:
        if i < i_free or i >= len(o):
            continue
        px = o[i] + sp[i]
        stop, risk = stop_fn(i, px)
        tgt = tgt_fn(i, px) if tgt_fn else None
        ex, j = None, i
        for j in range(i, len(o)):
            if l[j] <= stop:
                ex = min(stop, o[j]); break
            if tgt is not None and h[j] >= tgt:
                ex = max(tgt, o[j]); break
            if exit_sig is not None and exit_sig[j] and j + 1 < len(o):
                ex = o[j + 1]; j += 1; break
        if ex is None:
            ex = c[-1]
        days = (j - i + 1) * per
        pnl = ex - px + sw[i] * days
        out.append((d.time[i], pnl / risk, j - i + 1))
        i_free = j + 1
    return out


def pstats(T):
    res = {}
    for p, (a, z) in PERIODS.items():
        s = T[(T.date >= a) & (T.date < z)]
        res[p] = (len(s), s.R.mean() if len(s) else np.nan)
    full = T[T.date >= "2017-01-01"]
    st = stats(full.R.to_numpy(float), full.date.to_numpy())
    return res, st


def line(name, T, ctrl):
    res, st = pstats(T)
    return res, st, (f"{name}: {st.get('n', 0)} trades 2017-26, win {100 * st.get('win', np.nan):.0f}%, avg ${10 * st.get('avg', np.nan):+.2f}/tr, "
                     f"per-day t {st.get('td', np.nan):+.1f} | " + " ".join(f"{p} n {v[0]} ${10 * v[1]:+.2f}" for p, v in res.items())
                     + f" | random entries ${10 * ctrl:+.2f}/tr")


def wavetrend(d):
    ap = ((d.high + d.low + d.close) / 3).to_numpy()
    esa = ema(ap, 10)
    dd = ema(np.abs(ap - esa), 10)
    ci = (ap - esa) / (0.015 * np.where(dd > 0, dd, np.nan))
    wt1 = ema(np.nan_to_num(ci), 21)
    wt2 = pd.Series(wt1).rolling(4).mean().to_numpy()
    cross = (wt1 > wt2) & (np.r_[np.nan, wt1[:-1]] <= np.r_[np.nan, wt2[:-1]]) & (wt1 < -53)
    return np.flatnonzero(cross) + 1


def rsi(c, n):
    ch = np.diff(c, prepend=c[0])
    up, dn = wilder(np.maximum(ch, 0), n), wilder(np.maximum(-ch, 0), n)
    return 100 - 100 / (1 + up / np.where(dn > 0, dn, 1e-12))


def adx(h, l, c, n):
    pc, ph, pl = np.r_[c[0], c[:-1]], np.r_[h[0], h[:-1]], np.r_[l[0], l[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    upm, dnm = h - ph, pl - l
    pdm = np.where((upm > dnm) & (upm > 0), upm, 0.0)
    ndm = np.where((dnm > upm) & (dnm > 0), dnm, 0.0)
    atr = wilder(tr, n)
    pdi, ndi = 100 * wilder(pdm, n) / atr, 100 * wilder(ndm, n) / atr
    dx = 100 * abs(pdi - ndi) / np.where(pdi + ndi > 0, pdi + ndi, 1e-12)
    return wilder(dx, n)


def control(d, n_tr, stop_fn, tgt_fn=None, holds=None, per=4 / 24):
    """Average R of random long entries (2017+) with the same exit / holding times."""
    idx = np.flatnonzero(d.time >= "2017-01-01")
    vals = []
    for _ in range(200):
        e = np.sort(rng.choice(idx[:-30], size=max(5, n_tr), replace=False))
        if holds is not None:
            hs = rng.choice(holds, size=len(e))
            sig = np.zeros(len(d), bool)
            sig[np.minimum(e + hs - 1, len(d) - 1)] = True
            r = sim_long(d, e, stop_fn, None, sig, per)
        else:
            r = sim_long(d, e, stop_fn, tgt_fn, None, per)
        vals.append(np.mean([x[1] for x in r]))
    return float(np.mean(vals))


def scalp_stc(sym):
    M = load(sym, 5)
    c, h, l, o = M["c5"], M["h5"], M["l5"], M["o5"]
    m1, m2 = ema(c, 23), ema(c, 50)
    macd = m1 - m2

    def stoch(x, n=10):
        lo = pd.Series(x).rolling(n).min().to_numpy()
        hi = pd.Series(x).rolling(n).max().to_numpy()
        return np.where(hi > lo, 100 * (x - lo) / np.where(hi > lo, hi - lo, 1), np.nan)
    k1 = pd.Series(stoch(macd)).ewm(alpha=0.5, adjust=False).mean().to_numpy()
    stc = pd.Series(stoch(k1)).ewm(alpha=0.5, adjust=False).mean().to_numpy()
    e200 = ema(c, 200)
    ps = np.r_[np.nan, stc[:-1]]
    lng = (ps <= 25) & (stc > 25) & (c > e200)
    sht = (ps >= 75) & (stc < 75) & (c < e200)
    sp = M["sp_bar"]
    lo10 = pd.Series(l).rolling(10).min().to_numpy()
    hi10 = pd.Series(h).rolling(10).max().to_numpy()
    day = M["day5"]
    mins = M["mins5"]
    out, free = [], 0
    for i in np.flatnonzero(lng | sht):
        e = i + 1
        if e < free or e >= len(o) - 1 or mins[i] >= 16 * 60 + 50:
            continue
        d = 1 if lng[i] else -1
        px = o[e] + (sp[e] if d > 0 else 0.0)
        stop = lo10[i] if d > 0 else hi10[i] + sp[i]
        risk = (px - stop) * d
        if not np.isfinite(risk) or risk <= 0:
            continue
        tgt = px + d * 1.5 * risk
        ex, j = None, e
        for j in range(e, len(o)):
            if day[j] != day[e] or mins[j] >= 16 * 60 + 55:
                ex = o[j] + (sp[j] if d < 0 else 0.0); break
            if d > 0:
                if l[j] <= stop: ex = min(stop, o[j]); break
                if h[j] >= tgt: ex = max(tgt, o[j]); break
            else:
                if h[j] + sp[j] >= stop: ex = max(stop, o[j] + sp[j]); break
                if l[j] + sp[j] <= tgt: ex = min(tgt, o[j] + sp[j]); break
        if ex is None:
            ex = c[-1]
        out.append((pd.Timestamp(M["t5"][e]), (ex - px) * d / risk))
        free = j + 1
    return pd.DataFrame(out, columns=["date", "R"])


def main():
    L = ["HUNT BATCH 34 (dollars a trade at $10 risk; XM spread + swap)", ""]
    # 1 WaveTrend
    L.append("== fGj-kcVqMH8 WaveTrend oversold cross-up, stop 2.6% / target 8%, 4h")
    ok1 = []
    for sym in ("BTCUSD", "ETHUSD"):
        d = bars(sym, "h4")
        sfn = lambda i, px: (px * (1 - 0.026), px * 0.026)                 # noqa: E731
        tfn = lambda i, px: px * 1.08                                        # noqa: E731
        T = pd.DataFrame(sim_long(d, wavetrend(d), sfn, tfn), columns=["date", "R", "hold"])
        T = T[T.date >= "2017-01-01"]
        ctrl = control(d, len(T), sfn, tfn)
        res, st, s = line(sym, T, ctrl)
        L.append("   " + s)
        ok1.append((st.get("td", 0), res, st.get("avg", np.nan), ctrl))
    b, e = ok1
    p1 = b[0] >= 3 and all(v[1] > 0 for v in b[1].values()) and b[2] >= b[3] + 0.05 and e[2] > 0
    L.append(f"   -> {'PASS' if p1 else 'fail'}")
    # 2 RSI2 > ADX2 daily
    L.append("== wu2Ua1WczGU close > SMA50 & EMA7, RSI(2) > ADX(2), exit RSI(2) < ADX(2), daily")
    ok2 = []
    for sym in ("BTCUSD", "ETHUSD"):
        d = bars(sym, "d1")
        c, h, l = d.close.to_numpy(float), d.high.to_numpy(float), d.low.to_numpy(float)
        r2, a2 = rsi(c, 2), adx(h, l, c, 2)
        sma50 = pd.Series(c).rolling(50).mean().to_numpy()
        e7 = ema(c, 7)
        pc = np.r_[c[0], c[:-1]]
        atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(20).mean().to_numpy()
        sig = (c > sma50) & (c > e7) & (r2 > a2)
        ent = np.flatnonzero(sig & ~np.r_[False, sig[:-1]]) + 1
        ex_sig = r2 < a2
        sfn = lambda i, px, atr=atr: (px - 3 * atr[i - 1], 2 * atr[i - 1])      # noqa: E731
        T = pd.DataFrame(sim_long(d, ent, sfn, None, ex_sig, per=1.0), columns=["date", "R", "hold"])
        T = T[T.date >= "2017-01-01"]
        ctrl = control(d, len(T), sfn, None, holds=T.hold.to_numpy(), per=1.0)
        res, st, s = line(sym, T, ctrl)
        L.append("   " + s + f" | avg hold {T.hold.mean():.1f} days")
        ok2.append((st.get("td", 0), res, st.get("avg", np.nan), ctrl))
    b, e = ok2
    p2 = b[0] >= 3 and all(v[1] > 0 for v in b[1].values()) and b[2] >= b[3] + 0.05 and e[2] > 0
    L.append(f"   -> {'PASS' if p2 else 'fail'}")
    # 3 STC scalp
    L.append("== CUMGS63FbqY Schaff Trend Cycle 25/75 cross + EMA200, stop 10-bar swing, target 1.5R, 5-min")
    pool, pos = [], 0
    for sym in UNIVERSE:
        try:
            T = scalp_stc(sym)
        except FileNotFoundError:
            L.append(f"   {sym}: no data"); continue
        bld = T[(T.date >= "2017-01-01") & (T.date < "2023-01-01")]
        chk = T[(T.date >= "2023-01-01") & (T.date < "2025-01-01")]
        pos += int(len(bld) > 0 and bld.R.mean() > 0)
        pool.append(T)
        L.append(f"   {sym}: build n {len(bld)} ${10 * bld.R.mean():+.2f}/tr | check n {len(chk)} ${10 * chk.R.mean():+.2f}/tr")
    P = pd.concat(pool)
    bld = P[(P.date >= "2017-01-01") & (P.date < "2023-01-01")]
    chk = P[(P.date >= "2023-01-01") & (P.date < "2025-01-01")]
    sb = stats(bld.R.to_numpy(float), bld.date.to_numpy())
    p3 = sb.get("td", 0) >= 3 and sb.get("avg", -1) >= 0.05 and chk.R.mean() > 0 and pos >= 6
    L.append(f"   pooled build {sb.get('n')} trades ${10 * sb.get('avg', np.nan):+.2f}/tr t {sb.get('td', np.nan):+.1f}, win {100 * sb.get('win', np.nan):.0f}% | "
             f"check ${10 * chk.R.mean():+.2f}/tr | markets up in build {pos}/{len(pool)} -> {'PASS' if p3 else 'fail'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/yt_hunt/batch34_results.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
