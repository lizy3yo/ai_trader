"""Round 154: simple by-hand gold setups. Plan: results/ROUND154_PLAN.md
    python tools/round154.py 30m|1h|4h   -> results/round154/<tf>.pkl (one row per candle and side with any signal; R per stop and target)"""
import pickle
import sys
from pathlib import Path

TF = sys.argv[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["x", "GOLD"]
import numpy as np
import pandas as pd
import round153 as Z  # noqa: E402  (loader and indicators)

R, U, Q, F = Z.R, Z.U, Z.Q, Z.F
S, bk, last, ema, sma, mx, mn, sh, within = Z.S, Z.bk if hasattr(Z, "bk") else Z.R.bk, Z.last, Z.ema, Z.sma, Z.mx, Z.mn, Z.sh, Z.within
OUT = Z.V.ROOT / "results/round154"
MIN = {"30m": 30, "1h": 60, "4h": 240}[TF]
STOPS, TARGETS = ("candle", "2ATR", "3ATR"), (1, 1.5, 2, 2.5, 3, 5)


def signals(o, h, l, c, at, day, week):
    """All 24 signals of the buy side (sells: negated prices)."""
    red, green, body = c < o, c > o, np.abs(c - o)
    e20, e50, e24 = ema(c, 20), ema(c, 50), ema(c, 24)
    m20, sd = sma(c, 20), S(c).rolling(20).std().to_numpy()
    bw = sd / at
    df = np.diff(c, prepend=c[0])
    rsi = lambda q: 100 - 100 / (1 + Z.wild(np.maximum(df, 0), q) / np.maximum(Z.wild(np.maximum(-df, 0), q), 1e-12))  # noqa: E731
    r14, r2 = rsi(14), rsi(2)
    mac = ema(c, 12) - ema(c, 26)
    sig = ema(mac, 9)
    up, _ = Z.supertrend(h, l, c, at)
    cross = lambda a, b: (a > b) & ~bk(a > b)  # noqa: E731
    G = {f"High of {n} candles": c > sh(mx(h, n)) for n in (20, 55, 100, 200, 360)}
    lvl = S(np.where(G["High of 55 candles"] & ~within(bk(G["High of 55 candles"]), 5), sh(mx(h, 55)), np.nan)).ffill(limit=30).to_numpy()
    kel = e24 + 2 * at
    G |= {"Yesterday's high": (c > day) & (sh(c) <= day), "Last week's high": (c > week) & (sh(c) <= week), "Keltner push": (c > kel) & (sh(c) <= sh(kel)),
          "Big candle": (c - o > 1.5 * at) & (h - c < .25 * (h - l)), "Inside bar break": bk((h < sh(h)) & (l > sh(l))) & (c > sh(h, 2)), "Squeeze break": within(bw <= mn(bw, 100) * 1.15, 10) & (c > m20 + 2 * sd),
          "Breakout retest": (l <= lvl) & (c > lvl) & green & (sh(l) > lvl), "Touch of the 20 EMA": (l <= e20) & (c > e20) & green & (e20 > e50) & (sh(l) > sh(e20)), "Touch of the 50 EMA": (l <= e50) & (c > e50) & green & (e20 > e50) & (sh(l) > sh(e50)),
          "20/50 cross": cross(e20, e50), "MACD cross": cross(mac, sig), "SuperTrend flip": up & ~bk(up), "RSI(2) dip": r2 < 10, "RSI(14) back over 30": (r14 > 30) & (sh(r14) <= 30), "Three red, then green": green & bk(red) & bk(red, 2) & bk(red, 3) & (c > sh(h)),
          "Lower band and back": (c > m20 - 2 * sd) & (sh(c) <= sh(m20 - 2 * sd)), "Hammer at a low": (np.minimum(o, c) - l > 2 * body) & (h - np.maximum(o, c) < body + .1 * at) & (l <= sh(mn(l, 20))), "Swept a low": (l < sh(mn(l, 20))) & (c > sh(mn(l, 20))) & green,
          "Three strong green": (c - o > .5 * at) & bk(c - o > .5 * at) & bk(c - o > .5 * at, 2)}
    return G


def main():
    W = U.World("GOLD")
    m, B4 = W.m, W.B4
    q = np.searchsorted(Z._vol["t"], m.t)
    m.v = Z._vol["v"][q]
    K, H1 = Z.daily(m), U.bars(m, 60, 20)
    b = U.bars(m, MIN, MIN // 3)
    C = b["C"]
    n, end = len(C), b["end"]
    O, hi, lo = m.o[b["cut"]], b["H"], b["L"]
    pc = np.r_[np.nan, C[:-1]]
    at = S(np.fmax(hi, pc) - np.fmin(lo, pc)).rolling(14).mean().to_numpy()
    le = np.minimum(end, m.n) - 1
    dd = np.maximum(np.searchsorted(K.start.to_numpy(), le, "right") - 1, 0)
    wk = K.day.dt.to_period("W")
    g = K.groupby(wk)
    wH, wL = g.pH.max(), g.pL.min()                                                       # pH / pL are yesterday's, so shift by looking at the true day values
    dH, dL = K.pH.shift(-1), K.pL.shift(-1)
    wH, wL = dH.groupby(wk).max().shift(1), dL.groupby(wk).min().shift(1)
    week = {1: wH.reindex(wk).to_numpy()[dd], -1: -wL.reindex(wk).to_numpy()[dd]}
    k4 = np.searchsorted(B4["end"], end, "right") - 1
    k1 = np.searchsorted(H1["end"], end, "right") - 1
    e400 = ema(H1["C"], 400)
    ny = pd.DatetimeIndex(m.t)
    ok = (np.arange(n) > 400 * 60 // max(MIN, 60)) & (end < m.n - 1) & (k4 > 260)
    rows = []
    for d in (1, -1):
        day = d * K["pH" if d > 0 else "pL"].to_numpy()[dd]
        h, l = (hi, lo) if d > 0 else (-lo, -hi)
        with np.errstate(invalid="ignore"):
            G = signals(d * O, h, l, d * C, at, day, week[d])
        G = {a: np.asarray(v, bool) & ok for a, v in G.items()}
        tr = {"4h": (d * (B4["C"] - B4["E"][200])[k4] > 0) & (d * (B4["E"][20] - B4["E"][50])[k4] > 0), "D50": d * (K.pC - K.D50).to_numpy()[dd] > 0, "1h 400": d * (H1["C"] - e400)[k1] > 0}
        idx = np.flatnonzero(np.logical_or.reduce(list(G.values())))
        res = []
        for i in idx:
            j = int(end[i])
            hr = int(ny[j].hour)
            if 11 <= hr < 17:                                                               # midnight to 6am in Manila
                continue
            px = m.o[j] + (m.sp[j] if d > 0 else 0)
            cap = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1)
            r = dict(i=int(i), d=d, j=j, hr=hr, y=int(ny[j].year), sp=m.sp[j])
            for s, D in zip(STOPS, (max((px - (lo[i] - at[i])) if d > 0 else (hi[i] + at[i] - px), .5 * at[i]), 2 * at[i], 3 * at[i])):
                r[f"D {s}"] = D
                for t in TARGETS:
                    r[f"r {s} {t}"], r[f"x {s} {t}"] = Q.trade(m, j, px, d, D, cap, t, ("", None, None))
            res.append(r)
        res = pd.DataFrame(res)
        rows.append(pd.concat([res, pd.DataFrame({**{f"S:{a}": v[res.i] for a, v in G.items()}, **{f"T:{a}": v[res.i] for a, v in tr.items()}})], axis=1))
    T = pd.concat(rows, ignore_index=True).sort_values(["j", "d"], kind="stable").reset_index(drop=True)
    T["t"] = m.t[T.j]
    OUT.mkdir(exist_ok=True)
    pickle.dump(T, open(OUT / f"{TF}.pkl", "wb"))
    print(TF, len(T), {a[2:]: int(T[a].sum()) for a in T if a[:2] == "S:"})


if __name__ == "__main__":
    main()
