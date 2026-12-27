"""Round 153: the 20/50 entry on every other strategy. Plan: results/ROUND153_PLAN.md
    python tools/round153.py SYM  -> results/round153/SYM.pkl (every red candle + close past its wick, R at 2 / 3 / 5, one column per line and condition)"""
import json, pickle, sys, types
from pathlib import Path

SYM = sys.argv[1]
HOLD = float(sys.argv[2]) if len(sys.argv) > 2 else .5
NB = "nb" in sys.argv                                                  # read now: round 143 replaces sys.argv
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import round143 as R  # noqa: E402

V, U, Q, F = R.V, R.U, R.Q, R.F
V.FILE = f"data/m1/{SYM.lower()}_m1.csv"
_econ = json.loads((V.ROOT / f"data/{SYM.lower()}_econ.json").read_text())
V.json = types.SimpleNamespace(loads=lambda _: _econ)
OUT = V.ROOT / "results/round153"
_vol, _load = {}, V.R6.load_min


def _keep(sym):                                                        # the engine drops the tick volume, keep it
    z = _load(sym)
    _vol["t"], _vol["v"] = z["t"], z["v"]
    return z


V.R6.load_min = _keep
last = R.last
S = pd.Series
PAIRS = ((5, 10), (8, 13), (8, 21), (9, 21), (10, 20), (10, 50), (12, 26), (13, 21), (13, 34), (20, 50), (21, 55), (20, 100), (20, 200), (34, 89), (50, 100), (50, 200), (100, 200))
ema = lambda x, n: S(x).ewm(span=n, adjust=False).mean().to_numpy()  # noqa: E731
sma = lambda x, n: S(x).rolling(n).mean().to_numpy()  # noqa: E731
mx = lambda x, n: S(x).rolling(n).max().to_numpy()  # noqa: E731
mn = lambda x, n: S(x).rolling(n).min().to_numpy()  # noqa: E731
wild = lambda x, n: S(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()  # noqa: E731
wma = lambda x, n: np.convolve(np.nan_to_num(x), np.arange(n, 0, -1) / (n * (n + 1) / 2))[:len(x)]  # noqa: E731
sh = lambda x, k=1: np.r_[np.full(k, np.nan), x[:-k]]  # noqa: E731
within = lambda v, n: S(v.astype(float)).rolling(n, min_periods=1).max().to_numpy() > 0  # noqa: E731


def swing_known(h, k=3):
    """price and bar of the last two swing highs known at the close of each bar"""
    w = np.lib.stride_tricks.sliding_window_view(h, 2 * k + 1)
    i = np.flatnonzero((w[:, k] > w[:, :k].max(1)) & (w[:, k] >= w[:, k + 1:].max(1))) + k
    c = np.searchsorted(i + k, np.arange(len(h)), "right")
    a, b = i[np.maximum(c - 1, 0)], i[np.maximum(c - 2, 0)]
    ok = c >= 2
    return np.where(ok, h[a], np.nan), np.where(ok, h[b], np.nan), a, b


def supertrend(h, l, c, at, k=3):
    mid, line, up, n = (h + l) / 2, np.full(len(c), np.nan), np.ones(len(c), bool), len(c)
    lo, hi, H, LL, C, A = (mid - k * at).tolist(), (mid + k * at).tolist(), h, l, c.tolist(), at
    fl, fu, u = -1e18, 1e18, True
    for i in range(20, n):
        fl = max(lo[i], fl) if C[i - 1] > fl else lo[i]
        fu = min(hi[i], fu) if C[i - 1] < fu else hi[i]
        u = (C[i] >= fl) if u else (C[i] > fu)
        up[i], line[i] = u, fl if u else fu
    return up, line


def sar(h, l):
    H, L_, n = h.tolist(), l.tolist(), len(h)
    s, up = np.empty(n), np.ones(n, bool)
    u, ep, af, p = True, H[0], .02, L_[0]
    for i in range(n):
        p += af * (ep - p)
        if u:
            if i > 1:
                p = min(p, L_[i - 1], L_[i - 2])
            if L_[i] < p:
                u, p, ep, af = False, ep, L_[i], .02
            elif H[i] > ep:
                ep, af = H[i], min(af + .02, .2)
        else:
            if i > 1:
                p = max(p, H[i - 1], H[i - 2])
            if H[i] > p:
                u, p, ep, af = True, ep, H[i], .02
            elif L_[i] < ep:
                ep, af = L_[i], min(af + .02, .2)
        s[i], up[i] = p, u
    return up, s


def kama(c, n=20):
    er = np.abs(c - sh(c, n)) / S(np.abs(np.diff(c, prepend=c[0]))).rolling(n).sum().to_numpy()
    k = (np.nan_to_num(er) * (2 / 3 - 2 / 31) + 2 / 31) ** 2
    out, p = np.empty(len(c)), c[0]
    for i, (x, a) in enumerate(zip(c.tolist(), k.tolist())):
        p += a * (x - p)
        out[i] = p
    return out


def daily(m):
    """per trading day (17:00 New York): price levels known when the day starts, and the minute the day starts"""
    ny = pd.DatetimeIndex(m.t)
    D = (ny + pd.Timedelta(hours=7)).normalize()
    s = np.flatnonzero(np.r_[True, D[1:] != D[:-1]])
    e = np.r_[s[1:], m.n]
    ok = e - s >= 600
    H, L, C, O = np.maximum.reduceat(m.h, s), np.minimum.reduceat(m.l, s), m.c[e - 1], m.o[s]
    poc, vah, val = np.full((3, len(s)), np.nan)
    p = (m.h + m.l + m.c) / 3
    for k, (a, b) in enumerate(zip(s, e)):
        if ok[k] and H[k] > L[k]:
            v, g = np.histogram(p[a:b], 50, (L[k], H[k]), weights=m.v[a:b])
            c = (g[1:] + g[:-1]) / 2
            i = j = int(v.argmax())
            poc[k], t = c[i], v[i]
            while t < .7 * v.sum():
                x, y = v[i - 1] if i else -1, v[j + 1] if j < 49 else -1
                if x >= y:
                    i -= 1
                    t += x
                else:
                    j += 1
                    t += y
            vah[k], val[k] = g[j + 1], g[i]
    d = pd.DataFrame(dict(H=H, L=L, C=C, O=O, poc=poc, vah=vah, val=val, day=D[s], start=s))[ok].reset_index(drop=True)
    d["rng"] = d.H - d.L
    pv = (d.H + d.L + d.C) / 3
    tr = np.fmax(d.H, d.C.shift()) - np.fmin(d.L, d.C.shift())
    k = pd.DataFrame(dict(pH=d.H, pL=d.L, pC=d.C, pO=d.O, poc=d.poc, vah=d.vah, val=d.val, P=pv, R1=2 * pv - d.L, S1=2 * pv - d.H, D20=S(ema(d.C, 20)), D50=S(ema(d.C, 50)), D200=S(ema(d.C, 200)),
                          m20=d.C - d.C.shift(20), m250=d.C - d.C.shift(250), quiet=(d.rng < d.rng.rolling(20).median()).astype(float), inside=((d.H < d.H.shift()) & (d.L > d.L.shift())).astype(float),
                          nr7=(d.rng <= d.rng.rolling(7).min()).astype(float), hot=(tr.rolling(14).mean() > tr.rolling(100).median()).astype(float), hh=d.H.rolling(250).max())).shift(1)
    k["O"], k["start"], k["day"] = d.O, d.start, d.day
    wk = k.day.dt.to_period("W")
    k["wO"], k["mO"] = k.groupby(wk).O.transform("first"), k.groupby(k.day.dt.to_period("M")).O.transform("first")
    return k


def main():
    W = U.World(SYM)
    m, B4 = W.m, W.B4
    q = np.searchsorted(_vol["t"], m.t)
    assert (_vol["t"][q] == m.t).all()
    m.v = _vol["v"][q]
    K = daily(m)
    ny = pd.DatetimeIndex(m.t)
    hm = (ny.hour * 60 + ny.minute).to_numpy()
    dk = np.searchsorted(K.start.to_numpy(), np.arange(m.n), "right") - 1                 # trading day of each minute
    typ = (m.h + m.l + m.c) / 3
    vw = {}
    for name, key in (("VWAP", dk), ("WVWAP", pd.factorize(K.day.dt.to_period("W").astype(str))[0][np.maximum(dk, 0)])):
        st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        g = np.repeat(np.arange(len(st)), np.diff(np.r_[st, m.n]))
        pv, v = np.cumsum(typ * m.v), np.cumsum(m.v)
        a, b = np.r_[0, pv][st][g], np.r_[0, v][st][g]
        vw[name] = (pv - a) / np.maximum(v - b, 1)
    rngs = {}
    for name, a, b in (("LON", 180, 240), ("NYO", 570, 600)):                              # opening ranges: 3:00-4:00 and 9:30-10:00 New York
        q = np.flatnonzero((hm >= a) & (hm < b))
        x = pd.DataFrame(dict(k=dk[q], h=m.h[q], l=m.l[q])).groupby("k").agg(h=("h", "max"), l=("l", "min"))
        x = x.reindex(np.arange(len(K)))
        good = (hm >= b) & (hm < 17 * 60) & (dk >= 0)
        rngs[name] = [np.where(good, x[c].to_numpy()[np.maximum(dk, 0)], np.nan) for c in ("h", "l")]
    side = np.sign(B4["C"] - B4["E"][200])
    H1 = U.bars(m, 60, 20)
    s4, s1 = U.structure(B4["H"], B4["L"]), U.structure(H1["H"], H1["L"])
    o4 = m.o[B4["cut"]]
    d4 = dk[B4["cut"]]
    f4 = S(np.where(np.r_[True, d4[1:] != d4[:-1]], np.sign(B4["C"] - o4), np.nan)).groupby(d4).ffill().to_numpy()    # first 4h candle of the day, once closed
    rows = []
    for tf, mins in (("15m", 15), ("30m", 30), ("1h", 60)):
        b = W.low(tf)
        n, end, at, k4 = b["nb"], b["end"], b["atr"], b["k4"]
        k1 = np.searchsorted(H1["end"], end, "right") - 1
        le = np.minimum(end, m.n) - 1                                                        # last minute of each candle
        dd = np.maximum(dk[le], 0)
        O, vol = m.o[b["cut"]], np.add.reduceat(m.v, b["cut"])
        ok = b["ok"] & (np.arange(n) < n - 1) & (end < m.n - 1)
        for d in (1, -1):
            tn = lambda hi, lo: hi if d > 0 else -lo  # noqa: E731  (a high for buys is a low for sells)
            o, c, h, l = d * O, d * b["C"], tn(b["H"], b["L"]), tn(b["L"], b["H"])
            bot, red = np.minimum(o, c), c < o
            conf = R.bk(red) & (c > o) & (c > R.bk(h))
            cand = np.flatnonzero(ok & conf)
            E = {q: d * v for q, v in b["E"].items()}
            get = lambda q: E[q] if q in E else ema(c, q)  # noqa: E731
            day = lambda q: d * K[q].to_numpy()[dd]  # noqa: E731
            up_, st_ = supertrend(h, l, c, at)
            su_, sa_ = sar(h, l)
            m20, sd = sma(c, 20), S(c).rolling(20).std().to_numpy()
            ten, kij = (mx(h, 9) + mn(l, 9)) / 2, (mx(h, 26) + mn(l, 26)) / 2
            sA, sB = sh((ten + kij) / 2, 26), sh((mx(h, 52) + mn(l, 52)) / 2, 26)
            two = {f"EMA {a}/{z}": (get(a), get(z)) for a, z in PAIRS} | {f"SMA {a}/{z}": (sma(c, a), sma(c, z)) for a, z in ((10, 20), (20, 50), (50, 200))}
            two |= {"Ichimoku tenkan/kijun": (ten, kij), "Ichimoku kijun/cloud": (kij, np.fmin(sA, sB))}
            band = {"Ichimoku cloud": (np.fmax(sA, sB), np.fmin(sA, sB)), "Bollinger middle": (m20, m20 - 2 * sd), "Keltner middle": (E[20], E[20] - 2 * at), "Donchian middle": ((mx(h, 20) + mn(l, 20)) / 2, sh(mn(l, 20))),
                    "SuperTrend": (np.where(up_, st_, np.nan) + HOLD * at, np.where(up_, st_, np.nan)), "Parabolic SAR": (np.where(su_, sa_, np.nan) + HOLD * at, np.where(su_, sa_, np.nan))}
            r0 = np.searchsorted(K.start.to_numpy(), b["cut"], "right") - 1
            one = {"SMA 50": sma(c, 50), "SMA 200": sma(c, 200), "WMA 20": wma(c, 20), "Hull 55": wma(2 * wma(c, 27) - wma(c, 55), 7), "DEMA 50": 2 * get(50) - ema(get(50), 50), "KAMA 20": kama(c), "VWMA 20": S(c * vol).rolling(20).sum().to_numpy() / S(vol).rolling(20).sum().to_numpy(),
                   "Regression 50": 3 * wma(c, 50) - 2 * sma(c, 50), "VWAP day": d * vw["VWAP"][le], "VWAP week": d * vw["WVWAP"][le],
                   "POC yesterday": day("poc"), "Value area": day("vah" if d > 0 else "val"), "Value area far": day("val" if d > 0 else "vah"), "Pivot": day("P"), "Pivot R1/S1": day("R1" if d > 0 else "S1"), "Pivot S1/R1": day("S1" if d > 0 else "R1"),
                   "Day open": day("O"), "Week open": day("wO"), "Month open": day("mO"), "Yesterday close": day("pC"), "Daily 20 EMA": day("D20"), "Daily 50 EMA": day("D50"),
                   "4h 20 EMA": d * B4["E"][20][k4], "4h 50 EMA": d * B4["E"][50][k4], "London range": d * rngs["LON"][0 if d > 0 else 1][le], "New York range": d * rngs["NYO"][0 if d > 0 else 1][le]}
            if mins < 60:
                one |= {"1h 20 EMA": d * H1["E"][20][k1], "1h 50 EMA": d * H1["E"][50][k1]}
            if NB:                                   # neighbours of the 50 average only
                two, band, one = {}, {}, {f"{k} {N}": f(c, N) for k, f in (("SMA", sma), ("EMA", ema)) for N in (20, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 100)}
            for N in (20, 55, 100):                                                          # price closed past the highest high of N candles: that old high is the line
                hh = sh(mx(h, N))
                z = c > hh
                z &= ~within(R.bk(z), 5)
                one[f"Breakout {N} retest"] = S(np.where(z, hh, np.nan)).ffill().to_numpy()
            l1, l2, i1, i2 = swing_known(-l)
            l1, l2 = -l1, -l2
            sl = (l1 - l2) / np.maximum(i1 - i2, 1)
            one["Trendline"] = np.where(l1 > l2, l1 + sl * (np.arange(n) - i1), np.nan)
            G = {"NONE": np.ones(n, bool)}
            with np.errstate(invalid="ignore"):
                for name, (f, w) in two.items():
                    up = f > w
                    x, off = last(R.Z.T.S.X.crosses(up) & b["ok"]), last(~up)
                    away, part = last(up & (bot > f)), last(bot < w)
                    G[name] = (x >= 0) & (off <= x) & (np.arange(n) - 1 > x) & (R.bk(away, 2) >= x) & (part <= x) & R.bk(bot <= f)
                for name, (f, w) in (band | {q: (f, f - HOLD * at) for q, f in one.items()}).items():
                    a, z = bot > f, (bot < w) | ~np.isfinite(f)
                    G[name] = (R.bk(last(a), 2) > last(z)) & R.bk(bot <= f)
                df = np.diff(c, prepend=c[0])
                rsi = lambda q: 100 - 100 / (1 + wild(np.maximum(df, 0), q) / np.maximum(wild(np.maximum(-df, 0), q), 1e-12))  # noqa: E731
                r14, r2 = rsi(14), rsi(2)
                sk = sma(100 * (c - mn(l, 14)) / np.maximum(mx(h, 14) - mn(l, 14), 1e-12), 3)
                tp = (h + l + c) / 3
                cci = (tp - sma(tp, 20)) / (.015 * S(np.abs(tp - sma(tp, 20))).rolling(20).mean().to_numpy())
                mac = ema(c, 12) - ema(c, 26)
                sig = ema(mac, 9)
                um, dm = np.maximum(h - sh(h), 0), np.maximum(sh(l) - l, 0)
                um, dm = np.where(um > dm, um, 0), np.where(dm > um, dm, 0)
                pi, mi = wild(np.nan_to_num(um), 14), wild(np.nan_to_num(dm), 14)
                adx = wild(100 * np.abs(pi - mi) / np.maximum(pi + mi, 1e-12), 14)
                hc = (o + h + l + c) / 4
                ho = S((sh(o) + sh(c)) / 2).ewm(alpha=.5, adjust=False).mean().to_numpy()
                bw = 4 * sd / at
                low5 = lambda v: within(v, 5)  # noqa: E731
                h1, h2, _, _ = swing_known(h)
                body = np.abs(c - o)
                today = np.r_[True, r0[1:] != r0[:-1]]
                g = np.cumsum(today)
                dlow, dhigh = S(l).groupby(g).cummin().to_numpy(), S(h).groupby(g).cummax().to_numpy()
                lon, nyo = d * rngs["LON"][0 if d > 0 else 1][le], d * rngs["NYO"][0 if d > 0 else 1][le]
                X = {"RSI above 50": r14 > 50, "RSI dipped under 40": low5(r14 < 40), "RSI(2) under 10": R.bk(r2 < 10), "Stochastic was under 20": low5(sk < 20), "CCI was under -100": low5(cci < -100), "MACD above signal": mac > sig, "MACD above 0": mac > 0,
                     "MACD histogram rising": (mac - sig) > sh(mac - sig), "ADX over 25": adx > 25, "ADX under 20": adx < 20, "DMI with you": pi > mi, "SuperTrend with you": up_, "SAR with you": su_, "Heikin Ashi with you": hc > ho, "Above the cloud": c > np.fmax(sA, sB),
                     "Touched the lower band": low5(l < m20 - 2 * sd), "Broke the upper band": within(c > m20 + 2 * sd, 20), "Squeeze": within(bw <= mn(bw, 100) * 1.15, 10), "20-candle breakout": within(c > sh(mx(h, 20)), 20), "55-candle breakout": within(c > sh(mx(h, 55)), 20),
                     "Past yesterday's high": dhigh > day("pH" if d > 0 else "pL"), "Swept a swing low": within((l < sh(l1)) & (c > sh(l1)), 10), "Swept yesterday's low": dlow < day("pL" if d > 0 else "pH"), "Swept a 20-candle low": within((l < sh(mn(l, 20))) & (c > sh(mn(l, 20))), 10),
                     "Higher highs and lows": (h1 > h2) & (l1 > l2), "1h higher highs and lows": s1[k1] == d, "4h higher highs and lows": s4[k4] == d, "RSI divergence": (mn(l, 10) < sh(mn(l, 30), 10)) & (mn(r14, 10) > sh(mn(r14, 30), 10)), "Big candle before": within((c - o) > 1.5 * at, 10),
                     "High volume entry": vol > 1.5 * sma(vol, 20), "Low volume pullback": R.bk(vol < .8 * sma(vol, 20)), "Outside bar": l < sh(l), "Hammer pullback": R.bk((np.minimum(o, c) - l) > 1.5 * body), "Inside bar pullback": R.bk((h < sh(h)) & (l > sh(l))),
                     "Three red candles": R.bk(red & R.bk(red) & R.bk(red, 2)), "Strong entry candle": body > .7 * at, "Above day open": c > day("O"), "Above week open": c > day("wO"), "Above daily 50 EMA": day("pC") > day("D50"), "Above daily 200 EMA": day("pC") > day("D200"),
                     "20-day momentum": day("m20") > 0, "12-month momentum": day("m250") > 0, "Yesterday with you": day("pC") > day("pO"), "Yesterday quiet": K.quiet.to_numpy()[dd] == 1, "Yesterday inside day": K.inside.to_numpy()[dd] == 1, "Yesterday NR7": K.nr7.to_numpy()[dd] == 1, "Hot market": K.hot.to_numpy()[dd] == 1,
                     "Above VWAP": c > d * vw["VWAP"][le], "Above POC": c > day("poc"), "London range broken": c > lon, "New York range broken": c > nyo, "First 4h candle with you": f4[k4] == d}
            tr4 = (side == d)[k4] & (d * (B4["E"][20] - B4["E"][50])[k4] > 0)
            nx = np.r_[F.next_true(side != d), B4["nb"]]
            f0 = {("L:" + q): v[cand] for q, v in G.items()} | {("C:" + q): np.asarray(v, bool)[cand] for q, v in X.items()}
            res = []
            for i in cand:
                j = int(end[i])
                px = m.o[j] + (m.sp[j] if d > 0 else 0)
                dist = max((px - (b["L"][i] - at[i])) if d > 0 else (b["H"][i] + at[i] - px), .5 * at[i])
                cap = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1)
                if tr4[i]:
                    cap = min(cap, max(int(np.r_[B4["end"], m.n - 1][nx[min(k4[i] + 1, B4["nb"])]]), j + 1))
                r = dict(tf=tf, i=int(i), d=d, j=j, dist=dist, tr=bool(tr4[i]), hr=int(ny[j].hour), y=int(ny[j].year))
                for q in (2, 3, 5):
                    r[f"r{q}"], r[f"x{q}"] = Q.trade(m, j, px, d, dist, cap, q, ("", None, None))
                res.append(r)
            rows.append(pd.concat([pd.DataFrame(res), pd.DataFrame(f0)], axis=1))
        print(SYM, tf, sum(len(x) for x in rows), flush=True)
    T = pd.concat(rows, ignore_index=True)
    for c_ in [q for q in T.columns if q[:2] in ("L:", "C:")]:
        T[c_] = T[c_].fillna(False).astype(bool)
    T["t"] = m.t[T.j]
    name = SYM + ("" if HOLD == .5 else f"_{HOLD}") + ("_nb" if NB else "")
    pickle.dump(T.sort_values(["tf", "j"], kind="stable").reset_index(drop=True), open(OUT / f"{name}.pkl", "wb"))


if __name__ == "__main__":
    main()
