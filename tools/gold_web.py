"""Gold strategies from GitHub / MQL5 / papers (plan: results/GOLD_WEB_PLAN.md, written before any result).

  python tools/gold_web.py   -> results/gold_web.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402

E = json.loads((ROOT / "data/gold_econ.json").read_text())
SWL, SWS = E["swap_long_points"] * E["point"], E["swap_short_points"] * E["point"]
SWAP_REF = 4070.0          # XM gold swap quoted at this price; scaled to the price at the time (as bot/backtest.py)


def load_m1(sym):
    e = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    d = d[d.time >= "2016-10-01"]
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(t=ny.dt.tz_localize(None)).dropna(subset=["t"]).drop_duplicates("t").set_index("t").sort_index()
    d["sp"] = d.spread.astype(float) * float(e["point"])
    return d[["open", "high", "low", "close", "sp"]]


def bars(m1, rule):
    g = m1.resample(rule)
    b = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(), "sp": g.sp.first(),
                      "n": g.close.count()}).dropna()
    return b[b.n >= max(1, {"5min": 3, "15min": 8, "30min": 15, "1h": 30}[rule])].drop(columns="n")


def atr(b, n=14):
    pc = b.c.shift(1)
    return pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(n).mean()


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def adx(b, n=14):
    up, dn = b.h.diff(), -b.l.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=b.index)
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=b.index)
    pc = b.c.shift(1)
    tr = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1)
    a = lambda x: x.ewm(alpha=1 / n, adjust=False).mean()
    atr_ = a(tr)
    pdi, mdi = 100 * a(pdm) / atr_, 100 * a(mdm) / atr_
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return a(dx)


def ema(x, n):
    return x.ewm(span=n, adjust=False).mean()


def roll_weights(times):
    """cumulative gold swap nights (17:00 NY rolls, Wednesday x3) at each timestamp."""
    t0, t1 = times.min().normalize() - pd.Timedelta(days=2), times.max().normalize() + pd.Timedelta(days=2)
    rolls = pd.date_range(t0 + pd.Timedelta(hours=17), t1 + pd.Timedelta(hours=17), freq="D")
    w = np.where(rolls.dayofweek >= 5, 0, np.where(rolls.dayofweek == 2, 3, 1)).astype(float)
    cw = np.r_[0, np.cumsum(w)]
    return cw[np.searchsorted(rolls.values, np.asarray(times, dtype="datetime64[ns]"), side="right")]


class BarSim:
    def __init__(self, b):
        self.o, self.h, self.l, self.c, self.sp = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "sp"))
        self.t = b.index
        self.rw = roll_weights(b.index)
        self.N = len(self.o)

    def trade(self, i, d, dist, tgt_r=None, maxbars=None, exit_cond=None, sx=1.0, cap=480):
        o, h, l, c, sp, N = self.o, self.h, self.l, self.c, self.sp * sx, self.N
        e = i + 1
        if e >= N or not np.isfinite(dist) or dist <= 0:
            return None, N
        px = o[e] + (sp[e] if d > 0 else 0.0)
        stop = px - d * dist
        tgt = px + d * tgt_r * dist if tgt_r else None
        last = min(N - 1, e + (maxbars if maxbars else cap) - 1)
        ex, xi = None, last
        for k in range(e, last + 1):
            if d > 0:
                if l[k] <= stop:
                    ex, xi = (min(stop, o[k]) if k > e else stop), k
                    break
                if tgt is not None and h[k] >= tgt:
                    ex, xi = (max(tgt, o[k]) if k > e else tgt), k
                    break
            else:
                if h[k] + sp[k] >= stop:
                    ex, xi = (max(stop, o[k] + sp[k]) if k > e else stop), k
                    break
                if tgt is not None and l[k] + sp[k] <= tgt:
                    ex, xi = (min(tgt, o[k] + sp[k]) if k > e else tgt), k
                    break
            if exit_cond is not None and exit_cond(k) and k + 1 < N:
                ex, xi = o[k + 1] + (sp[k + 1] if d < 0 else 0.0), k + 1
                break
        if ex is None:
            ex = c[last] + (sp[last] if d < 0 else 0.0)
        nights = self.rw[xi] - self.rw[e]
        pnl = (ex - px) * d + nights * (SWL if d > 0 else SWS) * px / SWAP_REF
        return pnl / dist, xi


def kalman(c, Q=1e-5, R=0.01):
    x, P = c[0], 1.0
    out = np.empty(len(c))
    for n, z in enumerate(c):
        P += Q
        K = P / (P + R)
        x += K * (z - x)
        P *= (1 - K)
        out[n] = x
    return out


def to_df(rows):
    return pd.DataFrame(rows, columns=["date", "m"])


# ------------------------------------------------------------------ strategies
def g1_g2(m1, sx):
    b = bars(m1, "15min")
    c = b.c
    k = pd.Series(kalman(c.to_numpy()), index=b.index)
    slope = k - k.shift(2)
    lr = np.log(c).diff()
    vol = lr.rolling(20).std()
    trend = vol > vol.rolling(100).mean()
    A = atr(b)
    ADX, R14 = adx(b), rsi(c, 14)
    gap = c - k
    z = gap / gap.rolling(20).std()
    above5 = (c > k).astype(int).rolling(5).sum() == 5
    below5 = (c < k).astype(int).rolling(5).sum() == 5
    h1 = bars(m1, "1h")
    h1e = (h1.c < ema(h1.c, 50)).rename("h1short")
    h1e.index = h1e.index + pd.Timedelta(hours=1)                    # known when the hour has closed
    avail = pd.merge_asof(pd.DataFrame({"t": b.index + pd.Timedelta(minutes=15)}), h1e.reset_index().rename(columns={"t": "t"}),
                          left_on="t", right_on=h1e.index.name or "index", direction="backward") if False else None
    hs = h1e.reindex(b.index + pd.Timedelta(minutes=15), method="ffill").to_numpy()
    utc = pd.DatetimeIndex(b.index).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
    hr = (utc + pd.Timedelta(minutes=15)).hour.to_numpy()
    okhr = np.isin(hr, [1, 2, 3, 4, 7, 8, 10, 11, 12, 15, 16, 17, 18, 19, 20, 21, 22, 23]) & ~pd.isna(utc)
    S = BarSim(b)
    Av, tr_, ad, rs, zz, sl, a5, b5 = (x.to_numpy() for x in (A, trend, ADX, R14, z, slope, above5, below5))
    out1, i, cool = [], 120, -1
    while i < S.N - 2:
        sig = 0
        if okhr[i] and i > cool and np.isfinite(Av[i]):
            if tr_[i]:
                if ad[i] >= 17 and a5[i] and sl[i] > 0:
                    sig = 1
                elif ad[i] >= 17 and b5[i] and sl[i] < 0:
                    sig = -1
            else:
                if zz[i] < -2 and rs[i] < 42:
                    sig = 1
                elif zz[i] > 2 and rs[i] > 65:
                    sig = -1
            if sig < 0 and not (hs[i] is True or hs[i] == 1.0):
                sig = 0
        if sig:
            r, xi = S.trade(i, sig, 1.5 * Av[i], tgt_r=2.0, sx=sx)
            if r is not None:
                out1.append((b.index[i + 1].normalize(), r))
            cool, i = xi + 2, xi + 1
            continue
        i += 1
    # G2 squeeze breakout
    pct20 = A.rolling(100).quantile(0.2)
    flat = (k - k.shift(10)).abs() < 0.5 * A
    coil = ((A <= pct20) & flat).astype(int).rolling(5).max() == 1
    expand = A > A.shift(5)
    hh, ll = b.h.shift(1).rolling(20).max(), b.l.shift(1).rolling(20).min()
    co, ex_, H, L = coil.to_numpy(), expand.to_numpy(), hh.to_numpy(), ll.to_numpy()
    cv = c.to_numpy()
    out2, i = [], 120
    while i < S.N - 2:
        sig = 0
        if co[i] and ex_[i] and np.isfinite(Av[i]):
            sig = 1 if cv[i] > H[i] else (-1 if cv[i] < L[i] else 0)
        if sig:
            r, xi = S.trade(i, sig, 1.5 * Av[i], tgt_r=2.0, sx=sx)
            if r is not None:
                out2.append((b.index[i + 1].normalize(), r))
            i = xi + 1
            continue
        i += 1
    return to_df(out1), to_df(out2)


def g3(m1, sx, baseline=False):
    b = bars(m1, "1h")
    c = b.c
    A, ADX = atr(b), adx(b)
    e200 = ema(c, 200)
    macd = ema(c, 12) - ema(c, 26)
    sig9 = ema(macd, 9)
    lo, hi = b.l.rolling(14).min(), b.h.rolling(14).max()
    K = 100 * (c - lo) / (hi - lo)
    D = K.rolling(3).mean()
    e9, e21 = ema(c, 9), ema(c, 21)
    cross = lambda a, b_: (a > b_) & (a.shift(1) <= b_.shift(1))
    trig = cross(macd, sig9) | (cross(K, D) & (K < 60)) | cross(e9, e21)
    filt = (c.shift(1) > e200.shift(1)) & (ADX >= 20)
    entry = (trig & filt).to_numpy()
    S = BarSim(b)
    Av = A.to_numpy()
    out, i = [], 210
    while i < S.N - 2:
        go = (i % 7 == 0) if baseline else entry[i]
        if go and np.isfinite(Av[i]):
            r, xi = S.trade(i, 1, 1.25 * Av[i], tgt_r=6 / 1.25, maxbars=60, sx=sx)
            if r is not None:
                out.append((b.index[i + 1].normalize(), r))
            if not baseline:
                i = xi + 1
                continue
        i += 1
    return to_df(out)


def g4(m1, sx):
    b = bars(m1, "5min")
    c = b.c
    sma, sd = c.rolling(50).mean(), c.rolling(50).std()
    z = (c - sma) / sd
    A, ADX = atr(b), adx(b)
    am = A.rolling(50).mean()
    cond = ((z.abs() >= 2.2) & (z.abs() < z.abs().shift(1)) & (ADX <= 22) & (A >= 0.4 * am) & (A <= 2 * am)
            & (sd >= 3 * b.sp) & ((c - sma).abs() >= 4 * b.sp)).to_numpy()
    zv, cv, sv, Av = z.to_numpy(), c.to_numpy(), sma.to_numpy(), A.to_numpy()
    S = BarSim(b)
    out, i = [], 120
    while i < S.N - 2:
        if cond[i] and np.isfinite(Av[i]):
            d = -1 if zv[i] > 0 else 1
            ec = lambda k, d=d: ((cv[k] - sv[k]) * d >= 0) or abs(zv[k]) < 0.2
            r, xi = S.trade(i, d, max(2.5 * Av[i], 8.0), maxbars=40, exit_cond=ec, sx=sx)
            if r is not None:
                out.append((b.index[i + 1].normalize(), r))
            i = xi + 1
            continue
        i += 1
    return to_df(out)


class MinSim:
    def __init__(self, m1):
        self.t = m1.index.values
        self.o, self.h, self.l, self.c, self.sp = (m1[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))

    def idx(self, ts):
        return int(np.searchsorted(self.t, np.datetime64(ts)))

    def window(self, e, x, d, dist, sx=1.0):
        if x <= e or e >= len(self.o) or not np.isfinite(dist) or dist <= 0:
            return None
        sp = self.sp
        px = self.o[e] + (sp[e] * sx if d > 0 else 0.0)
        stop = px - d * dist
        if d > 0:
            hit = np.flatnonzero(self.l[e:x + 1] <= stop)
        else:
            hit = np.flatnonzero(self.h[e:x + 1] + sp[e:x + 1] * sx >= stop)
        if len(hit):
            k = e + hit[0]
            ex = (min(stop, self.o[k]) if d > 0 else max(stop, self.o[k] + sp[k] * sx)) if k > e else stop
            xt = k
        else:
            ex = self.c[x] + (sp[x] * sx if d < 0 else 0.0)
            xt = x
        nights = roll_weights(pd.DatetimeIndex([self.t[e], self.t[xt]]))
        pnl = (ex - px) * d + (nights[1] - nights[0]) * (SWL if d > 0 else SWS) * px / SWAP_REF
        return pnl / dist


def daily_level(m1, hhmm):
    """close of the last minute before hh:mm NY each day."""
    s = m1.close[m1.index.strftime("%H:%M") < hhmm]
    return s.groupby(s.index.normalize()).last()


def g5(m1, spx, sx, baseline=False):
    sc = daily_level(spx, "16:00")
    r = sc.pct_change()
    thr = r.shift(1).rolling(250).quantile(0.05)
    days = r.index if baseline else r.index[(r <= thr).to_numpy()]
    h1a = atr(bars(m1, "1h"))
    M = MinSim(m1)
    out = []
    for d0 in days:
        if d0.dayofweek >= 4 and not baseline:
            pass
        e, x = M.idx(d0 + pd.Timedelta(hours=16)), M.idx(d0 + pd.Timedelta(hours=20)) - 1
        if e >= len(M.t) or pd.Timestamp(M.t[e]).normalize() != d0:
            continue
        a = h1a[:d0 + pd.Timedelta(hours=15)].iloc[-1] if len(h1a[:d0 + pd.Timedelta(hours=15)]) else np.nan
        res = M.window(e, x, 1, a, sx)
        if res is not None:
            out.append((d0, res))
    return to_df(out)


def g6(m1, sx):
    a30 = atr(bars(m1, "30min"))
    p1300, p1330 = daily_level(m1, "13:00"), daily_level(m1, "13:30")
    M = MinSim(m1)
    out = []
    prev = p1330.shift(1)
    for d0 in p1300.index:
        if d0.dayofweek >= 5 or not np.isfinite(prev.get(d0, np.nan)):
            continue
        mv = p1300[d0] - prev[d0]
        if mv == 0:
            continue
        e, x = M.idx(d0 + pd.Timedelta(hours=13)), M.idx(d0 + pd.Timedelta(hours=13, minutes=30)) - 1
        if e >= len(M.t) or pd.Timestamp(M.t[e]).normalize() != d0:
            continue
        a = a30[:d0 + pd.Timedelta(hours=12, minutes=30)]
        res = M.window(e, x, 1 if mv > 0 else -1, 1.5 * a.iloc[-1] if len(a) else np.nan, sx)
        if res is not None:
            out.append((d0, res))
    return to_df(out)


def g7(m1, sx):
    lon = m1.copy()
    lt = pd.DatetimeIndex(lon.index).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("Europe/London")
    lon = lon.assign(lont=lt.tz_localize(None)).dropna(subset=["lont"])
    first = lon[(lon.lont.dt.hour == 8)]
    g = first.groupby(first.lont.dt.normalize())
    fr = pd.DataFrame({"rng": g.high.max() - g.low.min(), "dir": g.close.last() - g.open.first(), "n": g.close.count()})
    fr = fr[fr.n >= 50]
    avg = fr.rng.shift(1).rolling(20).mean()
    M = MinSim(m1)
    tny = pd.Series(lon.index, index=lon.lont.values)
    out = []
    for d0, row in fr[(fr.rng >= 1.16 * avg)].iterrows():
        try:
            e_ny = tny[d0 + pd.Timedelta(hours=9)]
            x_ny = tny[d0 + pd.Timedelta(hours=12, minutes=59)]
        except KeyError:
            continue
        if isinstance(e_ny, pd.Series) or isinstance(x_ny, pd.Series) or row.dir == 0:
            continue
        e, x = M.idx(e_ny), M.idx(x_ny)
        res = M.window(e, x, -1 if row.dir > 0 else 1, row.rng, sx)
        if res is not None:
            out.append((d0, res))
    return to_df(out)


def g8(m1, sx, start_hour=18):
    h1a = atr(bars(m1, "1h"))
    M = MinSim(m1)
    out = []
    for d0 in pd.date_range("2016-12-01", m1.index.max().normalize(), freq="D"):
        if d0.dayofweek > 3:
            continue
        e = M.idx(d0 + pd.Timedelta(hours=start_hour))
        x = M.idx(d0 + pd.Timedelta(hours=start_hour + 9)) - 1
        if e >= len(M.t) or x <= e or (pd.Timestamp(M.t[e]) - (d0 + pd.Timedelta(hours=start_hour))) > pd.Timedelta(minutes=5):
            continue
        a = h1a[:d0 + pd.Timedelta(hours=start_hour - 1)]
        res = M.window(e, x, 1, 2 * a.iloc[-1] if len(a) else np.nan, sx)
        if res is not None:
            out.append((d0, res))
    return to_df(out)


# ------------------------------------------------------------------ report
def judge(name, t, t2, base=None):
    t, t2 = t[t.date >= "2017-01-01"], t2[t2.date >= "2017-01-01"]
    if len(t) < 30:
        return f"{name}: only {len(t)} trades"
    s = stats(t.m.to_numpy(float), t.date.to_numpy())
    per = {p: t[(t.date >= a) & (t.date < b)].m.mean() for p, (a, b) in PERIODS.items()}
    mo = t.date.dt.to_period("M").nunique()
    ok = all(np.isfinite(v) and v > 0 for v in per.values()) and s["td"] >= 2.5 and t2.m.mean() > 0
    extra = ""
    if base is not None:
        base = base[base.date >= "2017-01-01"]
        bp = {p: base[(base.date >= a) & (base.date < b)].m.mean() for p, (a, b) in PERIODS.items()}
        beat = all(per[p] > bp[p] for p in per)
        ok = ok and beat
        extra = " | random-long baseline " + " ".join(f"{p} {v:+.3f}" for p, v in bp.items()) + (" (beats it)" if beat else " (does NOT beat it)")
    return (f"{name}: {s['n']} trades ({s['n'] / mo:.1f}/month) win {100 * s['win']:.0f}% avg {s['avg']:+.3f}R t {s['td']:+.1f} | "
            f"build {per['build']:+.3f} check {per['check']:+.3f} exam {per['exam']:+.3f} | double spread {t2.m.mean():+.3f}{extra}"
            f" -> {'PASS' if ok else 'fail'}")


def main():
    m1 = load_m1("GOLD")
    spx = load_m1("US500Cash")
    L = []
    a1, a2 = g1_g2(m1, 1.0)
    b1, b2 = g1_g2(m1, 2.0)
    L.append(judge("G1 Kalman regime 15m", a1, b1))
    L.append(judge("G2 Squeeze breakout 15m", a2, b2))
    print("\n".join(L), flush=True)
    L.append(judge("G3 Trend follow 1h (long)", g3(m1, 1.0), g3(m1, 2.0), base=g3(m1, 1.0, baseline=True)))
    print(L[-1], flush=True)
    L.append(judge("G4 Cost-gated stretch fade 5m", g4(m1, 1.0), g4(m1, 2.0)))
    print(L[-1], flush=True)
    L.append(judge("G5 Flight to gold after S&P crash (long)", g5(m1, spx, 1.0), g5(m1, spx, 2.0), base=g5(m1, spx, 1.0, baseline=True)))
    print(L[-1], flush=True)
    L.append(judge("G6 Momentum into COMEX settle 13:00-13:30", g6(m1, 1.0), g6(m1, 2.0)))
    print(L[-1], flush=True)
    L.append(judge("G7 London first-hour fade", g7(m1, 1.0), g7(m1, 2.0)))
    print(L[-1], flush=True)
    base8 = pd.concat([g8(m1, 1.0, h) for h in (0, 3, 6, 9, 12)])
    L.append(judge("G8 Evening long 18:00-03:00 Mon-Thu (long)", g8(m1, 1.0), g8(m1, 2.0), base=base8))
    print(L[-1], flush=True)
    txt = "\n".join(L)
    (ROOT / "results/gold_web.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
