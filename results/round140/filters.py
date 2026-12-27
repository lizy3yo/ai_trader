"""Round 140 E: ten filters on the base and the LOOSE version, gold. python results/round140/filters.py"""
import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round140 as Z
D = pickle.load(open(H / "GOLD.pkl", "rb")); W = Z.U.World("GOLD"); m, B4 = W.m, W.B4; dy = Z.U.bars(m, 1440, 300); L = []
h4 = pd.read_csv(H.parents[1] / "data/eurusd_h4.csv", parse_dates=["time"]).set_index("time"); e = h4.close; eu = np.sign(e - e.ewm(span=200, adjust=False).mean()); eu.index = (eu.index + pd.Timedelta(hours=4)).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York").tz_localize(None); eu = eu[eu.index.notna()].sort_index()
per = lambda b: np.searchsorted(Z.R.PD, b.tin.to_numpy(), "right") - 1
def feats(t, tf):
    b = W.low(tf); i, d = t.i.to_numpy(), t.d.to_numpy(); k4 = b["k4"][i]; kd = np.searchsorted(dy["end"], b["end"][i], "right") - 1; F = {}; n = np.arange(b["nb"]); wd = pd.DatetimeIndex(t.tin).weekday
    F["daily close beyond its 50 EMA"] = d * (dy["C"][kd] - dy["E"][50][kd]) > 0
    F["EURUSD 4h same side"] = d * eu.to_numpy()[np.maximum(eu.index.searchsorted(pd.DatetimeIndex(t.tin), "right") - 1, 0)] > 0
    f = b["E"][20] > b["E"][50]; x = np.maximum.accumulate(np.where(np.r_[False, f[1:] != f[:-1]], n, 0)); F["cross at most 50 candles old"] = i - x[i] <= 50
    F["stop at most 2.5 ATR"] = t.dist.to_numpy() <= 2.5 * t.atr.to_numpy(); O = m.o[b["cut"]]; F["one-candle pullback"] = d * (b["C"] - O)[i - 2] > 0
    F["chart 50 beyond its 200"] = d * (b["E"][50] - b["E"][200])[i] > 0; F["not Friday"], F["not Monday"] = wd != 4, wd != 0
    F["4h close 1 ATR from the 200"] = d * (B4["C"] - B4["E"][200])[k4] >= B4["atr"][k4]; F["4h 20 rising"] = d * (B4["E"][20][k4] - B4["E"][20][k4 - 3]) > 0
    return F
FF = {tf: feats(D[tf][0], tf) for tf in ("10m", "15m", "20m", "30m")}
for name, k in (("BASE", Z.BASE), ("LOOSE", "AGAIN WICK 3")):
    def run(tf, q=None):
        t = D[tf][0]; s = t[k] & Z.hours(t, "3-10"); s = s & FF[tf][q] if q else s; b = Z.book(t, s, "5R"); return 33 * b["r 5R"].to_numpy(), per(b), b
    r0 = run("15m"); o0 = [run(tf) for tf in ("10m", "20m", "30m")]; P = lambda r, p: [r[p == q].mean() if (p == q).any() else 0 for q in range(3)]; J = lambda z: (np.concatenate([q[0] for q in z]), np.concatenate([q[1] for q in z]))
    a0, c0 = P(*r0[:2]), P(*J(o0)); L.append(f"=== {name}: 15m {len(r0[0])} trades, $ a trade {r0[0].mean():.1f} ({' / '.join(f'{v:.0f}' for v in a0)}), other charts {J(o0)[0].mean():.1f} ({' / '.join(f'{v:.0f}' for v in c0)})")
    for q in FF["15m"]:
        r = run("15m", q); o = J([run(tf, q) for tf in ("10m", "20m", "30m")]); a, c = P(*r[:2]), P(*o); R0, R1 = J(o0)[0].mean(), o[0].mean()
        ok = r[0].mean() >= 1.2 * r0[0].mean() and R1 >= 1.2 * R0 and sum(u > v for u, v in zip(a, a0)) >= 2 and sum(u > v for u, v in zip(c, c0)) >= 2 and len(r[0]) >= .5 * len(r0[0])
        L.append(f"{q:32s} {len(r[0]):4d} trades {100 * (r[0] > 0).mean():3.0f}% ${r[0].mean():5.1f} ({' / '.join(f'{v:.0f}' for v in a)}) a month {r[0].sum() / 119:5.1f} drop {(lambda u: (np.maximum.accumulate(u) - u).max())(np.r_[0, np.cumsum(r[0])]):6,.0f} | others ${R1:5.1f} ({' / '.join(f'{v:.0f}' for v in c)}) {'STAYS' if ok else ''}")
print("\n".join(L)); (H / "filters.txt").write_text("\n".join(L), encoding="utf-8")
