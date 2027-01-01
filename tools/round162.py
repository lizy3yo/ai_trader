"""Round 162: the exact 20/50 rule on every market and chart. Plan: results/ROUND162_PLAN.md
    python tools/round162.py SYM [SYM ...]   -> results/round162/<sym>.pkl (every signal with its result; not for git)"""
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/round162"
H1, D1 = np.timedelta64(1, "h"), np.timedelta64(1, "D")
TF = {"1m": 1, "3m": 3, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "4h": 240}
RR = (2, 3, 5)
ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()  # noqa: E731
last = lambda v: np.maximum.accumulate(np.where(v, np.arange(len(v)), -1))  # noqa: E731
bk = lambda v, k=1: np.r_[np.full(k, v[0]), v[:-k]]  # noqa: E731


def next_true(v):
    n = len(v)
    return np.minimum.accumulate(np.where(v, np.arange(n), n)[::-1])[::-1]


class M:
    """Rows of the finest data, New York time, with the spread at today's level (round 27) and swaps (round 28)."""

    def __init__(self, sym, sx=1.0):
        s = sym.lower()
        for f, self.row in ((f"data/m1/{s}_m1.csv", 1), (f"data/{s}_h1.csv", 60), (f"data/{s}_h4.csv", 240)):
            if (ROOT / f).exists():
                break
        d = pd.read_csv(ROOT / f, usecols=["time", "open", "high", "low", "close", "spread"])
        d["time"] = pd.to_datetime(d.time, format="%Y-%m-%d %H:%M:%S")
        if self.row > 1:                                                     # old files start with one candle a day: drop months that are too thin
            mth = d.time.dt.to_period("M")
            thin = mth.map(mth.value_counts()) < (300 if self.row == 60 else 100)
            thin &= mth < mth.iloc[-1]
            if thin.any():
                d = d.iloc[np.flatnonzero(thin.to_numpy())[-1] + 1:]
        if self.row == 240:
            d["t"] = d.time - pd.Timedelta(hours=7)
        else:
            d["t"] = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
        d = d.drop(columns="time").dropna(subset=["t"]).sort_values("t").drop_duplicates("t").reset_index(drop=True)
        e = json.loads((ROOT / f"data/{s}_econ.json").read_text())
        self.sym, self.t = sym, d.t.to_numpy().astype("datetime64[ns]")
        self.o, self.h, self.l, self.c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        rec, c, t = d.spread.to_numpy(float) * float(e["point"]), self.c, d.t
        del d
        new = (t >= t.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
        sp = np.maximum(rec, np.median(rec[new]) * c / np.median(c[new]))
        k, yr = np.median(sp[new] / c[new]), t.dt.year.to_numpy()
        for y in np.unique(yr):
            q = yr == y
            sp[q] *= min(1.0, k / np.median(sp[q] / c[q]))
        self.sp, self.n = sp * sx, len(c)
        import round7 as R7
        self.lng, self.sht, triple, crypto = R7.swap_info(sym)
        crypto = crypto or self.row == 240                                   # altcoins: swap every night, priced off their own last month
        self.ref = float(np.median(c[-180:])) if self.row == 240 else R7.swap_ref(sym)
        rk = (self.t - 17 * H1).astype("datetime64[D]")
        cal = np.arange(rk[0], rk[-1] + 2 * D1)
        wd = ((cal.astype("int64") + 3) % 7 + 1) % 7
        self.cum = np.cumsum(np.ones(len(cal)) if crypto else (((wd >= 1) & (wd <= 5)) + 2 * (wd == triple)).astype(float))
        self.rk = (rk - rk[0]).astype("int64")

    def bars(self, mins, need, pair):
        key = (self.t + 7 * H1).astype("datetime64[m]").astype("int64") // mins
        cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        end = np.r_[cut[1:], self.n]
        k = (end - cut) >= max(1, need // self.row)
        b = dict(H=np.maximum.reduceat(self.h, cut)[k], L=np.minimum.reduceat(self.l, cut)[k], C=self.c[end - 1][k], O=self.o[cut][k], end=end[k])
        pc = np.r_[np.nan, b["C"][:-1]]
        b["atr"] = pd.Series(np.fmax(b["H"], pc) - np.fmin(b["L"], pc)).rolling(14).mean().to_numpy()
        b["f"], b["w"], b["nb"] = ema(b["C"], pair[0]), ema(b["C"], pair[1]), len(b["C"])
        return b

    def leg(self, j, px, d, stop, end, tp):
        a, w = j, 256
        while a < end:
            b = min(end, a + w)
            sp = self.sp[a:b]
            hit = (self.l[a:b] <= stop) if d > 0 else (self.h[a:b] + sp >= stop)
            th = (self.h[a:b] >= tp) if d > 0 else (self.l[a:b] + sp <= tp)
            if a == j:
                th[0] = False
            s, k = (int(np.argmax(v)) if v.any() else 1 << 40 for v in (hit, th))
            if k < s:
                x = a + k
                return (max(tp, self.o[x]) if d > 0 else min(tp, self.o[x] + sp[k])), x
            if s < 1 << 40:
                x = a + s
                return (stop if x == j else (min(stop, self.o[x]) if d > 0 else max(stop, self.o[x] + sp[s]))), x
            a, w = b, w * 4
        x = max(min(end, self.n - 1), j)
        return self.o[x] + (self.sp[x] if d < 0 else 0.0), x


def trend(m, pair4=(20, 50)):
    b = m.bars(240, 120, pair4)
    b["side"] = np.sign(b["C"] - ema(b["C"], 200))
    b["ord"] = np.sign(b["f"] - b["w"])
    return b


def signals(m, B4, mins, pair=(20, 50), pool=0, rr=RR):
    """Every signal of the rule (or, with pool, random candles on the right side of the trend) with its result per target."""
    b = m.bars(mins, mins // 3, pair)
    n, nb = np.arange(b["nb"]), b["nb"]
    k4 = np.searchsorted(B4["end"], b["end"], "right") - 1
    ok = (n >= 260) & (k4 >= 260) & (b["atr"] > 0) & (b["end"] < m.n - 1) & (n < nb - 1)
    t = m.t[np.minimum(b["end"], m.n - 1)]
    rng, rows = np.random.default_rng(162), []
    for d in (1, -1):
        live = ok & (B4["side"][k4] == d) & (B4["ord"][k4] == d)
        f, w, o, c, h = d * b["f"], d * b["w"], d * b["O"], d * b["C"], (b["H"] if d > 0 else -b["L"])
        bot, up = np.minimum(o, c), f > w
        cross = np.r_[False, up[1:] & ~up[:-1]] & (n >= 260) & (k4 >= 260) & (b["atr"] > 0)
        x, off, away, part = last(cross), last(~up), last(up & (bot > f)), last(bot < w)
        sig = live & (x >= 0) & (off <= x) & (n - 1 > x) & (bk(away, 2) >= x) & bk(c < o) & (c > o) & (c > bk(h)) & (part <= x) & bk(bot <= f)
        i = np.flatnonzero(live if pool else sig)
        if pool:
            i = np.sort(rng.choice(i, min(pool, len(i)), replace=False))
        nx = np.r_[next_true(B4["side"] != d), B4["nb"]]
        j = b["end"][i]
        px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
        dist = np.maximum((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
        lim = np.r_[B4["end"], m.n - 1][nx[np.minimum(k4[i] + 1, B4["nb"])]]
        end = np.minimum(np.minimum(np.searchsorted(m.t, m.t[j] + 30 * D1), m.n - 1), np.maximum(lim, j + 1))
        per = (m.lng if d > 0 else m.sht) * px / m.ref
        q = dict(i=i, d=np.full(len(i), d), j=j, t=t[i], px=px, dist=dist, cost=m.sp[j] / dist)
        for r in rr:
            z = [m.leg(int(a), p, d, p - d * s, max(int(e), int(a) + 1), p + d * r * s) for a, p, s, e in zip(j, px, dist, end)]
            v, xx = np.array([a[0] for a in z], float), np.array([a[1] for a in z], int)
            q[f"r{r}"] = ((v - px) * d + (m.cum[m.rk[xx]] - m.cum[m.rk[j]]) * per) / dist - (.07 / dist if m.sym == "GOLD" else 0)
            q[f"x{r}"] = xx
        rows.append(pd.DataFrame(q))
    return pd.concat(rows).sort_values("j").reset_index(drop=True)


def book(T, r):
    busy, keep = -1, []
    for k, (j, x) in enumerate(zip(T.j.to_numpy(), T[f"x{r}"].to_numpy())):
        if j > busy:
            keep.append(k)
            busy = x
    return T.iloc[keep]


def hours(T, w):
    h = T.t.dt.hour
    return T if w == "ALL" else T[(h >= 3) & (h < 10)] if w == "GOLD H" else T[(h >= 19) | (h < 3)]


def charts(m):
    return [k for k, v in TF.items() if v >= m.row]


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for sym in sys.argv[1:]:
        t0 = time.time()
        res = {}
        for sx in (1.0, 1.5):
            m = M(sym) if sx == 1 else m
            if sx != 1:
                m.sp = m.sp * sx
            B4 = trend(m)
            for tf in charts(m):
                res[tf, sx] = signals(m, B4, TF[tf])
        pickle.dump(dict(sym=sym, start=str(m.t[0])[:10], end=str(m.t[-1])[:10], row=m.row, res=res), open(OUT / f"{sym.lower()}.pkl", "wb"))
        print(f"{sym} {str(m.t[0])[:10]} row {m.row} {time.time() - t0:.0f}s", {k[0]: len(v) for k, v in res.items() if k[1] == 1}, flush=True)
