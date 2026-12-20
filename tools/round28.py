"""Round 28: high reward-to-risk setups - fixed 10R / 20R / 30R targets and a 5R-trailing runner.

Plan (written before any result): results/ROUND28_PLAN.md
    python tools/round28.py run      -> results/round28/<tag>/trades_<SYM>.pkl   (tag = cost mode [+ _x<spread mult>])
    python tools/round28.py report   -> results/round28/results.txt
env: R27_MODE today (default) | net ; R28_SPX spread multiplier (default 1) ; R28_RAND 1 (default) | 0 (skip random control)
"""
from __future__ import annotations

import os
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round27  # noqa: E402,F401  (applies the cost mode in R27_MODE, also inside Pool workers)
import intraday_r6 as R6  # noqa: E402
import round7 as R7  # noqa: E402

MODE = os.environ["R27_MODE"]
SPX = float(os.environ.get("R28_SPX", "1"))
RAND = os.environ.get("R28_RAND", "1") == "1"
TAG = MODE + ("" if SPX == 1.0 else f"_x{SPX:g}")
OUT = ROOT / "results/round28"
FX = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
GROUPS = {"FX": FX, "GOLD": ["GOLD"], "CRYPTO": ["BTCUSD", "ETHUSD"]}
MARKETS = ["GOLD", "BTCUSD", "ETHUSD"] + FX
TG = (3.0, 5.0, 10.0, 20.0, 30.0)
EXITS = ("3R", "5R", "10R", "20R", "30R", "runner")
ELIGIBLE = ("10R", "20R", "30R", "runner")
TRAIL = 5.0
VARIANTS = ("A1", "A2", "B1", "B2", "C1", "C2", "D1", "D2")
NAMES = {"A1": "squeeze box 8h", "A2": "squeeze box 24h", "B1": "trend pullback 15m", "B2": "trend pullback 1h",
         "C1": "20-day breakout, tight stop", "C2": "55-day breakout, tight stop", "D1": "stop-hunt at yesterday's high/low",
         "D2": "stop-hunt at the Asian range"}
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
DOLLARS = 33.0
NR = 20
NONE = 10 ** 9
MIN = np.timedelta64(1, "m")
HR = np.timedelta64(1, "h")
DAY = np.timedelta64(1, "D")


