"""Round 158: the Breakout team, the 20/50 and First push together on a GFT $100K. Plan: results/ROUND158_PLAN.md
    python tools/round158.py prep          -> results/round158/trades.pkl
    python tools/round158.py exam SLIP     -> results/round158/exam_SLIP.pkl
    python tools/round158.py funded SLIP   -> results/round158/funded_SLIP.pkl"""
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round138 as K  # noqa: E402
ROOT = Path(__file__).resolve().parents[1]
OUT, G0 = ROOT / "results/round158", K.G0
BASE = {"g": .006, "c": .002, "b": .004, "n": .004, "z": .0075, "p": .005}                      # n: the team's US100 bot
SETS = {"team": "gcbn", "push": "p", "20/50": "z", "push + 20/50": "pz", "team + 20/50": "gcbnz", "team + push": "gcbnp", "team + both": "gcbnzp", "team, no US100 bot, + both": "gcbzp"}
MULT = (.5, .75, 1, 1.25, 1.5, 2, 2.5, 3)
NEW = {"p": ("config_push_us100", "US100Cash", "US100", 1.0, 0.0), "z": ("config_zone_gold", "GOLD", "GOLD", 100.0, .07)}


def path(g):
    f, file, sym, unit, fee = NEW[g]
    z = np.load(ROOT / f"data/backtests/r149/{file}.npz")
    t, o, h, l, c = (z[k] for k in "tohlc")
    t = t + 420                                                                                # New York -> the prop day that starts at 5 pm
    base = int(np.datetime64(G0[0], "m").astype(np.int64))
    out = []
    for r in pd.read_csv(ROOT / f"data/backtests/{f}.csv", parse_dates=["open_time", "close_time"]).itertuples():
        a, b = (int((np.datetime64(pd.Timestamp(v).tz_localize("Europe/Athens").tz_convert("America/New_York").tz_localize(None), "m")).astype(np.int64)) + 420 for v in (r.open_time, r.close_time))
        if a < base:
            continue
        d, q, R = (1 if r.direction == "LONG" else -1), r.risk_amount / r.lots / unit, r.pnl / r.risk_amount
        i, j = np.searchsorted(t, a), np.searchsorted(t, b, "right")
        h0, h1 = (a - base) // 60, (b - base) // 60 + 1
        e, hr = o[i], (t[i:j] - base) // 60 - h0
        v, w = np.zeros(h1 - h0), np.zeros(h1 - h0)
        lo = d * ((l if d > 0 else h)[i:j] - e) / q
        v[hr] = d * (c[i:j] - e) / q
        np.minimum.at(w, hr, lo)
        seen = np.zeros(h1 - h0, bool)
        seen[hr] = True
        last = np.maximum.accumulate(np.where(seen, np.arange(h1 - h0), 0))                     # closed hours: the open profit stays as it was
        v, w = v[last], np.where(seen, w, np.minimum(v[last], 0))
        w = np.maximum(w, min(-1.0, R))
        v[-1], w[-1] = R, min(w[-1], R)
        out.append((int(h0), int(h1), sym, d, g, v, w, R - fee / q, q))
    return out


def prep():
    tr, _ = pickle.load(open(K.OUT / "trades.pkl", "rb"))
    use = [(*t[:4], "n" if t[2] == "US100" else t[4], *t[5:]) for t in tr] + path("p") + path("z")
    OUT.mkdir(exist_ok=True)
    pickle.dump(sorted(use, key=lambda x: x[0]), open(OUT / "trades.pkl", "wb"))
    for g in "gcbnzp":
        x = [t for t in use if t[4] == g]
        print(g, len(x), round(sum(t[7] for t in x), 1), G0[x[0][0]], G0[x[-1][0]])


def load(name, mult, slip, weights=None):
    """One account's hourly picture for the whole history, as round138.init but already summed."""
    n, W = len(G0) + 1, weights or BASE
    bal, op, lo, fl, cnt = (np.zeros((1, n)) for _ in range(5))
    L, live, day = [], {}, {}
    for h0, h1, sym, d, g, v, w, r, _ in pickle.load(open(OUT / "trades.pkl", "rb")):
        if g not in SETS[name]:
            continue
        live[sym] = [y for y in live.get(sym, []) if y[0] > h0]
        if any(y[1] != d for y in live[sym]):
            continue
        live[sym].append((h1, d))
        f, r = W[g] * mult, r - (slip if r < 0 else 0)
        op[0, h0:h1] += f * v
        lo[0, h0:h1] += f * w
        fl[0, h0:h1] += np.minimum(f * w, 0)
        cnt[0, h0:h1] += 1
        bal[0, h1] += f * r
        fl[0, h1] += min(f * r, 0)
        L.append((0, h0, h1, f, v, w, r))
        day.setdefault((0, h1 // 24), []).append((h0, f * r))
    K.A.clear()
    K.A.update(size=100, cum=np.cumsum(bal, 1), op=op, lo=lo, fl=fl, cnt=cnt, L=L, j=np.array([x[1] for x in L]), x=np.array([x[2] for x in L]), k=np.zeros(len(L), int), day=day)


def job(a):
    mode, name, mult, slip = a
    load(name, mult, slip)
    rows, stop = [], int(G0.searchsorted(pd.Timestamp("2026-11-26")) // 24)
    for d0 in range(2, stop - 85, 7 if mode == "exam" else 28):
        for kind in ("2 Step", "1 Step"):
            if mode == "exam":
                res, t = K.exam(d0, (0,), kind, min(d0 + 730, stop))
                rows.append((name, mult, kind, d0, res, (t - d0) / 30.44, stop - d0))
            elif d0 + 365 <= stop:
                p, how = K.funded(d0, (0,), kind, d0 + 365)
                rows.append((name, mult, kind, d0, how, sum(x[1] for x in p) / 12, len(p)))
    return rows


if __name__ == "__main__":
    if sys.argv[1] == "prep":
        prep()
    else:
        mode, slip = sys.argv[1], float(sys.argv[2])
        with Pool(5) as p:
            R = [x for r in p.imap_unordered(job, [(mode, n, m, slip) for n in SETS for m in MULT]) for x in r]
        pd.DataFrame(R, columns=["set", "mult", "kind", "d0", "res", "mo", "x"]).to_pickle(OUT / f"{mode}_{slip:g}.pkl")
        print(mode, slip, len(R))
