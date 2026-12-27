"""Round 148: the First Candle Rule on all minute data. Plan: results/ROUND148_PLAN.md
    python tools/round148.py US100Cash GOLD ...  -> results/round148/<SYM>.pkl"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import first_candle_exact as X  # noqa: E402
import round27 as R27  # noqa: E402
OUT = ROOT / "results/round148"


class Days:
    """the days already split, so every rule can loop over them with November's code"""
    def __init__(self, d):
        self.g = [(k, g) for k, g in d.groupby("day")]

    def groupby(self, _):
        return self.g


def load(sym):
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", usecols=["time", "open", "high", "low", "close", "spread"], parse_dates=["time"])
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d.assign(ny=ny).drop(columns="time").dropna(subset=["ny"]).drop_duplicates("ny").reset_index(drop=True)
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    rec, c = d.spread.to_numpy(float) * float(econ["point"]), d.close.to_numpy(float)
    recent = (d.ny >= d.ny.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
    floor = np.median(rec[recent]) * c / np.median(c[recent])
    d["sp"] = R27.rescale(np.maximum(rec, floor), c, d.ny)
    h = d.groupby((d.ny + pd.Timedelta(hours=7)).dt.floor("4h")).agg(c=("close", "last"), n=("close", "size"), t=("ny", "last"))
    h = h[h.n >= 100]                                                     # finished 4h candles, 17:00 New York grid
    e = {k: h.c.ewm(span=k, adjust=False).mean() for k in (20, 50, 200)}
    tr = np.where((h.c > e[200]) & (e[20] > e[50]), 1, np.where((h.c < e[200]) & (e[20] < e[50]), -1, 0))
    tr[:260] = 0
    m = d.ny.dt.hour * 60 + d.ny.dt.minute
    d = d[(m >= 570) & (m < 960) & (d.ny.dt.dayofweek < 5)].copy()
    d["day"] = d.ny.dt.date
    n = d.groupby("day").ny.transform("size")
    d = d[n >= 300].reset_index(drop=True)
    d["t"] = d.ny.dt.strftime("%H:%M")
    k = d.ny.dt.floor("5min")
    f = d.groupby(k).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), sp=("sp", "first"), day=("day", "first"))
    f = f.reset_index()
    f["t"] = f.ny.dt.strftime("%H:%M")
    return Days(d), Days(f), h.index.to_numpy() + np.timedelta64(4, "h") - np.timedelta64(7, "h"), tr


def m1_rule(D, mode, rr, flip=None):
    """ENGULF and BREAK1M on the 1m chart after the first 5m candle"""
    out, rs = [], np.random.default_rng(flip) if flip is not None else None
    for day, g in D.g:
        r, rest = X.day_bars(g, 5)
        if len(r) != 5 or len(rest) < 5:
            continue
        hi, lo = r.high.max(), r.low.min()
        o, h, l, c, sp, tt = (rest[k].to_numpy() for k in ("open", "high", "low", "close", "sp", "t"))
        cut = int(np.searchsorted(tt, "11:00"))
        s = None
        if mode == "BREAK1M":
            b = np.flatnonzero((c[2:cut] > hi) | (c[2:cut] < lo))
            if len(b):
                i = int(b[0]) + 2
                side = 1 if c[i] > hi else -1
                s = i + 1, side, (l[i - 2:i + 1].min() if side > 0 else h[i - 2:i + 1].max())
        else:
            for i in range(2, cut):
                w = c[i - 2:i + 1]
                side = 1 if l[i] > h[i - 2] and w.max() > hi else -1 if h[i] < l[i - 2] and w.min() < lo else 0
                if side:
                    near, far, touched = (l[i], h[i - 2], False) if side > 0 else (h[i], l[i - 2], False)
                    ext = np.inf * side
                    for j in range(i + 1, min(cut, len(c) - 1)):
                        ext = min(ext, l[j]) if side > 0 else max(ext, h[j])
                        touched |= l[j] <= near if side > 0 else h[j] >= near
                        if (c[j] < l[i - 2]) if side > 0 else (c[j] > h[i - 2]):
                            break                                         # closed back through the whole move
                        if touched and ((c[j] > h[j - 1] and c[j] > o[j]) if side > 0 else (c[j] < l[j - 1] and c[j] < o[j])):
                            s = j + 1, side, ext
                            break
                    break
        if s is None or s[0] >= len(o):
            continue
        e, side, stop = s
        entry = o[e] + (sp[e] if side > 0 else 0)
        if side < 0:
            stop += sp[e]                                                 # a sell is closed at the ask
        dist = (entry - stop) * side
        if dist <= 0:
            continue
        if rs is not None:
            side = int(rs.choice([-1, 1]))
            stop = entry - side * dist
        R = X.run_trade(o, h, l, c, sp, e, side, entry, stop, entry + side * rr * dist)
        out.append({"day": day, "side": side, "R": R, "cost_R": sp[e] / dist, "ny": rest.ny.iloc[e], "entry": entry})
    return out


RULES = {"FVG15": lambda m1, m5, rr, f: X.fvg_rule(m5, 15, 5, "limit", rr=rr, flip=f), "FVG5M1": lambda m1, m5, rr, f: X.fvg_rule(m1, 5, 1, "close", rr=rr, flip=f),
         "FVG5M1 limit": lambda m1, m5, rr, f: X.fvg_rule(m1, 5, 1, "limit", rr=rr, flip=f), "ENGULF": lambda m1, m5, rr, f: m1_rule(m1, "ENGULF", rr, f),
         "BREAK1M": lambda m1, m5, rr, f: m1_rule(m1, "BREAK1M", rr, f), "RETEST5": lambda m1, m5, rr, f: X.retest5_rule(m5, flip=f, rr=rr),
         "ORB30": lambda m1, m5, rr, f: X.orb30_rule(m5, "2r", flip=f), "ORB30 managed": lambda m1, m5, rr, f: X.orb30_rule(m5, "managed", flip=f)}

if __name__ == "__main__":
    for sym in sys.argv[1:]:
        m1, m5, h4, tr = load(sym)
        res = {}
        for name, fn in RULES.items():
            for rr in ((2,) if name.startswith("ORB") else (2, 3)):
                t = pd.DataFrame(fn(m1, m5, rr, None))
                step = 5 if name in ("FVG15", "RETEST5") or name.startswith("ORB") else 1
                t["trend"] = tr[np.searchsorted(h4, t.ny.to_numpy(), "right") - 1] == t.side
                res[name, rr] = t
            res[name, "coin"] = np.mean([pd.DataFrame(fn(m1, m5, 2, s)).R.mean() for s in (1, 2)])
        pickle.dump((res, len(m1.g), str(m1.g[0][0]), str(m1.g[-1][0])), open(OUT / f"{sym}.pkl", "wb"))
        print(sym, len(m1.g), "days", m1.g[0][0], m1.g[-1][0], {k: (len(v), round(v.R.mean(), 3)) if hasattr(v, "R") else round(v, 3) for k, v in res.items()}, flush=True)
