"""Round 149: TJR's strategy as he explains it (TJR2). Plan: results/ROUND149_PLAN.md
    python tools/round149b.py US100Cash ..."""
import itertools
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round149 as Z  # noqa: E402

PAIR = {"US100Cash": "US500Cash", "US500Cash": "US100Cash"}
READ = {"A": (dict(pre=570, gap1=True, k1=2, gapst=False), 1), "B": (dict(pre=570, gap1=True, k1=1, gapst=False), 1), "C": (dict(pre=570, gap1=False, k1=1, gapst=True), 1),
        "D": (dict(pre=570, gap1=False, k1=1, gapst=False), 1), "E": (dict(pre=480, zone=True, gap1=True, k1=2, gapst=False), 1), "F": (dict(pre=480, gap1=True, k1=2, gapst=False), 1),
        "F3": (dict(pre=480, gap1=True, k1=2, gapst=False), 3)}


def events(h, l, c, gap=True, k=2):
    """+1 / -1 breaks at each close: through the last confirmed swing, or through a gap of the last 12 bars (inverse gap)"""
    sh, sl = Z.swings(h, l, k)
    n = len(c)
    up, dn = np.zeros(n, bool), np.zeros(n, bool)
    up[1:], dn[1:] = c[1:] > sh[:-1], c[1:] < sl[:-1]
    for g in range(1, 13) if gap else ():
        i = np.arange(g + 2, n)
        j = i - g
        up[i] |= (h[j] < l[j - 2]) & (c[i] > l[j - 2]) & (c[i - 1] <= l[j - 2])
        dn[i] |= (l[j] > h[j - 2]) & (c[i] < h[j - 2]) & (c[i - 1] >= h[j - 2])
    return up, dn


def prepare(sym):
    W = Z.load(sym)
    t, h, l, c = W["t"], W["h"], W["l"], W["c"]
    end, _, H, L, C = Z.bars(t, W["o"], h, l, c, 5)
    W.update(five=(end, H, L, C), state={})
    for gap in (True, False):
        up, dn = events(H, L, C, gap)
        st = np.where(up, 1, np.where(dn, -1, 0))
        i = np.maximum.accumulate(np.where(st != 0, np.arange(len(st)), 0))
        W["state"][gap] = st[i]
        if gap:
            W["e5"] = st
    W["e1"] = {(gap, k): np.stack(events(h, l, c, gap, k)) for gap in (True, False) for k in (1, 2)}
    return W


