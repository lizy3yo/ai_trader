"""Round 163: scalps found on X, forums and trading sites. Plan: results/ROUND163_PLAN.md
    python tools/round163.py run            -> results/round163/all.pkl (one row per trade)
Times are New York minutes. Buys pay the spread going in, sells going out. Inside one minute the stop counts first."""
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
OUT, CACHE = ROOT / "results/round163", ROOT / "data/backtests/r163"
SYMS = ("US100Cash", "US500Cash", "US30Cash", "GER40Cash", "GOLD", "BTCUSD", "ETHUSD", "EURUSD", "GBPUSD", "USDJPY")
INF = 1e18


def load(sym):
    p = CACHE / f"{sym}.npz"
    if not p.exists():
        import round27 as R27
        d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", usecols=["time", "open", "high", "low", "close", "tick_volume", "spread"])
        d["time"] = pd.to_datetime(d.time, format="%Y-%m-%d %H:%M:%S")
        d["ny"] = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
        d = d.dropna(subset=["ny"]).sort_values("ny").drop_duplicates("ny").reset_index(drop=True)
        rec, c = d.spread.to_numpy(float) * float(json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())["point"]), d.close.to_numpy(float)
        new = (d.ny >= d.ny.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
        sp = R27.rescale(np.maximum(rec, np.median(rec[new]) * c / np.median(c[new])), c, d.ny)
        CACHE.mkdir(parents=True, exist_ok=True)
        np.savez(p, t=d.ny.to_numpy().astype("datetime64[m]").astype(np.int64), o=d.open.to_numpy(float), h=d.high.to_numpy(float), l=d.low.to_numpy(float), c=c, v=d.tick_volume.to_numpy(float), sp=sp)
    return dict(np.load(p))


ewm = lambda x, a: pd.Series(x).ewm(alpha=a, adjust=False).mean().to_numpy()  # noqa: E731


class M:
    def __init__(s, sym, mult=1.0):
        z = load(sym)
        k = z["t"] >= 24190560                                                                 # 2015-12-30: warm-up for 2016 on
        s.sym, s.t, s.o, s.h, s.l, s.c, s.v = sym, *(z[a][k] for a in "tohlcv")
        s.sp = z["sp"][k] * mult + (.07 if sym == "GOLD" else 0)
        s.day, s.mi, s.n = s.t // 1440, s.t % 1440, len(s.t)

    def bars(s, tf, shift=0):
        k = (s.t - shift) // tf
        cut = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
        e = np.r_[cut[1:], s.n] - 1
        b = dict(end=(k[cut] + 1) * tf + shift, last=e, O=s.o[cut], H=np.maximum.reduceat(s.h, cut), L=np.minimum.reduceat(s.l, cut), C=s.c[e], V=np.add.reduceat(s.v, cut))
        pc = np.r_[b["C"][0], b["C"][:-1]]
        b["TR"] = np.fmax(b["H"], pc) - np.fmin(b["L"], pc)
        b["A"] = ewm(b["TR"], 1 / 14)
        return b

    def at(s, minute):
        """row of the first minute at or after `minute`, -1 if the market is shut (more than 5 minutes late)"""
        j = int(np.searchsorted(s.t, minute))
        return j if j < s.n - 2 and s.t[j] - minute <= 5 else -1


def walk(m, j, d, D, T, e, flag=None, px=None, lim=False):
    """(points won, exit row). In at the open of row j (or at px), out at stop D, target T, the open after a flagged minute, or the open of row e."""
    e = min(e, m.n - 1)
    if px is None:
        px = m.o[j] + (m.sp[j] if d > 0 else 0)
    a, w = j, 64
    while a < e:
        b = min(e, a + w)
        sp = m.sp[a:b]
        bad, good = (px - m.l[a:b], m.h[a:b] - px) if d > 0 else (m.h[a:b] + sp - px, px - m.l[a:b] - sp)
        op = (m.o[a:b] - px) if d > 0 else (px - m.o[a:b] - sp)
        hs, ht = bad >= D, good >= T
        if a == j:
            ht[0] = False
        fx = np.zeros(b - a, bool)
        if flag is not None:                                                                  # minute x closed against us -> open of x+1; never the entry minute
            x = flag[max(a - 1, 0):b - 1]
            fx[len(fx) - len(x):] = x
            if a == j:
                fx[:2] = False
        i = [int(np.argmax(q)) if q.any() else 1 << 40 for q in (fx, hs, ht)]
        k = min(i)
        if k < 1 << 40:
            if i[0] == k:
                return op[k], a + k
            if i[1] == k:
                return (-D if (a + k == j) else min(-D, op[k])), a + k
            return max(T, op[k]), a + k
        a, w = b, w * 4
    return ((m.o[e] - px) if d > 0 else (px - m.o[e] - m.sp[e])), e


def rec(R, m, fam, ver, j, x, d, pts, unit):
    R.append((fam, ver, m.sym, int(m.t[j]), int(m.t[x]), d, pts / unit, pts / m.o[j] * 1e4, m.sp[j] / unit))


def po(C, A):
    return ewm((C - ewm(C, 2 / 22)) / (3 * A) * 100, .5)


def fam_a(m, R, lv=100., lo=570, his=(600, 660), tf=10, shift=0, vers=None, x1=95.):
    b, q = m.bars(tf, shift), m.bars(1)
    p, p1 = po(b["C"], b["A"]), po(q["C"], q["A"])
    prev, mi = np.r_[0, p[:-1]], b["end"] % 1440
    f1 = {1: p1 <= -x1, -1: p1 >= x1}
    up, dn = (p > lv) & (prev <= lv), (p < -lv) & (prev >= -lv)
    c10 = {1: b["last"][dn], -1: b["last"][up]}                                               # opposite cross
    for hi in his:
        for name, D, one in vers or (("no stop", INF, 1), ("no stop, no 1m exit", INF, 0), ("stop 1.5", 1.5, 1), ("stop 3", 3, 1), ("stop 1.5, no 1m exit", 1.5, 0), ("stop 3, no 1m exit", 3, 0)):
            busy = -1
            for k in np.flatnonzero((up | dn) & (mi >= lo) & (mi <= hi)):
                j, d = m.at(b["end"][k]), 1 if up[k] else -1
                if j < 0 or j <= busy:
                    continue
                e = int(np.searchsorted(m.t, b["end"][k] // 1440 * 1440 + 959))
                op = c10[d]
                z = np.searchsorted(op, j)
                if z < len(op):
                    e = min(e, int(op[z]) + 1)
                if e <= j + 1:
                    continue
                g, x = walk(m, j, d, D * b["A"][k] if D < INF else INF, INF, e, f1[d] if one else None)
                rec(R, m, "A PO10", f"{name}, to {hi // 60}:{hi % 60:02d}", j, x, d, g, (D if D < INF else 2) * b["A"][k])
                busy = x


def fam_b(m, R):
    at = pd.Series(m.h - m.l).rolling(60).mean().to_numpy()
    v5 = pd.Series(m.v).rolling(5).sum()
    vb = v5.rolling(60).mean().shift(5).to_numpy()
    v5 = v5.to_numpy()
    mv = np.r_[np.full(5, np.nan), m.c[5:] - m.c[:-5]]
    ok = np.r_[np.full(5, False), m.t[5:] - m.t[:-5] == 5] & (v5 >= 3 * vb) & (at > 0)
    pa = np.r_[np.full(5, np.nan), at[:-5]]
    for k in (3, 5):
        i = np.flatnonzero(ok & (np.abs(mv) >= k * pa * 5 ** .5))
        for hold in (5, 15, 30):
            busy = -1
            for a in i:
                j = a + 1
                if j <= busy or j >= m.n - hold - 2 or m.t[j] - m.t[a] > 2:
                    continue
                d = -1 if mv[a] > 0 else 1
                g, x = walk(m, j, d, INF, INF, j + hold)
                rec(R, m, "B1 cascade fade", f"{k}x, {hold} min", j, x, d, g, abs(mv[a]))
                busy = x
    b = m.bars(5)
    rg, va = b["H"] - b["L"], pd.Series(b["V"]).rolling(20).mean().to_numpy()
    for lab, base in (("literal", b["A"]), ("ATR before", np.r_[np.nan, b["A"][:-1]])):
        i = np.flatnonzero((rg > 3 * base) & (b["V"] > (4 if lab == "literal" else 3) * va))
        for tgt in ("2R", "half"):
            busy = -1
            for k in i:
                d = 1 if b["C"][k] < b["O"][k] else -1
                for q in (k + 1, k + 2):
                    if q >= len(rg) or d * (b["C"][q] - b["O"][q]) <= 0:
                        continue
                    j = m.at(b["end"][q])
                    if j < 0 or j <= busy:
                        break
                    px = m.o[j] + (m.sp[j] if d > 0 else 0)
                    st = min(b["L"][k:q + 1]) - .2 * b["A"][k] if d > 0 else max(b["H"][k:q + 1]) + .2 * b["A"][k] + m.sp[j]
                    D = d * (px - st)
                    T = 2 * D if tgt == "2R" else d * ((b["H"][k] + b["L"][k]) / 2 - px)
                    if D <= 2 * m.sp[j] or T <= m.sp[j]:
                        break
                    g, x = walk(m, j, d, D, T, int(np.searchsorted(m.t, m.t[j] + 1440)))
                    rec(R, m, "B2 cascade candle", f"{lab}, {tgt}", j, x, d, g, D)
                    busy = x
                    break


def fam_c(m, R):
    for tf in (3, 5):
        b = m.bars(tf)
        C, atr = b["C"], pd.Series(b["TR"]).rolling(14).mean().to_numpy()
        dc = np.abs(np.r_[0, np.diff(C)])
        er = np.abs(np.r_[np.full(15, np.nan), C[15:] - C[:-15]]) / pd.Series(dc).rolling(15).sum().to_numpy()
        mi = b["end"] % 1440
        for lab, dirs in (("buys", (1,)), ("both", (1, -1))):
            busy = -1
            for k in np.flatnonzero((er <= .35) & (mi >= 600) & (mi < 720)):
                j = m.at(b["end"][k])
                if j < 0 or j <= busy:
                    continue
                stopday = int(np.searchsorted(m.t, b["end"][k] // 1440 * 1440 + 720))
                z, best = min(j + 9, stopday), None
                for d in dirs:
                    lim = C[k] - d * atr[k]
                    hit = (m.l[j:z] + m.sp[j:z] < lim) if d > 0 else (m.h[j:z] > lim)
                    if hit.any() and (best is None or j + int(np.argmax(hit)) < best[0]):
                        best = (j + int(np.argmax(hit)), d, lim)
                if best is None:
                    busy = z - 1
                    continue
                a, d, lim = best
                D, T = 1.5 * atr[k], d * ((b["H"][k] + b["L"][k]) / 2 - lim)
                if T <= 0 or a + 1 >= stopday:
                    continue
                g, x = walk(m, a, d, D, T, min(a + 15, stopday), px=lim)
                rec(R, m, "C dip limit", f"{tf}m, {lab}", a, x, d, g, D)
                busy = x


def fam_d(m, R):
    ins = np.flatnonzero((m.mi >= 570) & (m.mi < 955))
    dd = m.day[ins]
    cut = np.flatnonzero(np.r_[True, dd[1:] != dd[:-1]])
    for a, z in zip(cut, np.r_[cut[1:], len(ins)]):
        i, e = ins[a], ins[z - 1] + 1
        if z - a < 300 or m.mi[i] > 572 or e - i != z - a:
            continue
        p, v = (m.h[i:e] + m.l[i:e] + m.c[i:e]) / 3, np.maximum(m.v[i:e], 1)
        cv = np.cumsum(v)
        w = np.cumsum(p * v) / cv
        s = np.sqrt(np.maximum(np.cumsum(p * p * v) / cv - w * w, 0))
        o, h, l, c = m.o[i:e], m.h[i:e], m.l[i:e], m.c[i:e]
        L, S = (l <= w - s) & (c > o) & (c < w), (h >= w + s) & (c < o) & (c > w)
        busy = -1
        for k in np.flatnonzero(L | S):
            j = i + k + 1
            if k < 15 or j <= busy or j >= e - 1:
                continue
            d = 1 if L[k] else -1
            px = m.o[j] + (m.sp[j] if d > 0 else 0)
            D, T = d * (px - (w[k] - d * 1.5 * s[k])), d * (w[k] - px)
            if D <= m.sp[j] or T <= 0:
                continue
            g, x = walk(m, j, d, D, T, min(j + 10, e))
            rec(R, m, "D VWAP 1 sigma", "literal", j, x, d, g, D)
            busy = x


def fam_fg(m, R):
    ins = np.flatnonzero((m.mi >= 570) & (m.mi < 955))
    dd = m.day[ins]
    cut = np.flatnonzero(np.r_[True, dd[1:] != dd[:-1]])
    S = []
    for a, z in zip(cut, np.r_[cut[1:], len(ins)]):
        i, e = ins[a], ins[z - 1] + 1
        if z - a > 300 and m.mi[i] <= 572:
            S.append((int(dd[a]), int(i), int(min(e, m.n - 1)), m.h[i:e].max(), m.l[i:e].min()))
    adr = pd.Series([q[3] - q[4] for q in S]).rolling(14).mean().shift(1).to_numpy()
    for n, (day, i, e, H, L) in enumerate(S):
        if not adr[n] > 0:
            continue
        wd = (day + 3) % 7                                                                    # 0 = Monday
        if wd == 0 and day - S[n - 1][0] == 3:
            fh = S[n - 1][3]
            for tm in (570, 600, 630):
                j = int(np.searchsorted(m.t, day * 1440 + tm))
                g0 = int(np.searchsorted(m.t, (day - 1) * 1440 + 1080))                       # Sunday 18:00
                hi = m.h[g0:j].max() if j > g0 else INF
                if j >= e - 1 or hi >= fh:
                    continue
                for lab, D in (("stop at the high", hi - m.o[j] + 2 * m.sp[j]), ("stop .25 ADR", .25 * adr[n])):
                    if D > 2 * m.sp[j]:
                        g, x = walk(m, j, -1, D, INF, e)
                        rec(R, m, "F Monday short", f"{tm // 60}:{tm % 60:02d}, {lab}", j, x, -1, g, D)
        r = int(np.searchsorted(m.t, day * 1440 + 585))
        if r - i < 13:
            continue
        rh, rl = m.h[i:r].max(), m.l[i:r].min()
        cu, cd = m.c[r:e - 1] > rh, m.c[r:e - 1] < rl
        for lab in ("weekday rule", "all days both"):
            sell_only = lab == "weekday rule" and wd not in (0, 2)
            q = cd if sell_only else cu | cd
            if not q.any():
                continue
            k = r + int(np.argmax(q))
            d, j = 1 if cu[k - r] else -1, k + 1
            D = d * (m.o[j] - (rl if d > 0 else rh)) + m.sp[j]
            if D <= 2 * m.sp[j] or j >= e - 1:
                continue
            for tn, T in (("1x", rh - rl), ("close", INF)):
                g, x = walk(m, j, d, D, T, e)
                rec(R, m, "G 15m range", f"{lab}, {tn}", j, x, d, g, D)


def job(a):
    sym, mult = a
    t0, m, R = time.time(), M(sym, mult), []
    for f in (fam_a, fam_b, fam_c, fam_d, fam_fg):
        f(m, R)
    d = pd.DataFrame(R, columns="fam ver sym tin tout d R bp cost".split())
    d["mult"] = mult
    print(sym, mult, len(d), f"{time.time() - t0:.0f}s", flush=True)
    return d


def stats(g):
    t = pd.to_datetime(g.tin, unit="m")
    p = [g.R[(t >= a) & (t < b)] for a, b in (("2016", "2023"), ("2023", "2025"), ("2025", "2027"))]
    day = g.groupby(g.tin // 1440).R.sum()
    e = np.r_[0, g.sort_values("tout").R.cumsum()]
    los, win = -g.R[g.R < 0].sum(), g.R[g.R > 0].sum()
    return pd.Series(dict(n=len(g), win=100 * (g.R > 0).mean(), avg=g.R.mean(), tot=g.R.sum(), p1=p[0].sum(), p2=p[1].sum(), p3=p[2].sum(), t=day.sum() / np.sqrt((day ** 2).sum()) if len(day) > 1 else 0, pf=win / los if los else 9, dd=(np.maximum.accumulate(e) - e).max(), cost=g.cost.median(), bp=g.bp.mean()))


if __name__ == "__main__":
    with Pool(6) as p:
        d = pd.concat(p.imap_unordered(job, [(s, x) for s in SYMS for x in (1.0, 2.0)], chunksize=1))
    d.to_pickle(OUT / "all.pkl")
    k = ["fam", "ver", "sym"]
    s = d[d["mult"] == 1].groupby(k)[["tin", "tout", "R", "bp", "cost"]].apply(stats)
    s["x2"] = d[d["mult"] == 2].groupby(k).R.sum()
    s["ok"] = (s.n >= 100) & (s[["p1", "p2", "p3", "x2"]] > 0).all(axis=1) & (s.t >= 3)
    s.to_pickle(OUT / "stats.pkl")
    pd.set_option("display.width", 250, "display.max_rows", 500, "display.max_columns", 30)
    for f, g in s.groupby("fam"):
        print(f"\n{f}: {len(g)} versions, {(g.tot > 0).sum()} make money, {(g[['p1', 'p2', 'p3']] > 0).all(axis=1).sum()} in all periods, {g.ok.sum()} pass; average {np.average(g.avg, weights=g.n):+.3f}R a trade")
        print(g.sort_values("t", ascending=False).head(7).round(2).to_string())
    print("\nLITERAL A"); print(s.loc["A PO10"].loc[["no stop, to 10:00", "no stop, to 11:00"]].round(2).to_string())