# ------------------------------------------------------------------ market data, costs, trade path
class Mkt:
    def __init__(self, sym):
        M = R6.load_min(sym)
        self.sym = sym
        self.t = np.asarray(M["t"]).astype("datetime64[ns]")
        self.o, self.h, self.l, self.c = (np.asarray(M[k], float) for k in "ohlc")
        self.sp = np.asarray(M["sp"], float) * SPX
        self.mins = np.asarray(M["mins"])
        n = self.n = len(self.t)
        tdk = (self.t + np.timedelta64(7, "h")).astype("datetime64[D]")          # 17:00 New York day
        cut = np.flatnonzero(np.r_[True, tdk[1:] != tdk[:-1]])
        ends = np.r_[cut[1:], n]
        self.cut, self.ends, self.D = cut, ends, tdk[cut]
        DH, DL, DC = np.maximum.reduceat(self.h, cut), np.minimum.reduceat(self.l, cut), self.c[ends - 1]
        prev = np.r_[np.nan, DC[:-1]]
        tr = np.fmax(DH, prev) - np.fmin(DL, prev)
        self.atr = pd.Series(tr).rolling(14).mean().shift(1).to_numpy()
        ema = pd.Series(DC).ewm(span=50, adjust=False).mean().to_numpy()
        self.up = np.r_[False, DC[:-1] > ema[:-1]]
        self.dn = np.r_[False, DC[:-1] < ema[:-1]]
        self.hh = {N: pd.Series(DH).rolling(N).max().shift(1).to_numpy() for N in (20, 55)}
        self.ll = {N: pd.Series(DL).rolling(N).min().shift(1).to_numpy() for N in (20, 55)}
        nh = pd.Series((DH >= self.hh[20]).astype(float))
        nl = pd.Series((DL <= self.ll[20]).astype(float))
        self.fresh_up = (nh.rolling(10).max().shift(1) > 0).to_numpy()
        self.fresh_dn = (nl.rolling(10).max().shift(1) > 0).to_numpy()
        self.DH, self.DL = DH, DL
        self.di = np.repeat(np.arange(len(cut)), ends - cut)
        # swaps: nights between two times = cum[rk(t1)] - cum[rk(t0)] (same rule as round7.swap_cost, vectorised)
        self.lng, self.sht, triple, crypto = R7.swap_info(sym)
        self.ref = R7.swap_ref(sym)
        rk = (self.t - np.timedelta64(17, "h")).astype("datetime64[D]")
        cal = np.arange(rk[0], rk[-1] + 2 * DAY)
        wd = ((cal.astype("int64") + 3) % 7 + 1) % 7                            # MT5: 0 Sunday ... 5 Friday
        mult = np.ones(len(cal)) if crypto else (((wd >= 1) & (wd <= 5)) + 2 * (wd == triple)).astype(float)
        self.cum = np.cumsum(mult)
        self.rk = (rk - rk[0]).astype("int64")

    def idx_at(self, when):
        return int(np.searchsorted(self.t, when, "right")) - 1

    def swap(self, j, x, d, px):
        nights = self.cum[self.rk[x]] - self.cum[self.rk[j]]
        return nights * (self.lng if d > 0 else self.sht) * px / self.ref

    def sim(self, j, d, px, stop, end):
        """Entry filled at px in minute j. Stop checked from minute j (conservative), targets from minute j+1; stop wins
        ties. Longs exit at the bid, shorts at the ask. Returns R (after swaps) for EXITS and the last exit minute."""
        o, h, l, c, sp = self.o, self.h, self.l, self.c, self.sp
        risk = abs(px - stop)
        fill = np.full(6, np.nan)
        X = np.zeros(6, np.int64)
        pend, run, best, a = [0, 1, 2, 3, 4], True, -np.inf, j
        while a <= end and (pend or run):
            b = min(end, a + 2879)
            sl = slice(a, b + 1)
            if d > 0:
                adv, fav = l[sl] <= stop, (h[sl] - px) / risk
            else:
                adv, fav = h[sl] + sp[sl] >= stop, (px - l[sl] - sp[sl]) / risk
            if a == j:
                fav[0] = -np.inf
            s = int(np.argmax(adv)) if adv.any() else None
            cm = np.maximum.accumulate(np.maximum(fav, best))
            for q in list(pend):
                k = int(np.searchsorted(cm, TG[q]))
                if k < len(cm) and (s is None or k < s):
                    i = a + k
                    tp = px + d * TG[q] * risk
                    fill[q] = max(tp, o[i]) if d > 0 else min(tp, o[i] + sp[i])
                elif s is not None:
                    i = a + s
                    fill[q] = min(stop, o[i]) if d > 0 else max(stop, o[i] + sp[i])
                else:
                    continue
                X[q] = i
                pend.remove(q)
            if run:
                bp = np.r_[best, cm[:-1]]
                lvl = np.where(bp >= TRAIL, px + d * (bp - TRAIL) * risk, stop)
                lvl = np.maximum(lvl, stop) if d > 0 else np.minimum(lvl, stop)
                hit = (l[sl] <= lvl) if d > 0 else (h[sl] + sp[sl] >= lvl)
                if hit.any():
                    k = int(np.argmax(hit))
                    i = a + k
                    fill[5] = min(lvl[k], o[i]) if d > 0 else max(lvl[k], o[i] + sp[i])
                    X[5] = i
                    run = False
            best = cm[-1]
            a = b + 1
        for q in pend + ([5] if run else []):
            fill[q] = c[end] + (sp[end] if d < 0 else 0.0)
            X[q] = end
        R = np.array([((fill[q] - px) * d + self.swap(j, X[q], d, px)) / risk for q in range(6)])
        return R, int(X.max())

    def rand_trade(self, rng, j, d, ratio, dur):
        """Same clock time on a random day within +-60 days, same side, same stop in ATR units, same time limit."""
        for _ in range(6):
            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
            tt = self.t[j] + off * DAY
            j2 = int(np.searchsorted(self.t, tt))
            if j2 >= self.n - 2 or abs(self.t[j2] - tt) > 2 * MIN:
                continue
            a = self.atr[self.di[j2]]
            if not np.isfinite(a):
                continue
            dist = ratio * a
            if dist < 3 * self.sp[j2]:
                continue
            px = self.o[j2] + (self.sp[j2] if d > 0 else 0.0)
            end = self.idx_at(self.t[j2] + dur)
            if end <= j2:
                continue
            return self.sim(j2, d, px, px - d * dist, end)[0]
        return np.full(6, np.nan)


