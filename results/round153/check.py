"""Second calculation of the Bitcoin 1h SMA 50 entries and trades from the raw file with own code. python results/round153/check.py"""
from pathlib import Path; import json, numpy as np, pandas as pd
H = Path(__file__).resolve().parent; Rr = H.parents[1]; r = pd.read_csv(Rr / "data/m1/btcusd_m1.csv", parse_dates=["time"]).drop_duplicates("time"); r["ny"] = r.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None); r = r.dropna(subset=["ny"]).sort_values("ny").drop_duplicates("ny"); r["b"] = r.ny + pd.Timedelta(hours=7); r = r.set_index("b")
def bars(f, need): g = r.resample(f); b = g.agg(dict(open="first", high="max", low="min", close="last")); b["n"] = g.open.count(); b = b[b.n >= need].copy(); b["end"] = b.index + pd.Timedelta(f); return b
A, F = bars("1h", 20), bars("4h", 120); p = A.close.shift(); A["atr"] = (np.fmax(A.high, p) - np.fmin(A.low, p)).rolling(14).mean(); A["ma"] = A.close.rolling(50).mean()
for n in (20, 50, 200): F[f"e{n}"] = F.close.ewm(span=n, adjust=False).mean()
q = np.searchsorted(F.end.to_numpy(), A.end.to_numpy(), "right") - 1; T4 = {k: F[k].to_numpy()[np.maximum(q, 0)] for k in ("close", "e20", "e50", "e200")}; o, h, l, c, at, ma = (A[k].to_numpy() for k in ("open", "high", "low", "close", "atr", "ma")); sig = []
for d in (1, -1):
    on = False; since = -1
    for i in range(1, len(c)):
        lo = min(d * o[i], d * c[i]); f = d * ma[i]; hold = f - .5 * at[i]
        y = i - 1; lo1 = min(d * o[y], d * c[y])
        good = on and since <= i - 2 and lo1 <= d * ma[y] and d * c[y] < d * o[y] and d * c[i] > d * o[i] and d * c[i] > (h[y] if d > 0 else -l[y])
        if np.isnan(hold) or lo < hold: on = False
        elif lo > f and not on: on, since = True, i
        if good and on and q[i] >= 260 and d * T4["close"][i] > d * T4["e200"][i] and d * T4["e20"][i] > d * T4["e50"][i]: sig.append((A.end.iloc[i] - pd.Timedelta(hours=7), d, i))
T = pd.read_pickle(H / "BTCUSD.pkl"); T = T[(T.tf == "1h") & T.tr & T["L:SMA 50"]]; th = {(a, b): x for a, b, x in zip(T.t, T.d, T.itertuples())}; me = {(a, b): i for a, b, i in sig}; both = set(th) & set(me); print("entries: engine", len(th), "own", len(me), "the same", len(both)); print("only engine", sorted(set(th) - set(me))[:5]); print("only own", sorted(set(me) - set(th))[:5])
ny, mh, ml, mo = r.ny.to_numpy(), r.high.to_numpy(), r.low.to_numpy(), r.open.to_numpy(); ok = n = 0                                 # stop or target first, without spread and swap: the sign must agree
fe = F.end.to_numpy()
for k in both:
    i, x = me[k], th[k]; d = k[1]; j = np.searchsorted(ny, np.datetime64(k[0])); px = mo[j]; dist = max(d * px - (d * (l[i] if d > 0 else h[i]) - at[i]), .5 * at[i]); e = min(len(ny), j + 45000); H_, L_ = mh[j:e], ml[j:e]; s = np.flatnonzero((L_ <= px - dist) if d > 0 else (H_ >= px + dist)); t = np.flatnonzero((H_ >= px + 5 * dist) if d > 0 else (L_ <= px - 5 * dist)); s, t = (s[0] if len(s) else 10**9), (t[0] if len(t) else 10**9); n += 1
    won = t < s; ok += won == (x.r5 > 4) or (x.r5 > -.9 and x.r5 < 4)
print("same winner or loser (or closed by the 4h rule):", ok, "of", n)
