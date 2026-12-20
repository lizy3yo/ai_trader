"""Round 112 follow-up: the crypto analyst checking all the time (every minute, the finest history we have) vs every 4 hours.

MIN4 = 4-hour votes re-asked every minute with the unfinished candle; MIN1 = the votes on 1-minute candles.
    python tools/round112d.py   -> results/round112/seconds.txt
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round99b as K  # noqa: E402
import round105 as Z  # noqa: E402
import round112 as A  # noqa: E402
import round112c as H  # noqa: E402


def live_score(m, B):
    """Score of round112.score at every minute: finished 4-hour candles plus the unfinished one at the minute's close."""
    q = np.searchsorted(B["cut"], np.arange(m.n), "right") - 1          # candle each minute belongs to
    g = pd.Series(q)
    c, h, lo = m.c, pd.Series(m.h).groupby(g).cummax().to_numpy(), pd.Series(m.l).groupby(g).cummin().to_numpy()
    p = np.maximum(q - 1, 0)                                            # last finished candle
    C, Hi, Lo = B["C"], B["H"], B["L"]
    E = {n: A.ema(C, n) for n in (12, 20, 26, 50, 120, 200)}
    e = {n: E[n][p] + 2 / (n + 1) * (c - E[n][p]) for n in E}
    M = E[12] - E[26]
    sg = A.ema(M, 9)
    macd = e[12] - e[26]
    sig = sg[p] + 0.2 * (macd - sg[p])
    hh, ll = A.roll(Hi, 20, "max")[p], A.roll(Lo, 20, "min")[p]
    fh, fl = A.back(A.roll(Hi, 20, "max"), 1), A.back(A.roll(Lo, 20, "min"), 1)
    side = pd.Series(np.where(C > fh, 1.0, np.where(C < fl, -1.0, np.nan))).ffill().fillna(0).to_numpy()[p]
    brk = np.where(c > hh, 1.0, np.where(c < ll, -1.0, side))
    up, dn = np.r_[0, np.diff(Hi)], np.r_[0, -np.diff(Lo)]
    di = Z.wilder(np.where((up > dn) & (up > 0), up, 0.0), 14) - Z.wilder(np.where((dn > up) & (dn > 0), dn, 0.0), 14)
    u, d = h - Hi[p], Lo[p] - lo
    now = di[p] + (np.where((u > d) & (u > 0), u, 0.0) - np.where((d > u) & (d > 0), d, 0.0) - di[p]) / 14
    past = lambda n: C[np.maximum(q - n, 0)]  # noqa: E731
    v = [c - e[20], e[20] - e[50], c - e[200], c - past(20), c - past(100), brk, macd - sig, now, c - e[120], c - past(5)]
    S = np.mean([np.sign(x) for x in v], axis=0)
    S[q < 260] = 0.5
    return S, B["atr"][p], q


def task(sym):
    m = R.R28.Mkt(sym)
    B4 = R.make_bars(m, "4h")
    S4 = A.score(B4)
    S, atr, q = live_score(m, B4)
    last = np.r_[B4["cut"][1:] - 1, m.n - 1]                            # at each candle's last minute both must agree
    k = np.arange(300, B4["nb"] - 1)
    k = k[B4["cut"][k + 1] - B4["cut"][k] <= 240]
    same = float(np.mean(np.abs(S[last[k]] - S4[k]) < 1e-9))
    base = {"cut": np.arange(m.n), "nb": m.n, "t": m.t}
    pc = np.r_[np.nan, m.c[:-1]]
    a1 = A.roll(np.fmax(m.h - m.l, np.fmax(np.abs(m.h - pc), np.abs(m.l - pc))), 14, "mean")
    B1 = {**base, "C": m.c, "H": m.h, "L": m.l, "atr": a1}
    return {"H4": H.go(m, B4, S4), "MIN4": H.go(m, {**base, "atr": atr}, S), "MIN1": H.go(m, B1, A.score(B1)), "same": same}


def main():
    with Pool(2) as p:
        parts = p.map(task, K.COINS)
    L = [f"Minute votes equal the finished-candle votes at the candle's end: {[round(o['same'], 3) for o in parts]}",
         "$ = R x $33 a trade ($1,650 at 2%). Periods 2017-22 / 2023-24 / 2025-26"]
    F = {k: K.frame([r[:6] for o in parts for r in o[k]]) for k in ("H4", "MIN4", "MIN1")}
    X = {k: K.frame([(*r[:3], r[6], *r[4:6]) for o in parts for r in o[k]]) for k in F}
    base = {p: K.curve(F["H4"], p) for p in R.PER}
    for k, f in F.items():
        c = {p: K.curve(f, p) for p in R.PER}
        r = [R.st_(f[f.per == p].R) for p in R.PER]
        eq = [c[p][0] * base[p][1] / c[p][1] for p in R.PER]
        mo = K.monthly(f)["2023-01":"2026-10"].reindex(pd.period_range("2023-01", "2026-10", freq="M"), fill_value=0)
        L.append(f"{k:5} trades a year " + " / ".join(f"{v[0] / R.YEARS[p]:,.0f}" for v, p in zip(r, R.PER)) + " | avg R (t) " + " / ".join(f"{v[1]:+.2f} ({v[2]:+.1f})" for v in r)
                 + " | 1.5x spread " + " / ".join(f"{X[k][X[k].per == p].R.mean():+.2f}" for p in R.PER) + " | $ a trade " + " / ".join(f"{33 * v[1]:+.2f}" for v in r)
                 + " | $ a week " + " / ".join(f"{c[p][0]:+,.1f}" for p in R.PER) + " drop " + " / ".join(f"{c[p][1]:,.0f}" for p in R.PER)
                 + " | $ a week at H4's drop " + " / ".join(f"{v:+.1f}" for v in eq) + f" | wins {100 * (f.R > 0).mean():.0f}%"
                 + f" | months 2023-26 up {100 * (mo > 0).mean():.0f}% middle ${mo.median():+,.0f} average ${mo.mean():+,.0f} best ${mo.max():+,.0f} worst ${mo.min():+,.0f}"
                 + ("" if k == "H4" else f" | better than H4 in all periods: {all(v > base[p][0] for v, p in zip(eq, R.PER))}"))
    print("\n".join(L))
    (A.OUT / "seconds.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