# ------------------------------------------------------------------ entries: yield (decision minute, fill minute, side, fill, stop, last minute)
def gen_A(m, W, k):
    win = f"{W}h"                                     # clock window (gold's daily 1-hour pause stays inside it)
    ix = pd.DatetimeIndex(m.t)
    hs = pd.Series(m.h, index=ix).rolling(win).max().to_numpy()
    ls = pd.Series(m.l, index=ix).rolling(win).min().to_numpy()
    cnt = pd.Series(1.0, index=ix).rolling(win).sum().to_numpy()
    cand = np.flatnonzero((m.mins % 60 == 59) & (cnt >= 0.8 * W * 60))   # no weekend inside the box
    atr = m.atr[m.di[cand]]
    box = hs[cand] - ls[cand]
    cand = cand[np.isfinite(atr) & (box > 0) & (box <= k * atr)]
    for i in cand:
        bh, bl = hs[i], ls[i]
        a, b = i + 1, min(m.n - 1, m.idx_at(m.t[i] + W * HR))
        if b < a:
            continue
        up, dn = m.h[a:b + 1] > bh, m.l[a:b + 1] < bl
        ku = int(np.argmax(up)) if up.any() else NONE
        kd = int(np.argmax(dn)) if dn.any() else NONE
        if ku == kd:
            continue
        if ku < kd:
            j = a + ku
            yield i, j, 1, max(bh, m.o[j]) + m.sp[j], bl - m.sp[i], m.idx_at(m.t[j] + 7 * DAY)
        else:
            j = a + kd
            yield i, j, -1, min(bl, m.o[j]), bh + 2 * m.sp[i], m.idx_at(m.t[j] + 7 * DAY)


def gen_B(m, bar):
    key = m.t.astype("datetime64[m]").astype(np.int64) // bar
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], m.n] - 1
    bh, bl, bc = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[last]
    ema = pd.Series(bc).ewm(span=20, adjust=False).mean().to_numpy()
    pull_dn = (pd.Series((bc < ema).astype(float)).rolling(6).max().shift(1) > 0).to_numpy()
    pull_up = (pd.Series((bc > ema).astype(float)).rolling(6).max().shift(1) > 0).to_numpy()
    hi3 = pd.Series(bh).rolling(3).max().shift(1).to_numpy()
    lo3 = pd.Series(bl).rolling(3).min().shift(1).to_numpy()
    lo6 = pd.Series(bl).rolling(6).min().to_numpy()
    hi6 = pd.Series(bh).rolling(6).max().to_numpy()
    day = m.di[last]
    L = m.up[day] & m.fresh_up[day] & pull_dn & (bc > hi3) & (bc > ema)
    S = m.dn[day] & m.fresh_dn[day] & pull_up & (bc < lo3) & (bc < ema)
    for b in np.flatnonzero(L | S):
        i = last[b]
        j = i + 1
        a = m.atr[day[b]]
        if j >= m.n or not np.isfinite(a):
            continue
        if L[b]:
            px, stop, d = m.o[j] + m.sp[j], lo6[b] - m.sp[i], 1
        else:
            px, stop, d = m.o[j], hi6[b] + 2 * m.sp[i], -1
        if abs(px - stop) > 0.5 * a:
            continue
        yield i, j, d, px, stop, m.idx_at(m.t[j] + 14 * DAY)


def gen_C(m, N):
    for k in range(len(m.cut)):
        a, H, L = m.atr[k], m.hh[N][k], m.ll[N][k]
        if not (np.isfinite(a) and np.isfinite(H) and np.isfinite(L)):
            continue
        r0, r1 = m.cut[k], m.ends[k]
        out = []
        if m.o[r0] < H:
            up = m.h[r0:r1] > H
            if up.any():
                j = r0 + int(np.argmax(up))
                out.append((j, j, 1, max(H, m.o[j]) + m.sp[j], H - 0.25 * a - m.sp[j], m.idx_at(m.t[j] + 28 * DAY)))
        if m.o[r0] > L:
            dn = m.l[r0:r1] < L
            if dn.any():
                j = r0 + int(np.argmax(dn))
                out.append((j, j, -1, min(L, m.o[j]), L + 0.25 * a + 2 * m.sp[j], m.idx_at(m.t[j] + 28 * DAY)))
        yield from sorted(out)


