"""Round 159: every strategy and every combination on a GFT $100K. Plan: results/ROUND159_PLAN.md
    python tools/round159.py prep | alone | screen A B (part A of B) """
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round158 as X  # noqa: E402
K, G0 = X.K, X.G0
OUT = X.ROOT / "results/round159"
NAMES = ["Gold breakout", "BTC breakout", "ETH breakout", "US100 breakout", "US500 breakout", "S&P dip-buyer", "20/50 Gold", "First push", "50 Line Bitcoin", "Crossover Gold", "Gold playbook", "BTC add-on", "ETH add-on", "Japan 225"]
OLD = {"US100 breakout": 3, "US500 breakout": 4, "S&P 500 dip-buyer": 5, "Gold bot": 10, "BTCUSD add-on": 11, "ETHUSD add-on": 12, "Japan 225 pullback": 13}
SCALE = (.0075, .01, .0125, .015, .0175, .02, .025)                                             # weekly spread of the mix, part of the account
W22 = 313                                                                                       # weeks before 2023
X.NEW.update({"l": ("config_zone_btc", "BTCUSD", "BTC", 1.0, None), "x": ("config_cross_gold", "GOLD", "GOLD", 100.0, .07)})


def prep():
    T, H, _ = pickle.load(open(X.ROOT / "results/round128/paths.pkl", "rb"))
    use = [(x[3], x[4], x[1], x[2], OLD[x[0]], x[5], x[6], x[7]) for x in T if x[0] in OLD]
    sym = {"GOLD": ("GOLD", 0), "BTCUSD": ("BTC", 1), "ETHUSD": ("ETH", 2)}
    dirs = {(t[0], t[1], t[2], round(t[7], 6)): t[3] for t in pickle.load(open(K.OUT / "trades.pkl", "rb"))[0]}
    use += [(z[1], z[2], sym[z[6]][0], dirs.get((z[1], z[2], sym[z[6]][0], round(z[5], 6)), 1), sym[z[6]][1], z[3], z[4], z[5]) for z in H]
    for g, n in (("z", 6), ("p", 7), ("l", 8), ("x", 9)):
        if g == "l":                                                                            # crypto: 0.04% of the price a side
            px = np.load(X.ROOT / "data/backtests/r149/BTCUSD.npz")
            t, o = px["t"] + 420, px["o"]
            base = int(np.datetime64(G0[0], "m").astype(np.int64))
            X.NEW["l"] = (*X.NEW["l"][:4], 0.0)
            use += [(*a[:4], n, a[5], a[6], a[7] - .0008 * o[min(np.searchsorted(t, base + a[0] * 60), len(o) - 1)] / a[8]) for a in X.path("l")]
        else:
            use += [(*a[:4], n, *a[5:8]) for a in X.path(g)]
    OUT.mkdir(exist_ok=True)
    pickle.dump(sorted(use, key=lambda x: x[0]), open(OUT / "trades.pkl", "wb"))