def draws(W, d):
    """[(side after a sweep, price, index formed, index first traded through)] for one day, indexes in the whole arrays"""
    t, h, l = W["t"], W["h"], W["l"]
    a, b, z = np.searchsorted(t, (d * 1440 - 360, d * 1440 + 960, d * 1440 + 570))
    if b - z < 300 or z - a < 200:
        return a, b, []
    lv = []
    def add(x, y, need):
        if y - x >= need:
            lv.extend(((-1, h[x:y].max(), y - 1), (1, l[x:y].min(), y - 1)))
    for u, v in ((-300, 180), (180, 570)):
        add(*np.searchsorted(t, (d * 1440 + u, d * 1440 + v)), 60)
    p = d - 3 if (d + 3) % 7 == 0 else d - 1
    x, y = np.searchsorted(t, (p * 1440 + 570, p * 1440 + 960))
    if y - x >= 200:                                                      # yesterday's New York session, still untouched since
        q = np.searchsorted(t, d * 1440 - 360)
        lv.extend(((-1, h[x:y].max(), y - 1), (1, l[x:y].min(), y - 1)))
    for span in (60, 240):
        for s in range(-360, 960, span):
            x, y = np.searchsorted(t, (d * 1440 + s, d * 1440 + s + span))
            add(x, y, span // 2)
    out = []
    for side, px, f in lv:
        k = f + 1 + Z.first((h[f + 1:b] > px) if side < 0 else (l[f + 1:b] < px))
        out.append((side, px, f, k))
    return a, b, out


def day(W, d, P=None, last=660, agree=True, zone=False, pre=480, gap1=True, k1=2, gapst=True, newest=False, skip=0):
    """first valid setup of the day: (entry index, side, entry, risk, first draw R, second draw R, note) or None"""
    t, o, h, l, c, sp = (W[k] for k in ("t", "o", "h", "l", "c", "sp"))
    a, b, lv = draws(W, d)
    if not lv:
        return None
    s8, s11 = d * 1440 + pre, d * 1440 + last
    sw = [(int(t[k]), side) for side, _, f, k in lv if k < b and s8 <= t[k] < s11]
    if P is not None:
        _, pb, pl = draws(P, d)
        sw += [(int(P["t"][k]), side) for side, _, f, k in pl if k < pb and s8 <= P["t"][k] < s11]
    if not sw:
        return None
    end, H5, L5, C5 = W["five"]
    q0, q1 = np.searchsorted(end, (s8, s11), "right")
    ev5 = {int(end[q]): int(W["e5"][q]) for q in range(q0, q1) if W["e5"][q]}
    sw.sort()
    S = {1: dict(sw=None, two=None, back=None), -1: dict(sw=None, two=None, back=None)}
    n = 0
    up, dn = W["e1"][gap1, k1]
    for i in range(int(np.searchsorted(t, s8)), int(np.searchsorted(t, s11)) - 1):
        now = int(t[i]) + 1                                               # this minute has closed
        while n < len(sw) and sw[n][0] < now:
            if S[sw[n][1]]["sw"] is None:
                S[sw[n][1]]["sw"] = sw[n][0]
            if newest:                                                    # a sweep on the other side replaces the old idea
                S[-sw[n][1]] = dict(sw=None, two=None, back=None)
            n += 1
        e = ev5.get(now)
        fresh = 0
        if e:
            if S[e]["sw"] is not None and S[e]["two"] is None:            # step 2
                S[e]["two"], S[e]["back"], fresh = i, None, e
            S[-e]["two"] = S[-e]["back"] = None                           # the 5m trend broke the other way: void
        for s in (1, -1):
            z = S[s]
            if z["two"] is None or fresh == s:
                continue
            if z["back"] is None:
                if (dn if s > 0 else up)[i] and t[i] >= d * 1440 + 570:   # step 3, after the open
                    z["back"] = i
                continue
            if not (up if s > 0 else dn)[i] or t[i + 1] < d * 1440 + 570 or t[i + 1] >= s11:
                continue
            if P is not None and agree:                                   # step 5
                q = int(np.searchsorted(P["five"][0], now, "right")) - 1
                if P["state"][gapst][q] != s:
                    continue
            lo = z["two"] + 1
            pk = lo + int(np.argmax(h[lo:i + 1]) if s > 0 else np.argmin(l[lo:i + 1]))  # end of the first push, then the pullback
            pk = min(pk, z["back"])
            ext = l[pk:i + 1].min() if s > 0 else h[pk:i + 1].max()
            if zone:
                w = int(np.searchsorted(t, z["sw"]))
                org, top = (l[w:lo].min(), h[lo:z["back"] + 1].max()) if s > 0 else (h[w:lo].max(), l[lo:z["back"] + 1].min())
                hit = (ext - (org + top) / 2) * s <= 0
                g0, g1 = np.searchsorted(end, (z["sw"], int(t[z["back"]]) + 1), "right")
                for j in range(g0 + 2, g1):
                    hit |= (L5[j] > H5[j - 2] and ext <= L5[j]) if s > 0 else (H5[j] < L5[j - 2] and ext >= H5[j])
                if not hit:
                    continue
            x = i + 1
            entry = o[x] + (sp[x] if s > 0 else 0)
            risk = (entry - ext) * s + (sp[x] if s < 0 else 0)
            if risk <= sp[x]:
                continue
            if skip:                                                      # look at the next setup of the day
                skip -= 1
                z["back"] = None
                continue
            g = sorted((px - entry) * s / risk for side, px, f, k in lv if side == -s and f < x <= k and (px - entry) * s > .8 * risk)
            r1 = g[0] if g else 1.
            r2 = next((v for v in g if v >= r1 + .5), 2 * r1)
            near = next((v for v in g if v >= 1), 2.)
            return x, s, entry, risk, r1, r2, near, z["sw"], int(t[z["two"]]) + 1, int(t[z["back"]])
    return None


def half(o, h, l, c, sp, i, s, entry, risk, r1, r2):
    """half at r1, stop to breakeven, rest at r2"""
    o, h, l, c, sp = o[i:], h[i:], l[i:], c[i:], sp[i:]
    lo, hi, op, cl = (l, h, o, c) if s > 0 else (l + sp, h + sp, o + sp, c + sp)
    out = lambda q, px: ((min(px, op[q]) if s > 0 else max(px, op[q])) - entry) * s / risk
    st, t1 = entry - s * risk, entry + s * r1 * risk
    a, b = Z.first(lo <= st if s > 0 else hi >= st), Z.first(hi >= t1 if s > 0 else lo <= t1)
    if a <= b:
        return out(a, st) if a < 10 ** 9 else (cl[-1] - entry) * s / risk
    t2 = entry + s * r2 * risk
    u = b + 1 + Z.first(lo[b + 1:] <= entry if s > 0 else hi[b + 1:] >= entry)
    v = b + Z.first(hi[b:] >= t2 if s > 0 else lo[b:] <= t2)
    rest = r2 if v < u and v < 10 ** 9 else out(u, entry) if u < 10 ** 9 else (cl[-1] - entry) * s / risk
    return .5 * r1 + .5 * rest


def main(sym):
    W = prepare(sym)
    P = prepare(PAIR[sym]) if sym in PAIR else None
    rng, rows = np.random.default_rng(1), []
    t = W["t"]
    days = [int(d) for d in np.unique(t // 1440) if (d + 3) % 7 <= 4]
    reads = dict(READ)
    if P is not None:
        reads |= {str(k): (dict(zip(("zone", "pre", "gap1", "k1", "gapst", "newest"), k)), 1) for k in itertools.product((False, True), (480, 570), (True, False), (1, 2), (True, False), (False, True))}
    for name, (kw, most) in reads.items():
        for d in days:
            b = int(np.searchsorted(t, d * 1440 + 960))
            A = None
            for n in range(most):
                x = day(W, d, P, 660, True, skip=n, **kw)
                if not x:
                    break
                i, s, entry, risk, r1, r2, near = x[:7]
                a0 = i - 1
                A = [W[k][a0:b] for k in ("o", "h", "l", "c", "sp")]
                coin = int(rng.choice([-1, 1]))
                z = Z.walk(*A, 1, coin, A[0][1] + (A[4][1] if coin > 0 else 0), risk, 2.)
                for nm, R in (("draws", half(*A, 1, s, entry, risk, r1, r2)), ("near", Z.walk(*A, 1, s, entry, risk, near)), ("1.33R", Z.walk(*A, 1, s, entry, risk, 4 / 3)), ("2R", Z.walk(*A, 1, s, entry, risk, 2.))):
                    rows.append((name, nm, int(t[i]), s, R, A[4][1] / risk, z, entry, risk, near, r1, r2))
    T = pd.DataFrame(rows, columns="read target t side R cost coin entry risk near r1 r2".split())
    T["trend"] = W["tr"][np.searchsorted(W["ht"], T.t.to_numpy(), "right") - 1] == T.side
    T["ny"] = T.t.to_numpy().astype("datetime64[m]")
    pickle.dump(T, open(Z.OUT / f"tjr2_{sym}.pkl", "wb"))
    print(sym, len(days), "days\n", T[T["read"].isin(list(READ))].groupby(["read", "target"]).agg(n=("R", "size"), R=("R", "mean"), win=("R", lambda r: (r > 0).mean()), coin=("coin", "mean"), rr=("near", "median")).round(3).to_string(), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "his":
        D = {s: prepare(s) for s in PAIR}
        f = lambda x: str(np.datetime64(int(x), "m"))[11:]
        for d in pd.date_range("2026-05-26", "2026-06-01", freq="B"):
            for s in PAIR:
                for zone in (False, True):
                    x = day(D[s], int(d.to_numpy().astype("datetime64[D]").astype(int)), D[PAIR[s]], 660, True, zone)
                    print(d.date(), d.day_name()[:3], s, "zone" if zone else "plain", "none" if not x else f"{'BUY' if x[1] > 0 else 'SELL'} sweep {f(x[7])} 5m {f(x[8])} pullback {f(x[9])} entry {f(D[s]['t'][x[0]])} at {x[2]:.1f} stop {x[3]:.1f} away, draws {x[4]:.1f}R {x[5]:.1f}R")
    else:
        for s in sys.argv[1:]:
            main(s)