def gen_D(m, which):
    t, h, l, c, o, sp = m.t, m.h, m.l, m.c, m.o, m.sp
    for k in range(1, len(m.cut)):
        D = m.D[k].astype("datetime64[ns]")
        r0, r1 = m.cut[k], m.ends[k]
        r3 = int(np.searchsorted(t, D + 3 * HR))
        if r3 >= r1:
            continue
        if which == 1:
            PH, PL = m.DH[k - 1], m.DL[k - 1]
            okH = r3 == r0 or h[r0:r3].max() <= PH
            okL = r3 == r0 or l[r0:r3].min() >= PL
            rw = int(np.searchsorted(t, D + 16 * HR))
        else:
            ra = int(np.searchsorted(t, D - DAY + 19 * HR))
            if r3 - ra < 300:
                continue
            PH, PL, okH, okL = h[ra:r3].max(), l[ra:r3].min(), True, True
            rw = int(np.searchsorted(t, D + 11 * HR))
        end = int(np.searchsorted(t, D + 16 * HR + 55 * MIN, "right")) - 1
        out = []
        for d, ok in ((-1, okH), (1, okL)):
            if not ok or rw <= r3:
                continue
            poke = (h[r3:rw] > PH) if d < 0 else (l[r3:rw] < PL)
            if not poke.any():
                continue
            s0 = r3 + int(np.argmax(poke))
            lim = min(int(np.searchsorted(t, t[s0] + 60 * MIN, "right")), end)
            cc = np.arange(s0, lim)
            back = (m.mins[cc] % 5 == 4) & ((c[cc] < PH) if d < 0 else (c[cc] > PL))
            if not back.any():
                continue
            mm = int(cc[np.argmax(back)])
            j = mm + 1
            if d < 0:
                out.append((mm, j, -1, o[j], h[s0:mm + 1].max() + 2 * sp[mm], end))
            else:
                out.append((mm, j, 1, o[j] + sp[j], l[s0:mm + 1].min() - sp[mm], end))
        yield from sorted(out)


GENS = {"A1": lambda m: gen_A(m, 8, 0.30), "A2": lambda m: gen_A(m, 24, 0.60), "B1": lambda m: gen_B(m, 15),
        "B2": lambda m: gen_B(m, 60), "C1": lambda m: gen_C(m, 20), "C2": lambda m: gen_C(m, 55),
        "D1": lambda m: gen_D(m, 1), "D2": lambda m: gen_D(m, 2)}


def task(sym):
    t0 = time.time()
    m = Mkt(sym)
    rng = np.random.default_rng(2800 + MARKETS.index(sym))
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    res = {}
    for v, gen in GENS.items():
        busy, rows, rand = -1, [], []
        for i, j, d, px, stop, end in gen(m):
            if i <= busy or j <= busy or end <= j or (px - stop) * d <= 0:
                continue
            risk = abs(px - stop)
            if risk < 3 * m.sp[j]:
                continue
            R, xmax = m.sim(j, d, px, stop, end)
            busy = xmax
            a = m.atr[m.di[j]]
            dur = m.t[end] - m.t[j]
            rows.append((m.t[j], d, R, risk / a, px, risk, m.sp[j]))
            if RAND and b0 <= m.t[j] < b1:
                rand.append(np.array([m.rand_trade(rng, j, d, risk / a, dur) for _ in range(NR)]))
            else:
                rand.append(None)
        res[v] = {"T": np.array([r[0] for r in rows], "datetime64[ns]"), "d": np.array([r[1] for r in rows]),
                  "R": np.array([r[2] for r in rows]).reshape(-1, 6), "ratio": np.array([r[3] for r in rows]),
                  "px": np.array([r[4] for r in rows]), "risk": np.array([r[5] for r in rows]),
                  "sp": np.array([r[6] for r in rows]), "rand": rand}
    e0, e1 = (np.datetime64(x) for x in PER["EXAM"])
    mk = (m.t >= e0) & (m.t < e1)
    dk = (m.D >= e0.astype("datetime64[D]")) & np.isfinite(m.atr)
    note = {"spread": float(np.median(m.sp[mk])), "atr": float(np.median(m.atr[dk])), "price": float(np.median(m.c[mk]))}
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"sym": sym, "res": res, "note": note}, f)
    print(f"{sym} [{TAG}] done in {time.time() - t0:.0f}s: " + ", ".join(f"{v} {len(r['T'])}" for v, r in res.items()),
          flush=True)
    return sym