def weekly(use):
    w = np.zeros((14, len(G0) // 168 + 2))
    for h0, h1, _, _, n, _, _, r in use:
        w[n, h1 // 168] += r
    return w[:, :517]


def weights(use):
    """Risk a trade per unit of weekly spread, cut at 1% later."""
    return 1 / weekly(use)[:, :W22].std(1)


def alone():
    use = pickle.load(open(OUT / "trades.pkl", "rb"))
    w, u = weekly(use), weights(use)
    print("strategy, trades, wins %, total R, 2017-22 R, 2023-26 R, worst drop R, best / worst year, risk a trade when it alone moves $1,000 a week")
    for n, name in enumerate(NAMES):
        t = [x for x in use if x[4] == n]
        r = np.array([x[7] for x in sorted(t, key=lambda x: x[1])])
        y = pd.Series(r, index=[G0[min(x[1], len(G0) - 1)].year for x in sorted(t, key=lambda x: x[1])]).groupby(level=0).sum()
        e = np.r_[0, np.cumsum(r)]
        print(f"{name:16} {len(r):5} {100 * (r > 0).mean():3.0f}% {r.sum():6.0f} {y[y.index < 2023].sum():6.0f} {y[y.index >= 2023].sum():6.0f} {(np.maximum.accumulate(e) - e).max():5.1f}  years up {(y > 0).sum()}/{len(y)}  ${1000 * u[n]:,.0f}")
    print("\nweekly correlation")
    print(pd.DataFrame(np.corrcoef(w), NAMES, range(14)).round(2).to_string())
    print("\nopposite trades on one market at the same time (hedging), share of the smaller one's trades")
    for a in range(14):
        for b in range(a + 1, 14):
            A, B = [x for x in use if x[4] == a], [x for x in use if x[4] == b]
            if A[0][2] == B[0][2]:
                k = sum(any(p[0] < q[1] and p[1] > q[0] and p[3] != q[3] for q in B) for p in A), sum(any(p[0] < q[1] and p[1] > q[0] and p[3] != q[3] for q in A) for p in B)
                print(f"{NAMES[a]} / {NAMES[b]}: {100 * k[0] / len(A):.0f}% / {100 * k[1] / len(B):.0f}%")


def combos(use):
    m = ((np.arange(1, 2**14)[:, None] >> np.arange(14)) & 1).astype(np.float32)
    return m[(m[:, 11] == 0) & (m[:, 13] == 0)]                                                  # BTC add-on and Japan 225 left out, see the plan


def scaled(use, m):
    """Risk per trade at a weekly spread of 1 for the whole mix (2017-22), before the 1% cap."""
    c = m * weights(use)
    s = np.sqrt(np.einsum("ij,jk,ik->i", c, np.cov(weekly(use)[:, :W22]), c))
    return (c / s[:, None]).astype(np.float32)


def starts():
    return range(2, 3616 - 95, 14)


def screen(part, of):
    """1 Step: day it passed (+) or failed (-) within 183 days, for every mix and size; hedging not removed here."""
    use = pickle.load(open(OUT / "trades.pkl", "rb"))
    C, D = scaled(use, combos(use)), 183
    ds = list(starts())[part::of]
    out = np.zeros((len(ds), len(C), len(SCALE)), np.int16)
    for a, d0 in enumerate(ds):
        n = min(D, 3616 - d0)
        h, z = d0 * 24, (d0 + n) * 24
        op, lo, bal = (np.zeros((14, n * 24 + 1), np.float32) for _ in range(3))
        for h0, h1, _, _, k, v, w, r in use:
            if h <= h0 < z:
                e = min(h1, z)
                op[k, h0 - h:e - h] += v[:e - h0]
                lo[k, h0 - h:e - h] += np.minimum(w, v)[:e - h0]
                if h1 < z:
                    bal[k, h1 - h] += r
        bal = np.cumsum(bal, 1)
        for i in range(0, len(C), 1024):
            c = C[i:i + 1024]
            for j, sc in enumerate(SCALE):                                                     # the 1% cap changes the mix, so each size apart
                f = np.minimum(c * sc, .01)
                if j and (c * sc).max() <= .01:
                    B, E, mn, ref, cl = (q * (sc / last) for q in (B, E, mn, ref, cl))
                else:
                    B = f @ bal[:, :-1]
                    E = B + f @ op[:, :-1]
                    mn = np.minimum(B + f @ lo[:, :-1], E).reshape(len(c), n, 24).min(2)
                    B, E = B[:, 23::24], E[:, 23::24]
                    ref = np.c_[np.zeros(len(c)), np.maximum(B, E)[:, :-1]]
                    cl = np.diff(np.c_[np.zeros(len(c)), B], axis=1)
                last = sc
                bad = (ref - mn >= .03) | (mn <= -.06)
                ok = (B >= .1 - 1e-6) & (np.cumsum(cl >= .005 - 1e-6, 1) >= 3)
                x, y = (np.where(q.any(1), q.argmax(1), 999) for q in (bad, ok))
                out[a, i:i + 1024, j] = np.where(np.minimum(x, y) == 999, 0, np.where(x <= y, -(x + 1), y + 1))
    np.save(OUT / f"screen_{part}.npy", out)


if __name__ == "__main__":
    a = sys.argv
    {"prep": prep, "alone": alone}[a[1]]() if len(a) == 2 else screen(int(a[2]), int(a[3]))
