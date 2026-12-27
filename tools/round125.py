"""Round 125: the by-hand set with more risk on $1,650, and on a GFT prop account. Plan: results/ROUND125_PLAN.md
    python tools/round125.py -> results/round125/results.txt"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "results/round120"), str(ROOT / "results/round117")]
import human as H  # noqa: E402
import round115 as F  # noqa: E402
import size50 as Z  # noqa: E402
OUT = ROOT / "results/round125"
MK = {"GOLD": ("GOLD", "metal"), "BTCUSD": ("BTC", "crypto"), "ETHUSD": ("ETH", "crypto")}
SETS = {"A 2 ATR on all": dict(GOLD="ATR2", BTCUSD="ATR2", ETHUSD="ATR2"), "B wick gold + ETH, 2 ATR BTC": dict(GOLD="WICK", BTCUSD="ATR2", ETHUSD="WICK")}


def trades(a):
    """The round 124 trades with entry, stop distance and the hourly open result in R."""
    s, stop = a
    m = H.R.R28.Mkt(s)
    gold = s == "GOLD"
    cut, end, Hi, Lo, C, tr, _ = H.bars(m, 1 if gold else 4)
    k = 14 if gold else 24
    A, te = H.ew(tr, alpha=1 / k), np.minimum(end, m.n - 1)
    act = H.manila(m.t[te]) >= 6
    if gold:
        hh, E = pd.Series(Hi).rolling(360).max().shift(1).to_numpy(), H.ew(C, span=400)
        hr = (pd.DatetimeIndex(m.t[te]) + pd.Timedelta(hours=7)).hour.to_numpy()
        sig = np.flatnonzero((C > hh) & (C > E) & (hr >= 9) & (hr < 23) & act)
        pairs, M, gap = [(i, i) for i in sig if i >= 2000], None, 180
    else:
        M = H.ew(C, span=24)
        up, nx = M + 2 * A, F.next_true(act)
        pairs = [(i, nx[i]) for i in np.flatnonzero((C > up) & np.r_[False, C[:-1] <= up[:-1]]) if i >= 300 and nx[i] < len(cut) - 2]
        pairs, gap = [(i, e) for i, e in pairs if C[e] >= M[e]], 0
        out_ = F.next_true((C < M) & act)
    hour = (pd.DatetimeIndex(m.t) + pd.Timedelta(hours=7)).floor("h").to_numpy()
    last = np.flatnonzero(np.r_[hour[1:] != hour[:-1], True])                    # last minute of each hour
    rows, path, busy = [], [], -1
    for i, e in pairs:
        j = int(end[e])
        if j <= busy or j >= m.n - 1:
            continue
        px = m.o[j] + m.sp[j]
        dist = 2 * A[i] if stop == "ATR2" else max(px - Lo[e], 0.1 * A[i])
        r, x = F.sim(m, j, px, 1, px - dist, m.n - 1 if gold else int(end[min(out_[e + 1], len(cut) - 2)]), 5 * A[i] / dist if gold else 999.0, 1.0, False)
        busy = x + gap
        if m.t[j] < np.datetime64("2017-01-01"):
            continue
        rows.append((pd.Timestamp(m.t[j]).value, pd.Timestamp(m.t[x]).value, s, float(r), float(px / dist), float(dist)))
        h = last[(last >= j) & (last < x)]
        lows = np.minimum.reduceat(m.l[j:x], np.r_[0, h[:-1] + 1 - j]) if len(h) else np.array([])
        path.append((hour[h], (m.c[h] - px) / dist, (lows - px) / dist, hour[x], float(r)))
    return a, rows, path


def equity(P):
    """Hourly balance, equity and low equity in R of all trades of a set together."""
    g = pd.date_range("2017-01-01", "2026-12-01", freq="h")
    bal, op, lo = (np.zeros(len(g)) for _ in range(3))
    ix = lambda t: np.clip(g.searchsorted(pd.DatetimeIndex(np.atleast_1d(t))), 0, len(g) - 1)  # noqa: E731
    fl = np.zeros(len(g))
    for h, c, low, hx, r in P:
        if len(h):
            q = ix(h)
            full = np.arange(q[0], ix(hx)[0])                                    # carry over closed hours and weekends
            v = pd.Series(c, index=q).groupby(level=0).last().reindex(full).ffill().to_numpy()
            w = pd.Series(low, index=q).groupby(level=0).min().reindex(full).fillna(pd.Series(v, index=full)).to_numpy()
            op[full] += v
            lo[full] += w
            fl[full] += np.minimum(np.maximum(w, -1.0), 0)
        bal[ix(hx)[0]:] += r
    eq = bal + op
    day = np.asarray((g - pd.Timedelta(0)).floor("D"))                           # server midnight = 5 pm New York
    first = np.r_[True, day[1:] != day[:-1]]
    ref = pd.Series(np.where(first, np.maximum(np.r_[0, bal[:-1]], np.r_[0, eq[:-1]]), np.nan)).ffill().to_numpy()
    fall = pd.Series(ref - np.minimum(bal + lo, eq), index=g).groupby(day).max()
    top = np.maximum.accumulate(eq)
    return fall, fl.min(), (top - (bal + lo)).max()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L = []

    def say(s):
        print(s, flush=True)
        L.append(s)
    with Pool(4) as p:
        got = {a: (r, q) for a, r, q in p.map(trades, [(s, k) for s in MK for k in ("ATR2", "WICK") if (s, k) != ("BTCUSD", "WICK")], chunksize=1)}
    sp, S = Z.specs(), {}
    for n, d in SETS.items():
        r = sorted(x for a in d.items() for x in got[a][0])
        v = np.array([x[3] for x in r])
        say(f"=== {n}: {len(r)} trades, ${33 * v.sum():,.0f} at $33 a trade (round 124: A 588 trades $15,993)")
        t0 = np.array([x[0] for x in r], "datetime64[ns]")
        t1 = np.array([x[1] for x in r], "datetime64[ns]")
        for era, a, b in (("2017-22", "2017-01-01", "2022-01-01"), ("2023-26", "2023-01-01", "2025-12-01")):
            for usd in (33, 50, 75, 100, 150):
                res = []
                for s in pd.date_range(a, b, freq="MS"):
                    q = (t0 >= s.to_datetime64()) & (t1 < (s + pd.DateOffset(years=1)).to_datetime64())
                    c = np.cumsum(v[q][np.argsort(t1[q], kind="stable")]) * usd
                    lo = c.min() if len(c) else 0
                    res.append((c[-1] / 12 if len(c) else 0, lo <= -825, lo <= -1500))
                z = np.array(res, float)
                say(f"  own $1,650, ${usd} a trade ({100 * usd / 1650:.0f}%), {era}: average ${z[:, 0].mean():.0f} a month, middle ${np.median(z[:, 0]):.0f}, losing years {100 * (z[:, 0] < 0).mean():.0f}% | falls $825 under the start {100 * z[:, 1].mean():.0f}%, account gone {100 * z[:, 2].mean():.0f}%")
        fall, fl, dd = equity([x for a in d.items() for x in got[a][1]])
        say(f"  hour by hour: worst day {fall.max():.1f}R on {fall.idxmax():%Y-%m-%d}, next {', '.join(f'{x:.1f}' for x in fall.nlargest(6).iloc[1:])} | days that break 4%: " + ", ".join(f"{100 * k:.2f}% a trade {int((fall * k >= .04).sum())}" for k in (.001, .002, .0025, .003, .005)) + f" | worst open loss {fl:.1f}R | worst drop with open trades {dd:.0f}R")
        S[n] = [(a, b, "by hand " + s, MK[s][0], 1, R - (0.07 / dist if s == "GOLD" else 0.0008 * q), q, MK[s][1]) for a, b, s, R, q, dist in r]
    jobs = [(S[n], z, True, sl, re_, rf, sp) for n in S for z in (100_000, 50_000) for re_, rf in ((.0025, .002), (.005, .002), (.005, .003)) for sl in (0.0, 0.15)]
    with Pool(6) as p:
        res = p.map(Z.job, jobs, chunksize=1)
    for j, (z, _, sl, d, a, b) in zip(jobs, res):
        n = next(k for k in S if S[k] is j[0])
        for era, g in d.groupby(np.where(d.start < "2023-01-01", "2017-22", "2023-26")):
            ok = g[g.res == "pass"]
            say(f"  {n[:1]} ${z:,} exam {100 * j[4]:.2f}% funded {100 * j[5]:.1f}%{' STRESS' if sl else ''} {era}: pass {100 * len(ok) / len(g):.0f}% fail {100 * (g.res == 'fail').mean():.0f}% unfinished {100 * (g.res == 'open').mean():.0f}%, {ok.mo.median():.1f} months | paid ${ok.pay.mean():,.0f} a month (middle ${ok.pay.median():,.0f}), alive {100 * ok.alive.mean():.0f}% | lots ok {a}/{b} of {len(j[0])}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