# ------------------------------------------------------------------ report
def load(tag):
    out = {}
    for sym in MARKETS:
        p = OUT / tag / f"trades_{sym}.pkl"
        if p.exists():
            with open(p, "rb") as f:
                out[sym] = pickle.load(f)
    return out


def pooled(data, group, v, q):
    T, R, S, RD = [], [], [], []
    for sym in GROUPS[group]:
        r = data[sym]["res"][v]
        T.append(r["T"])
        R.append(r["R"][:, q] if len(r["R"]) else np.zeros(0))
        S += [sym] * len(r["T"])
        RD += [x[:, q] if x is not None else None for x in r["rand"]]
    T, R = np.concatenate(T), np.concatenate(R)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o] if len(S) else np.array([]), [RD[i] for i in o]


def pst(T, R, a, b):
    m = (T >= np.datetime64(a)) & (T < np.datetime64(b)) & np.isfinite(R)
    n = int(m.sum())
    if n < 3:
        return {"n": n}
    r = R[m]
    s = pd.Series(r, index=pd.DatetimeIndex(T[m]))
    months = pd.period_range(a, pd.Timestamp(b) - pd.Timedelta(days=1), freq="M")
    mo = s.groupby(s.index.to_period("M")).sum().reindex(months, fill_value=0.0)
    td = mo.mean() / (mo.std(ddof=1) / np.sqrt(len(mo))) if mo.std(ddof=1) > 0 else 0.0
    yr = s.groupby(s.index.year).sum()
    eq = np.cumsum(r) * DOLLARS
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min())
    streak = run = 0
    for x in r:
        run = run + 1 if x <= 0 else 0
        streak = max(streak, run)
    return {"n": n, "avg": float(r.mean()), "td": float(td), "yrs_up": int((yr > 0).sum()), "yrs": int(len(yr)),
            "usd_mo": float(r.sum() * DOLLARS / len(months)), "win": float((r > 0).mean()),
            "avgwin": float(r[r > 0].mean()) if (r > 0).any() else 0.0, "streak": int(streak), "dd": dd,
            "mo_up": float((mo > 0).mean()), "big": float((r >= 9.5).mean())}


def rand_beat(T, R, RD, a, b, rng):
    m = (T >= np.datetime64(a)) & (T < np.datetime64(b)) & np.isfinite(R)
    idx = [i for i in np.flatnonzero(m) if RD[i] is not None]
    if not idx:
        return np.nan, np.nan
    A = np.array([RD[i] for i in idx])                    # trades x NR
    real = float(R[idx].mean())
    draws = []
    for _ in range(200):
        pick = A[np.arange(len(A)), rng.integers(0, NR, len(A))]
        draws.append(np.nanmean(pick))
    draws = np.array(draws)
    return float((draws < real).mean()), float(draws.mean())


