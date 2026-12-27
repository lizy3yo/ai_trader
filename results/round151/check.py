"""Second calculation, candle by candle with own code: FVG 1h, yesterday's levels, Fibonacci 50-61.8 on 1h, for gold 15m. python results/round151/check.py"""
import sys; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; r = pd.read_csv(H.parents[1] / "data/m1/gold_m1.csv", usecols=["time", "open", "high", "low", "close"], parse_dates=["time"]).set_index("time")   # broker clock, midnight = 17:00 New York
def bars(f, need): g = r.resample(f); b = g.agg(dict(open="first", high="max", low="min", close="last")); b["n"] = g.open.count(); b = b[b.n >= need].copy(); b["end"] = b.index + pd.Timedelta(f); p = b.close.shift(); b["atr"] = (np.fmax(b.high, p) - np.fmin(b.low, p)).rolling(14).mean(); return b
M, Hh, D = bars("15min", 5), bars("1h", 20), bars("1D", 600)
T = pd.read_pickle(H / "GOLD.pkl"); T = T[(T.tf == "15m")]; ny = pd.DatetimeIndex(T.t).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT"); T = T.assign(bt=ny.tz_convert("Europe/Athens").tz_localize(None)).dropna(subset=["bt"]); T = T.sample(700, random_state=1)
me, mo, mc, mh, ml = M.end.to_numpy(), *(M[k].to_numpy() for k in ("open", "close", "high", "low")); he, h1, l1, a1 = Hh.end.to_numpy(), Hh.high.to_numpy(), Hh.low.to_numpy(), Hh.atr.to_numpy()
def visit(i, d, zlo, zhi, known, last, reset):
    """i = entry candle; zone in real prices; walk forward candle by candle"""
    if d < 0: zlo, zhi = -zhi, -zlo
    s = np.searchsorted(me, known); on = dead = False
    for k in range(s, i + 1):
        lo = min(d * mo[k], d * mc[k])
        if k == i: return on and not dead and lo >= zlo and zlo <= min(d * mo[i - 1], d * mc[i - 1]) <= zhi and i - 1 > first
        if lo > zhi:
            if not on and not dead: on, first = True, k
        elif lo < zlo:
            if on and not reset: dead = True
            on = False if reset else on
    return False
ok = {k: 0 for k in ("FVG_1h", "DAY", "F50_1h")}; bad = {k: [] for k in ok}; n = 0
for a in T.itertuples():
    i = np.searchsorted(me, np.datetime64(a.bt)); 
    if i >= len(me) or me[i] != np.datetime64(a.bt): continue
    n += 1; d = a.d; hz = np.searchsorted(he, me[i], "right"); f = False                        # 1h candles closed by now
    for j in range(max(2, hz - 201), hz):
        g = (l1[j] - h1[j - 2]) if d > 0 else (l1[j - 2] - h1[j])
        if g >= .25 * a1[j] and visit(i, d, *((h1[j - 2], l1[j]) if d > 0 else (h1[j], l1[j - 2])), he[j], None, False): f = True; break
    q = D[D.index < pd.Timestamp(me[i]).normalize()] if pd.Timestamp(me[i]) != pd.Timestamp(me[i]).normalize() else D[D.index < pd.Timestamp(me[i]) - pd.Timedelta(days=1)]; day = q.end.iloc[-1] if len(q) else None; y = False
    st = (pd.Timestamp(me[i]) - pd.Timedelta(minutes=1)).normalize(); w = .25 * a1[np.searchsorted(he, np.datetime64(st), "right") - 1]
    if len(q): y = any(visit(i, d, v - w, v + w, np.datetime64(st + pd.Timedelta(minutes=1)), None, True) for v in (q.high.iloc[-1], q.low.iloc[-1]))
    X, L = (h1, l1) if d > 0 else (-l1, -h1); b = False
    for j in range(max(203, hz - 204), hz - 3):                                                # swing high j, known at j+3
        if not (X[j] > X[j - 3:j].max() and X[j] >= X[j + 1:j + 4].max()): continue
        k = j - 1
        while k > 3 and not (L[k] < L[k - 3:k].min() and L[k] <= L[k + 1:k + 4].min()): k -= 1
        lo = L[k:j + 1].min(); g = X[j] - lo
        if g < 3 * a1[j + 3] or X[j + 4:hz].max(initial=-1e9) > X[j]: continue
        z = (X[j] - .618 * g, X[j] - .5 * g); z = z if d > 0 else (-z[1], -z[0])
        if visit(i, d, *z, he[j + 3], None, False): b = True; break
    for k, v in zip(ok, (f, y, b)):
        t = getattr(a, k) > 0; ok[k] += v == t
        if v != t: bad[k].append((str(a.bt), d, int(t), int(v)))
    
print("entries checked", n, "same answer:", ok); print({k: (sum(x[2] for x in v), sum(x[3] for x in v), v[:4]) for k, v in bad.items()}); print("zone entries in the sample", {k: int((T[k] > 0).sum()) for k in ok})
