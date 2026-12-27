"""By-hand rules once more (2 ATR stops): MT5's own ATR (simple average) against the test's ATR (Wilder), and real trades with candles for the drawings."""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "results/round120")]
import human as H, round115 as F


def run(a):
    s, kind = a; m = H.R.R28.Mkt(s); gold = s == "GOLD"; cut, end, Hi, Lo, C, tr, st = H.bars(m, 1 if gold else 4); k = 14 if gold else 24
    A = H.ew(tr, alpha=1 / k) if kind == "test" else pd.Series(tr).rolling(k).mean().bfill().to_numpy()
    te = np.minimum(end, m.n - 1); act = H.manila(m.t[te]) >= 6; n = len(cut)
    if gold:
        hh, E = pd.Series(Hi).rolling(360).max().shift(1).to_numpy(), H.ew(C, span=400); hr = (pd.DatetimeIndex(m.t[te]) + pd.Timedelta(hours=7)).hour.to_numpy()
        P = [(i, i) for i in np.flatnonzero((C > hh) & (C > E) & (hr >= 9) & (hr < 23) & act) if i >= 2000]; line, line2, gap = hh, E, 180
    else:
        M = H.ew(C, span=24); up, nx, out = M + 2 * A, F.next_true(act), F.next_true((C < M) & act)
        P = [(i, nx[i]) for i in np.flatnonzero((C > up) & np.r_[False, C[:-1] <= up[:-1]]) if i >= 300 and nx[i] < n - 2]; P = [(i, e) for i, e in P if C[e] >= M[e]]; line, line2, gap = up, M, 0
    rows, busy = [], -1
    for i, e in P:
        j = int(end[e])
        if j <= busy or j >= m.n - 1: continue
        px = m.o[j] + m.sp[j]; d = 2 * A[i]; r, x = F.sim(m, j, px, 1, px - d, m.n - 1 if gold else int(end[min(out[e + 1], n - 2)]), 2.5 if gold else 999.0, 1.0, False); busy = x + gap
        if m.t[j] >= np.datetime64("2017-01-01"): rows.append(dict(sym=s, i=i, e=e, t=m.t[j], tx=m.t[x], px=px, stop=px - d, atr=A[i], R=r, bx=int(np.searchsorted(end, x, "right"))))
    d = pd.DataFrame(rows); ex = {}
    if kind == "test":
        q = d[(d.t >= "2025-01-01")]; q = q[(q.bx - q.e).between(6, 45)]
        for lab, z in (("win", q[q.R > 1.5]), ("loss", q[q.R < -.9])):
            for _, w in list(z.iterrows())[-4:]:
                a, b = w.e - 22, min(w.bx + 6, n - 1); f = 0 if gold else 0
                ex[f"{lab} {str(w.t)[:16]}"] = dict(sym=s, R=round(w.R, 2), entry=round(w.px, 2), stop=round(w.stop, 2), target=round(w.px + 5 * w.atr, 2) if gold else None, atr=round(w.atr, 2), sig=int(w.i - a), ent=int(w.e - a + 1), out=int(w.bx - a), tx=str(w.tx)[:16],
                    manila=str(pd.Timestamp(w.t).tz_localize("America/New_York").tz_convert("Asia/Manila"))[:16], manila_out=str(pd.Timestamp(w.tx).tz_localize("America/New_York").tz_convert("Asia/Manila"))[:16],
                    c=[[round(float(v), 2) for v in (m.o[cut[g]], Hi[g], Lo[g], C[g], line[g], line2[g])] for g in range(a, b)])
    return s, kind, d, ex


if __name__ == "__main__":
    with Pool(4) as p: R = p.map(run, [(s, k) for s in ("GOLD", "BTCUSD", "ETHUSD") for k in ("test", "mt5")], chunksize=1)
    for k in ("test", "mt5"):
        d = pd.concat([x[2] for x in R if x[1] == k]); print(k, len(d), "trades", round(33 * d.R.sum()), "| per market", d.groupby("sym").R.agg(["size", "sum"]).round(1).to_dict(), "| periods $ a month", [round(33 * d[(d.t >= a) & (d.t < b)].R.sum() / n) for a, b, n in (("2017", "2023", 72), ("2023", "2025", 24), ("2025", "2027", 23))], "| wins", round(100 * (d.R > 0).mean()))
    E = {f"{x[0]} {k}": v for x in R for k, v in x[3].items()}; json.dump(E, open(Path(__file__).with_name("examples.json"), "w"))
    for k, v in E.items(): print(k, {a: b for a, b in v.items() if a != "c"}, len(v["c"]))