def report():
    main, x15, net = load("today"), load("today_x1.5"), load("net")
    rng = np.random.default_rng(28)
    L = ["Round 28: high reward-to-risk setups (plan: results/ROUND28_PLAN.md). Today's XM costs; $ = R x $33.", ""]
    L.append("0. Today's spread as a share of a stop one-tenth of a day's range (2025-26 medians)")
    for sym in MARKETS:
        nt = main[sym]["note"]
        L.append(f"   {sym:7s} spread {nt['spread']:.5g}  daily range (ATR) {nt['atr']:.5g}  -> spread = "
                 f"{10 * nt['spread'] / nt['atr']:.0%} of a 1/10-ATR stop")
    L.append("")
    rows = []
    for g in GROUPS:
        for v in VARIANTS:
            for q, ex in enumerate(EXITS):
                T, R, S, RD = pooled(main, g, v, q)
                st = {p: pst(T, R, *PER[p]) for p in PER}
                mk = [pst(T[S == s], R[S == s], *PER["BUILD"]) for s in GROUPS[g]]
                mk_pos = sum(1 for x in mk if x["n"] >= 3 and x["avg"] > 0)
                beat, ravg = rand_beat(T, R, RD, *PER["BUILD"], rng) if ex in ELIGIBLE else (np.nan, np.nan)
                Tn, Rn, _, _ = pooled(net, g, v, q) if net else (T, R * np.nan, None, None)
                Tx, Rx, _, _ = pooled(x15, g, v, q) if x15 else (T, R * np.nan, None, None)
                old = pst(Tn, Rn, *PER["BUILD"])
                xb, xc = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"])
                B, C = st["BUILD"], st["CHECK"]
                need = {"FX": 4, "GOLD": 1, "CRYPTO": 2}[g]
                g1 = (B["n"] >= 100 and B["avg"] >= 0.20 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos >= need
                      and beat >= 0.95) if B["n"] >= 3 else False
                g2 = g1 and C["n"] >= 3 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
                E = st["EXAM"]
                g3 = g2 and E["n"] >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
                rows.append(dict(g=g, v=v, ex=ex, B=B, C=C, E=E, mk_pos=mk_pos, nmk=len(GROUPS[g]), beat=beat, ravg=ravg,
                                 old=old, xb=xb, xc=xc, g1=g1, g2=g2, g3=g3))

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    L.append("1. Every candidate (8 entries x 4 exits x 3 groups = 96), 2017-22 BUILD, sorted by average R")
    L.append("   group  entry exit   | trades win%  avg-win  avg R   $/mo   t    yrs  mkts+ random(beat) | old-spread avg |"
             " 2023-24 avg  t   | x1.5 spread 17-22 / 23-24 | gate")
    elig = sorted([r for r in rows if r["ex"] in ELIGIBLE], key=lambda r: -r["B"].get("avg", -9))
    for r in elig:
        B, C = r["B"], r["C"]
        gate = "PASS" if r["g3"] else ("pass 1-2, exam fail" if r["g2"] else ("pass 1" if r["g1"] else "fail"))
        L.append(f"   {r['g']:6s} {r['v']:5s} {r['ex']:6s} | {f(B, 'n', 'd'):>6s} {f(B, 'win', '.1%'):>6s} "
                 f"{f(B, 'avgwin', '+.1f'):>6s}  {f(B, 'avg', '+.3f'):>7s} {f(B, 'usd_mo', '+.1f'):>6s} {f(B, 'td', '.2f'):>5s} "
                 f"{B.get('yrs_up', 0)}/{B.get('yrs', 0)}  {r['mk_pos']}/{r['nmk']}  {r['ravg']:+.3f}({r['beat']:.0%}) | "
                 f"{f(r['old'], 'avg', '+.3f'):>7s} | {f(C, 'avg', '+.3f'):>7s} {f(C, 'td', '.2f'):>5s} | "
                 f"{f(r['xb'], 'avg', '+.3f'):>7s} / {f(r['xc'], 'avg', '+.3f'):>7s} | {gate}")
    L.append("")
    L.append("2. Reference only (cannot pass): 3R and 5R targets, 2017-22 average R / 2023-24 average R")
    for g in GROUPS:
        for v in VARIANTS:
            rr = [r for r in rows if r["g"] == g and r["v"] == v and r["ex"] in ("3R", "5R")]
            L.append(f"   {g:6s} {v}: " + "  ".join(f"{r['ex']} {f(r['B'], 'avg', '+.3f')} / {f(r['C'], 'avg', '+.3f')}"
                                                     f" (win {f(r['B'], 'win', '.0%')})" for r in rr))
    L.append("")
    L.append("3. Pain check, 2017-22 (eligible exits): longest losing streak and worst drop at $33 a trade")
    for r in elig[:20]:
        B = r["B"]
        L.append(f"   {r['g']:6s} {r['v']} {r['ex']:6s}: {f(B, 'n', 'd')} trades, win {f(B, 'win', '.1%')}, reached 10R+ "
                 f"{f(B, 'big', '.1%')}, longest losing streak {B.get('streak', 0)} (${B.get('streak', 0) * DOLLARS:,.0f}),"
                 f" worst drop ${B.get('dd', 0):,.0f}")
    L.append("")
    passers = [r for r in rows if r["g2"]]
    L.append(f"4. EXAM 2025-26 (only candidates that pass 1-2): {len(passers)}")
    for r in passers:
        E = r["E"]
        L.append(f"   {r['g']} {r['v']} {r['ex']}: {f(E, 'n', 'd')} trades, avg {f(E, 'avg', '+.3f')}R, "
                 f"${f(E, 'usd_mo', '+.1f')}/month, t {f(E, 'td', '.2f')}, worst drop ${E.get('dd', 0):,.0f} -> "
                 f"{'PASS' if r['g3'] else 'fail'}")
    L.append("")
    L.append(f"Summary: {sum(r['g1'] for r in elig)} pass step 1, {sum(r['g2'] for r in elig)} pass steps 1-2, "
             f"{sum(r['g3'] for r in elig)} pass all three (of {len(elig)}).")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    with open(OUT / "rows.pkl", "wb") as fh:
        pickle.dump(rows, fh)
    print(txt)


