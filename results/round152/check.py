"""Second calculation from the raw file, plain loops, own code: Nasdaq 15m, own swings and yesterday's low / high, entry NOW, stop behind the sweep, next 4h swing as target. python results/round152/check.py"""
from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; r = pd.read_csv(H.parents[1] / "data/m1/us100cash_m1.csv", usecols=["time", "open", "high", "low", "close"], parse_dates=["time"]).drop_duplicates("time").set_index("time")
def bars(f, need): g = r.resample(f); b = g.agg(dict(open="first", high="max", low="min", close="last")); b["n"] = g.open.count(); b = b[b.n >= need].copy(); b["end"] = b.index + pd.Timedelta(f); p = b.close.shift(); b["atr"] = (np.fmax(b.high, p) - np.fmin(b.low, p)).rolling(14).mean(); return b
M, F, D = bars("15min", 5), bars("4h", 80), bars("1D", 600); T = pd.read_pickle(H / "US100Cash.pkl"); T = T[(T.tf == "15m") & (T.ent == "NOW") & (T.stp == "SWEEP")]
o, h, l, c, at = (M[k].to_numpy() for k in ("open", "high", "low", "close", "atr")); st, en = M.index.to_numpy(), M.end.to_numpy(); fe, fh, fl = F.end.to_numpy(), F.high.to_numpy(), F.low.to_numpy(); de, dh, dl, dn = D.end.to_numpy(), D.high.to_numpy(), D.low.to_numpy(), D.index.to_numpy()
rng = np.random.default_rng(4); res = {}
def is_low(L, x): return L[x] < L[x - 3:x].min() and L[x] <= L[x + 1:x + 4].min()
def inverse(HH, LL, C, i):                                               # some gap of the last 20 candles first closed through at i
    return any(HH[n] < LL[n - 2] < C[i] and not (C[n + 1:i] > LL[n - 2]).any() for n in range(i - 20, i))
def swept(LL, C, i, lv):                                                 # lv = [(first candle that can take it, price)]; taken for the first time 0-12 candles ago, first inverse close since then is i, close back above
    out = []
    for f, p in lv:
        z = np.flatnonzero(LL[f:i + 1] < p)
        if len(z) and 0 <= i - (f + z[0]) <= 12 and C[i] > p: out.append((f + z[0], p))
    return out
tot = {k: [0, 0, 0] for k in ("OWN", "DAY")}; w = np.flatnonzero((st >= np.datetime64("2019-01-01")) & (st < np.datetime64("2026-11-01"))); days = rng.choice(w, 6000, False); ny = pd.DatetimeIndex(en).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York").tz_localize(None)
key = {k: {} for k in tot}
for a in T.itertuples():
    if a.kind in key: key[a.kind][(a.t, a.d)] = a
tg = [0, 0]
for i in days:
    if i < 600 or pd.isna(ny[i]) or i + 1 >= len(st) or st[i + 1] != en[i]: continue
    for d in (1, -1):
        HH, LL, C = (h, l, c) if d > 0 else (-l, -h, -c); inv = inverse(HH, LL, C, i); lvo = [(x + 4, LL[x]) for x in range(i - 512, i - 3) if is_low(LL, x)]; q = np.searchsorted(de, st[i], "right") - 1; f0 = np.searchsorted(st, dn[min(q + 1, len(dn) - 1)]); lvd = [(f0, dl[q] if d > 0 else -dh[q])] if f0 <= i else []
        for k, lv in (("OWN", lvo), ("DAY", lvd)):
            mine = False; ext = None
            if inv:
                for s, p in swept(LL, C, i, lv):
                    if not any(inverse(HH, LL, C, y) and C[y] > p for y in range(s, i)): mine = True; ext = min(ext, LL[s:i + 1].min()) if ext is not None else LL[s:i + 1].min()
            theirs = key[k].get((ny[i], d)); tot[k][0] += 1; tot[k][1] += mine == (theirs is not None); tot[k][2] += mine
            if mine and theirs is not None:
                G, x = (fh if d > 0 else -fl), np.searchsorted(fe, en[i], "right"); best = min((G[y] for y in range(max(3, x - 1500), x - 3) if is_low(-G, y) and G[y] > HH[np.searchsorted(st, fe[y + 3] - np.timedelta64(15, "m")):i + 1].max(initial=-1e18)), default=np.nan); rr = (best - d * theirs.px) / max(d * theirs.px - (ext - .1 * at[i]), .25 * at[i]); tg[0] += 1; tg[1] += (np.isnan(rr) and np.isnan(theirs.qBIG)) or abs(rr - theirs.qBIG) < 1e-6 * max(1, abs(rr)) or (not rr > .1 and np.isnan(theirs.qBIG))
print("candle and side checked / same answer / sweeps with inverse gap:", tot); print("same stop and target:", tg[1], "of", tg[0])
