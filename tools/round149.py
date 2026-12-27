"""Round 149: TJR and ICT entry models on all minute data. Plan: results/ROUND149_PLAN.md
    python tools/round149.py GOLD ...   (first run caches the minutes in data/m1/npz_ny)"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round27 as R27  # noqa: E402
OUT, CACHE = ROOT / "results/round149", ROOT / "data/backtests/r149"
LEV = {"SB10": (600, 660), "SB10L": (600, 660), "SB3": (180, 240), "SB14": (840, 900), "M22": (510, 660)}


def load(sym):
    p = CACHE / f"{sym}.npz"
    if not p.exists():
        d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", usecols=["time", "open", "high", "low", "close", "spread"], parse_dates=["time"])
        ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
        d = d.assign(ny=ny).dropna(subset=["ny"]).drop_duplicates("ny").reset_index(drop=True)
        rec, c = d.spread.to_numpy(float) * float(json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())["point"]), d.close.to_numpy(float)
        recent = (d.ny >= d.ny.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
        sp = R27.rescale(np.maximum(rec, np.median(rec[recent]) * c / np.median(c[recent])), c, d.ny)
        h = d.groupby((d.ny + pd.Timedelta(hours=7)).dt.floor("4h")).agg(c=("close", "last"), n=("close", "size"))
        h = h[h.n >= 100]
        e = {k: h.c.ewm(span=k, adjust=False).mean() for k in (20, 50, 200)}
        tr = np.where((h.c > e[200]) & (e[20] > e[50]), 1, np.where((h.c < e[200]) & (e[20] < e[50]), -1, 0))
        tr[:260] = 0
        CACHE.mkdir(parents=True, exist_ok=True)
        np.savez(p, t=d.ny.to_numpy().astype("datetime64[m]").astype(np.int64), o=d.open, h=d.high, l=d.low, c=c, sp=sp,
                 ht=(h.index.to_numpy() - np.timedelta64(3, "h")).astype("datetime64[m]").astype(np.int64), tr=tr)
    return dict(np.load(p))


def swings(h, l, k=2):
    """latest swing high / low confirmed at the close of each bar"""
    n = len(h)
    sh, sl = np.full(n, np.nan), np.full(n, np.nan)
    if n > 2 * k:
        w = np.lib.stride_tricks.sliding_window_view
        a, b = h[k:n - k] == w(h, 2 * k + 1).max(1), l[k:n - k] == w(l, 2 * k + 1).min(1)
        sh[2 * k:][a], sl[2 * k:][b] = h[k:n - k][a], l[k:n - k][b]
        for x in (sh, sl):
            i = np.where(np.isnan(x), 0, np.arange(n))
            np.maximum.accumulate(i, out=i)
            x[:] = x[i]
    return sh, sl


def bars(mi, o, h, l, c, tf):
    k = mi // tf
    s = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    return (k[s] + 1) * tf, o[s], np.maximum.reduceat(h, s), np.minimum.reduceat(l, s), c[np.r_[s[1:], len(c)] - 1]


def first(x):
    i = int(np.argmax(x)) if len(x) else 0
    return i if len(x) and x[i] else 10 ** 9


def walk(o, h, l, c, sp, i, side, entry, risk, rr, half=False):
    """R of one trade from minute i to the end of the arrays; stop first"""
    o, h, l, c, sp = o[i:], h[i:], l[i:], c[i:], sp[i:]
    lo, hi, op, cl = (l, h, o, c) if side > 0 else (l + sp, h + sp, o + sp, c + sp)
    stop, tgt = entry - side * risk, entry + side * rr * risk
    s = first(lo <= stop if side > 0 else hi >= stop)
    t = first(hi >= tgt if side > 0 else lo <= tgt)
    loss = lambda q, st: ((min(st, op[q]) if side > 0 else max(st, op[q])) - entry) * side / risk
    if half:
        a = first(hi >= entry + risk if side > 0 else lo <= entry - risk)
        if a < s:
            if t == a:
                return .5 + .5 * rr
            b = first(lo[a + 1:] <= entry if side > 0 else hi[a + 1:] >= entry) + a + 1
            return .5 + .5 * (loss(b, entry) if b <= t and b < 10 ** 9 else rr if t < 10 ** 9 else (cl[-1] - entry) * side / risk)
    if s <= t and s < 10 ** 9:
        return loss(s, stop)
    return rr if t < 10 ** 9 else (cl[-1] - entry) * side / risk


def reversal(f, after, side):
    """end minute of the first 5m bar after `after` that breaks structure or closes through an old gap (November's rule)"""
    end, _, h, l, c = f
    sh, sl = swings(h, l)
    for i in range(max(3, int(np.searchsorted(end, after, "right"))), len(c)):
        if side < 0:
            if c[i] < sl[i - 1] or any(l[j] > h[j - 2] and c[i] < h[j - 2] <= c[i - 1] for j in range(max(2, i - 12), i)):
                return int(end[i])
        elif c[i] > sh[i - 1] or any(h[j] < l[j - 2] and c[i] > l[j - 2] >= c[i - 1] for j in range(max(2, i - 12), i)):
            return int(end[i])


def tjr(D, eve, partner=None, log=None):
    """one day; D = minutes from midnight to 16:00, eve = the evening before from 19:00"""
    m, o, h, l, c, sp = D
    r0 = int(np.searchsorted(m, 570))
    if len(m) - r0 < 60:
        return None
    lv, a = [], int(np.searchsorted(m, 180))
    if a + len(eve[0]) > 30 and a:
        lv += [(-1, max(h[:a].max(), eve[0].max() if len(eve[0]) else -1e18), a - 1), (1, min(l[:a].min(), eve[1].min() if len(eve[1]) else 1e18), a - 1)]
    if r0 - a > 30:
        lv += [(-1, h[a:r0].max(), r0 - 1), (1, l[a:r0].min(), r0 - 1)]
    for span in (60, 240):
        k = m // span
        s = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
        for x, y in zip(s, np.r_[s[1:], len(m)]):
            if y - x >= span * .5:
                lv += [(-1, h[x:y].max(), y - 1), (1, l[x:y].min(), y - 1)]
    br = [f + 1 + first(h[f + 1:] > px if side < 0 else l[f + 1:] < px) for side, px, f in lv]       # minute each level is first traded through
    e11 = int(np.searchsorted(m, 660))
    ok = [(b, q) for q, b in enumerate(br) if r0 <= b < e11]
    if not ok:
        return None
    si, q = min(ok)
    side = lv[q][0]
    s2 = reversal(bars(m, o, h, l, c, 5), m[si], side)
    if s2 is None or s2 >= 660:
        return None
    if log is not None:
        log[0][log[1]] = side
    if partner is not None and partner != side:
        return None
    st = int(np.searchsorted(m, s2))
    ext = h[si:st + 1].max() if side < 0 else l[si:st + 1].min()
    sh, sl = swings(h[r0:], l[r0:])
    back = None
    for i in range(st, min(e11, len(m) - 1)):
        if (h[i] > ext) if side < 0 else (l[i] < ext):
            return None
        u, d = sh[i - 1 - r0], sl[i - 1 - r0]
        if back is None:
            if (c[i] > u) if side < 0 else (c[i] < d):
                back = h[i] if side < 0 else l[i]
            continue
        back = max(back, h[i]) if side < 0 else min(back, l[i])
        if (c[i] < d) if side < 0 else (c[i] > u):
            e = i + 1
            entry = o[e] + (sp[e] if side > 0 else 0)
            risk = (entry - back) * side
            if risk <= 0:
                return None
            g = [px for (z, px, f), b in zip(lv, br) if z == -side and f < e <= b and (px - entry) * side > risk]
            liq = abs((min(g) if side > 0 else max(g)) - entry) / risk if g else 2.
            return e, side, entry, risk, liq


def ict(D, bars_tf, levels, w, tf):
    """levels = [(side, price, opposite price, first minute index after it formed)]; returns (minute, side, entry, stop at the gap, stop at the sweep, opposite)"""
    m, o, h, l, c, sp = D
    a, b = (int(np.searchsorted(m, x)) for x in w)
    if b - a < .8 * (w[1] - w[0]) or b >= len(m) - 5:
        return None
    best = None
    for side, px, opp, f in levels:
        k = f + first(h[f:] > px if side < 0 else l[f:] < px)
        if a <= k < b and (best is None or k < best[0]):
            best = k, side, opp
    if best is None:
        return None
    si, side, opp = best
    end, bo, bh, bl, bc, sh, sl = bars_tf
    q0 = int(np.searchsorted(end, m[si], "right"))                        # the bar with the sweep in it
    for q in range(max(q0, 1), len(end)):
        if end[q] > w[1]:
            return None
        if (bc[q] < sl[q - 1]) if side < 0 else (bc[q] > sh[q - 1]):
            for last in (q, q + 1):
                if last >= len(end) or end[last] > w[1]:
                    return None
                for j in range(last, max(q0, 1), -1):
                    if (bh[j] < bl[j - 2]) if side < 0 else (bl[j] > bh[j - 2]):
                        near, far = (bh[j], bh[j - 2]) if side < 0 else (bl[j], bl[j - 2])
                        s = int(np.searchsorted(m, end[last]))
                        x = s + first(h[s:b] >= near if side < 0 else l[s:b] + sp[s:b] <= near)
                        if x >= b:
                            return None
                        ext = h[si:x + 1].max() if side < 0 else l[si:x + 1].min()
                        return x, side, (max(near, o[x]) if side < 0 else min(near, o[x] + sp[x])), far, ext, opp
            return None


def split(W):
    """day -> (minutes 0-16:00, evening before from 19:00, high / low of the previous trading day)"""
    t = W["t"]
    dn, mi = t // 1440, t % 1440
    td = (t + 360) // 1440                                                # trading day starts at 18:00
    s = np.flatnonzero(np.r_[True, td[1:] != td[:-1]])
    hl = {int(td[x]): (W["h"][x:y].max(), W["l"][x:y].min()) for x, y in zip(s, np.r_[s[1:], len(t)]) if y - x > 600}
    days, last = [], None
    for d in np.unique(dn):
        if (d + 3) % 7 > 4:                                               # 1970-01-01 was a Thursday
            continue
        a, b, e = np.searchsorted(t, (d * 1440, d * 1440 + 960, d * 1440 - 300))
        if b - a >= 60:
            days.append((int(d), (mi[a:b], *(W[k][a:b] for k in ("o", "h", "l", "c", "sp"))), (W["h"][e:a], W["l"][e:a]), hl.get(last)))
        last = int(d) if int(d) in hl else last
    return days


def main(sym):
    W = load(sym)
    days, rng, rows = split(W), np.random.default_rng(1), []
    part = {}
    if sym in ("US100Cash", "US500Cash"):
        for d, D, eve, _ in split(load("US500Cash" if sym == "US100Cash" else "US100Cash")):
            tjr(D, eve, log=(part, d))
    for d, D, eve, prev in days:
        m, o, h, l, c, sp = D
        def add(model, tf, stop, i, side, entry, risk, rrs, smt=True):
            if risk <= 0 or risk < sp[i]:                                 # a stop inside the spread cannot be placed
                return
            coin = int(rng.choice([-1, 1]))
            ce = o[i] + (sp[i] if coin > 0 else 0)
            z = walk(o, h, l, c, sp, i, coin, ce, risk, 2.)
            for name, rr, half in rrs:
                rows.append((model, tf, stop, name, d * 1440 + int(m[i]), side, walk(o, h, l, c, sp, i, side, entry, risk, rr, half), sp[i] / risk, z, smt, entry, risk))
        x = tjr(D, eve)
        if x:
            e, side, entry, risk, liq = x
            add("TJR", 1, "swing", e, side, entry, risk, (("liq", liq, 0), ("2R", 2., 0), ("1.33R", 4 / 3, 0), ("half", min(max(liq, 1.), 3.), 1)), part.get(d) == side)
        at = lambda k: int(np.searchsorted(m, k))
        H = lambda a, b: (h[a:b].max(), l[a:b].min()) if b - a > 20 else None
        asia = H(0, at(180))
        if asia and len(eve[0]):
            asia = max(asia[0], eve[0].max()), min(asia[1], eve[1].min())
        rg = {"SB10": [(H(at(540), at(600)), at(600))], "SB10L": [(H(at(180), at(570)), at(570))], "SB3": [(asia, at(180))], "SB14": [(H(at(570), at(840)), at(840))],
              "M22": [(prev, 0), (asia, at(180)), (H(at(180), at(510)), at(510))]}
        bt = {}
        for tf in (1, 5):
            f = bars(m, o, h, l, c, tf)
            bt[tf] = (*f, *swings(f[2], f[3]))
        for model, w in LEV.items():
            lv = [z for r, f in rg[model] if r for z in ((-1, r[0], r[1], f), (1, r[1], r[0], f))]
            for tf in (1, 5):
                x = ict(D, bt[tf], lv, w, tf) if lv else None
                if x:
                    i, side, entry, far, ext, opp = x
                    for nm, st in (("gap", far), ("sweep", ext)):
                        risk = ((entry - st) if side > 0 else (st + sp[i] - entry))
                        if risk > 0:
                            lq = (opp - entry) * side / risk
                            add(model, tf, nm, i, side, entry, risk, (("liq", lq if lq >= 1 else 2., 0), ("2R", 2., 0), ("3R", 3., 0)))
    T = pd.DataFrame(rows, columns="model tf stop target t side R cost coin smt entry risk".split())
    T["trend"] = W["tr"][np.searchsorted(W["ht"], T.t.to_numpy(), "right") - 1] == T.side
    T["ny"] = T.t.to_numpy().astype("datetime64[m]")
    T.attrs = {"days": len(days), "from": int(days[0][0]), "to": int(days[-1][0])}
    pickle.dump(T, open(OUT / f"{sym}.pkl", "wb"))
    print(sym, len(days), "days", np.datetime64(days[0][0], "D"), np.datetime64(days[-1][0], "D"), "\n", T.groupby(["model", "tf", "stop", "target"]).agg(n=("R", "size"), R=("R", "mean"), win=("R", lambda r: (r > 0).mean()), coin=("coin", "mean")).round(3).T.to_string(), flush=True)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        load(s) if "load" in sys.argv else main(s)