def extra():
    """Follow-up views on the candidates that passed: per period, overlap with the crypto Keltner bots, lot size."""
    import round20 as R20

    def monthly(T, R, a, b):
        s = pd.Series(R, index=pd.DatetimeIndex(T))
        s = s[(s.index >= a) & (s.index < b)]
        months = pd.period_range(a, pd.Timestamp(b) - pd.Timedelta(days=1), freq="M")
        return s.groupby(s.index.to_period("M")).sum().reindex(months, fill_value=0.0)
    KT, KR = [], []
    for sym in ("BTCUSD", "ETHUSD"):
        for t, r, _ in R20.simulate(sym, "BASE"):
            KT.append(t)
            KR.append(r)
    KT, KR = np.array(KT, "datetime64[ns]"), np.array(KR)
    k = KR[(KT >= np.datetime64("2017-01-01"))]
    L = ["Round 28 extra (python tools/round28.py extra)", "",
         f"Crypto Keltner bots (research copy, today's costs), 2017-26: {len(k)} trades, win {(k > 0).mean():.0%}, "
         f"{(k >= 10).sum()} trades >= 10R (best {k.max():.1f}R), average win {k[k > 0].mean():.2f}R vs average loss "
         f"{k[k <= 0].mean():.2f}R ({k[k > 0].mean() / -k[k <= 0].mean():.1f} : 1); best 10% of trades "
         f"{np.sort(k)[::-1][:len(k) // 10].sum():+.0f}R of {k.sum():+.0f}R total", ""]
    main = load("today")
    rows = pickle.load(open(OUT / "rows.pkl", "rb"))
    for r in [r for r in rows if r["g3"]]:
        T, R, S, _ = pooled(main, r["g"], r["v"], EXITS.index(r["ex"]))
        L.append(f"== {r['g']} {r['v']} ({NAMES[r['v']]}) {r['ex']}")
        for p, (a, b) in PER.items():
            st = pst(T, R, a, b)
            mc, mk = monthly(T, R, a, b), monthly(KT, KR, a, b)
            x = np.sort(R[(T >= np.datetime64(a)) & (T < np.datetime64(b))])[::-1]
            both = (mc + mk) * DOLLARS
            eq = both.cumsum()
            L.append(f"  {p}: {st['n']} trades, win {st['win']:.0%}, avg {st['avg']:+.2f}R, ${st['usd_mo']:+.0f}/month, "
                     f"t {st['td']:.2f}, worst drop ${st['dd']:,.0f}, longest losing streak {st['streak']}, months up "
                     f"{st['mo_up']:.0%}; best 5 trades {x[:5].sum():+.0f}R, the rest {x[5:].sum():+.0f}R; monthly corr with "
                     f"Keltner {np.corrcoef(mc, mk)[0, 1]:+.2f}; with Keltner ${both.mean():+.0f}/month, worst month-end drop "
                     f"${(eq - eq.cummax().clip(lower=0)).min():,.0f}")
        for sym, vmin in (("BTCUSD", 0.01), ("ETHUSD", 0.02)):
            q = main[sym]["res"][r["v"]]
            m = q["T"] >= np.datetime64("2025-01-01")
            L.append(f"  lot check {sym} 2025-26: smallest position ({vmin} lot) risks ${np.median(q['risk'][m] * vmin):.1f} "
                     f"(max ${(q['risk'][m] * vmin).max():.1f}); $33 risk = ${np.median(33 / (q['risk'][m] / q['px'][m])):,.0f} "
                     f"notional (max ${(33 / (q['risk'][m] / q['px'][m])).max():,.0f}); XM crypto margin 1% (MT5, 1:100)")
        L.append("")
    txt = "\n".join(L)
    (OUT / "extra.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "extra":
        extra()
    elif sys.argv[1] == "run":
        t0 = time.time()
        syms = sys.argv[2:] or MARKETS
        with Pool(min(4, len(syms))) as p:
            for s in p.imap_unordered(task, syms):
                pass
        print(f"[{TAG}] all done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
