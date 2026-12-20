"""Round 30: catch the big move, predict when it ends, reverse.

Plan (written before any result): results/ROUND30_PLAN.md
    python tools/round30.py label [SYM ...]      -> results/round30/rows_<SYM>.pkl, swings_<SYM>.pkl
    python tools/round30.py fit                  -> results/round30/scores.pkl
    python tools/round30.py trade                -> results/round30/<tag>/trades_<SYM>.pkl   (tag = cost mode)
      (R28_SPX=1.5 ... trade -> today_x1.5 ; R27_MODE=net ... trade -> net; random control only in "today")
    python tools/round30.py report               -> results/round30/results.txt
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
import round29 as R29  # noqa: E402  (round28 engine + tick-volume capture + news times)

R28 = R29.R28
OUT = ROOT / "results/round30"
MARKETS, GROUPS, PER = R28.MARKETS, R28.GROUPS, R28.PER
TAG = R28.TAG
DOLLARS = 33.0
KS = (0.5, 1.0, 2.0)
KN = {0.5: "k0.5", 1.0: "k1", 2.0: "k2"}
RULES = ("BET", "ALWAYS-IN", "CONFIDENT")
LIMIT = np.timedelta64(20, "D")
MIN = np.timedelta64(1, "m")
DAY = np.timedelta64(1, "D")
START = np.datetime64("2017-01-01")
FEATS = ["mkt", "hour", "dow", "news_to", "news_since", "rng1", "rng4", "rng24", "rng_today", "rng_yday", "atr5_50",
         "vol_ratio", "sp_atr", "ret1", "ret4", "ret24", "ret5d", "ret20d", "d20h", "d20l", "d55h", "d55l", "ema50",
         "pos_today", "pos24", "pos5d", "zz_dir", "zz_leg", "zz_age", "zz_retr", "rsi14h", "rsi2h", "rsi14d", "updays",
         "ema20h", "ema100h", "bbz"]
CATEG = {"mkt", "hour", "dow"}
NR = 20


def rsi(x, n):
    dx = np.diff(x, prepend=np.nan)
    up = pd.Series(np.clip(dx, 0, None)).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    dn = pd.Series(np.clip(-dx, 0, None)).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(dn > 0, 100 - 100 / (1 + up / dn), 100.0)


def zigzag(x, thr):
    """Causal zigzag on closes x with reversal size thr[i]. Returns per-bar (direction, leg size from the last
    confirmed turning point, bars since it, pull-back from the current extreme) and the confirmed turning points."""
    n = len(x)
    st, leg, age, retr = (np.full(n, np.nan) for _ in range(4))
    piv = []
    d, ext, ext_i, pv, pv_i = 0, np.nan, 0, np.nan, 0
    hi = lo = np.nan
    hi_i = lo_i = 0
    for i in range(n):
        xi, th = x[i], thr[i]
        if not np.isfinite(th):
            continue
        if d == 0:
            if not np.isfinite(hi) or xi > hi:
                hi, hi_i = xi, i
            if not np.isfinite(lo) or xi < lo:
                lo, lo_i = xi, i
            if xi - lo >= th:
                d, pv, pv_i, ext, ext_i = 1, lo, lo_i, xi, i
                piv.append((lo_i, lo))
            elif hi - xi >= th:
                d, pv, pv_i, ext, ext_i = -1, hi, hi_i, xi, i
                piv.append((hi_i, hi))
            else:
                continue
        elif d == 1:
            if xi > ext:
                ext, ext_i = xi, i
            elif ext - xi >= th:
                piv.append((ext_i, ext))
                d, pv, pv_i, ext, ext_i = -1, ext, ext_i, xi, i
        else:
            if xi < ext:
                ext, ext_i = xi, i
            elif xi - ext >= th:
                piv.append((ext_i, ext))
                d, pv, pv_i, ext, ext_i = 1, ext, ext_i, xi, i
        st[i], leg[i], age[i], retr[i] = d, xi - pv, i - pv_i, xi - ext
    return st, leg, age, retr, piv


def first_moves(m, j, ref, a, end):
    """For each k: +1 if the bid gets k ATR above ref before k ATR below it (from minute j), -1 the other way,
    0 if both in the same minute, None if neither by `end`; and the minute it was decided."""
    out = {}
    pend = list(KS)
    ch, cl = -np.inf, np.inf
    a0, size = j, 360
    while a0 <= end and pend:
        b = min(end, a0 + size - 1)
        hh = np.maximum(np.maximum.accumulate(m.h[a0:b + 1]), ch) - ref
        ll = ref - np.minimum(np.minimum.accumulate(m.l[a0:b + 1]), cl)
        for k in list(pend):
            lev = k * a
            iu, idn = int(np.searchsorted(hh, lev)), int(np.searchsorted(ll, lev))
            if iu < len(hh) or idn < len(ll):
                out[k] = ((1 if iu < idn else (-1 if idn < iu else 0)), a0 + min(iu, idn))
                pend.remove(k)
        ch, cl = ref + hh[-1], ref - ll[-1]
        a0, size = b + 1, 2880
    for k in pend:
        out[k] = (None, None)
    return out


# ------------------------------------------------------------------ stage 1: features, labels, swings
def label(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    v = R29._V.pop(sym)
    n = m.n
    key = m.t.astype("datetime64[h]")
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], n] - 1
    bh, bl, bc, bv = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[last], np.add.reduceat(v, cut)
    tc = m.t[last] + MIN
    day = m.di[last]
    atr = m.atr[day]
    ix = pd.DatetimeIndex(tc)

    def roll(x, w, f):
        return getattr(pd.Series(x, index=ix).rolling(w), f)().to_numpy()

    hi4, lo4, hi24, lo24 = roll(bh, "4h", "max"), roll(bl, "4h", "min"), roll(bh, "24h", "max"), roll(bl, "24h", "min")
    hi5d, lo5d = roll(bh, "120h", "max"), roll(bl, "120h", "min")

    def ago(hours):
        k = np.searchsorted(tc, tc - np.timedelta64(hours, "h"), "right") - 1
        o = np.full(len(tc), np.nan)
        ok = k >= 0
        o[ok] = bc[k[ok]]
        return o

    c1, c4, c24, c5d, c20d = (ago(x) for x in (1, 4, 24, 120, 480))
    dhi = pd.Series(bh).groupby(day).cummax().to_numpy()
    dlo = pd.Series(bl).groupby(day).cummin().to_numpy()
    DC = m.c[m.ends - 1]
    prev = np.r_[np.nan, DC[:-1]]
    tr = np.fmax(m.DH, prev) - np.fmin(m.DL, prev)
    a5 = pd.Series(tr).rolling(5).mean().shift(1).to_numpy()[day]
    a50 = pd.Series(tr).rolling(50).mean().shift(1).to_numpy()[day]
    ema = pd.Series(DC).ewm(span=50, adjust=False).mean().shift(1).to_numpy()[day]
    yrng = np.r_[np.nan, (m.DH - m.DL)[:-1]][day]
    rsid = np.r_[np.nan, rsi(DC, 14)[:-1]][day]
    sg = np.sign(np.diff(DC, prepend=np.nan))
    run = np.zeros(len(DC))
    for q in range(1, len(DC)):
        run[q] = (run[q - 1] + sg[q] if np.sign(run[q - 1]) == sg[q] else sg[q]) if np.isfinite(sg[q]) else 0
    upd = np.r_[np.nan, run[:-1]][day]
    hour = m.mins[last] // 60
    vavg = (pd.DataFrame({"h": hour, "v": bv}).groupby("h")["v"]
            .transform(lambda s: s.rolling(20).mean().shift(1)).to_numpy())
    ev = R29.news_times()
    kk = np.searchsorted(ev, tc, "left")
    news_to = np.where(kk < len(ev), (ev[np.minimum(kk, len(ev) - 1)] - tc) / MIN, 1e9)
    news_since = np.where(kk > 0, (tc - ev[np.maximum(kk - 1, 0)]) / MIN, 1e9)
    r14, r2 = rsi(bc, 14), rsi(bc, 2)
    e20 = pd.Series(bc).ewm(span=20, adjust=False).mean().to_numpy()
    e100 = pd.Series(bc).ewm(span=100, adjust=False).mean().to_numpy()
    sma, sd = pd.Series(bc).rolling(20).mean().to_numpy(), pd.Series(bc).rolling(20).std().to_numpy()
    zst, zleg, zage, zretr, _ = zigzag(bc, 1.0 * atr)
    swings = {}
    for k in KS:
        piv = zigzag(bc, k * atr)[4]
        swings[k] = [(tc[i0], tc[i1], abs(p1 - p0) / (k * atr[i0]), (i1 - i0), float(np.median(m.sp[cut[i0]:last[i1] + 1]))
                      / (k * atr[i0])) for (i0, p0), (i1, p1) in zip(piv[:-1], piv[1:])]
    j_all = last + 1
    ok = ((m.mins[last] % 60 == 59) & (j_all < n) & np.isfinite(atr) & (atr > 0) & (tc >= START)
          & np.isfinite(c20d) & np.isfinite(a50) & np.isfinite(ema) & np.isfinite(yrng))
    jj = np.minimum(j_all, n - 1)
    ok &= (m.t[jj] - m.t[last]) <= 5 * MIN
    B = np.flatnonzero(ok)
    hh20, ll20, hh55, ll55 = m.hh[20][day], m.ll[20][day], m.hh[55][day], m.ll[55][day]
    rows = []
    for b in B:
        j = last[b] + 1
        a = atr[b]
        end = m.idx_at(m.t[j] + LIMIT)
        r = {"T": tc[b], "tj": m.t[j], "atr": a, "sp": m.sp[j], "mkt": MARKETS.index(sym), "hour": int(hour[b]),
             "dow": int((tc[b].astype("datetime64[D]").astype("int64") + 3) % 7),
             "news_to": min(news_to[b], 1440.0), "news_since": min(news_since[b], 1440.0),
             "rng1": (bh[b] - bl[b]) / a, "rng4": (hi4[b] - lo4[b]) / a, "rng24": (hi24[b] - lo24[b]) / a,
             "rng_today": (dhi[b] - dlo[b]) / a, "rng_yday": yrng[b] / a, "atr5_50": a5[b] / a50[b],
             "vol_ratio": bv[b] / vavg[b] if vavg[b] > 0 else np.nan, "sp_atr": m.sp[j] / a,
             "ret1": (bc[b] - c1[b]) / a, "ret4": (bc[b] - c4[b]) / a, "ret24": (bc[b] - c24[b]) / a,
             "ret5d": (bc[b] - c5d[b]) / a, "ret20d": (bc[b] - c20d[b]) / a,
             "d20h": (bc[b] - hh20[b]) / a, "d20l": (bc[b] - ll20[b]) / a, "d55h": (bc[b] - hh55[b]) / a,
             "d55l": (bc[b] - ll55[b]) / a, "ema50": (bc[b] - ema[b]) / a,
             "pos_today": (bc[b] - dlo[b]) / (dhi[b] - dlo[b]) if dhi[b] > dlo[b] else np.nan,
             "pos24": (bc[b] - lo24[b]) / (hi24[b] - lo24[b]) if hi24[b] > lo24[b] else np.nan,
             "pos5d": (bc[b] - lo5d[b]) / (hi5d[b] - lo5d[b]) if hi5d[b] > lo5d[b] else np.nan,
             "zz_dir": zst[b], "zz_leg": zleg[b] / a, "zz_age": zage[b], "zz_retr": zretr[b] / a,
             "rsi14h": r14[b], "rsi2h": r2[b], "rsi14d": rsid[b], "updays": upd[b],
             "ema20h": (bc[b] - e20[b]) / a, "ema100h": (bc[b] - e100[b]) / a,
             "bbz": (bc[b] - sma[b]) / sd[b] if sd[b] > 0 else np.nan}
        for k, (y, x) in first_moves(m, j, bc[b], a, end).items():
            r[f"y_{KN[k]}"] = np.nan if y in (None, 0) else float(y > 0)
            r[f"tres_{KN[k]}"] = m.t[x] if x is not None else np.datetime64("NaT")
        rows.append(r)
    df = pd.DataFrame(rows)
    df.insert(0, "sym", sym)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_pickle(OUT / f"rows_{sym}.pkl")
    with open(OUT / f"swings_{sym}.pkl", "wb") as f:
        pickle.dump(swings, f)
    print(f"{sym}: {len(df)} hours in {time.time() - t0:.0f}s", flush=True)
    return sym


# ------------------------------------------------------------------ stage 2: walk-forward models
WINDOWS = {"A": ("2023-01-01", ("BUILD", "CHECK")), "B": ("2025-01-01", ("EXAM",))}


def period(T):
    out = np.full(len(T), "", object)
    for p, (a, b) in PER.items():
        out[(T >= np.datetime64(a)) & (T < np.datetime64(b))] = p
    return out


def fit():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    scores, quality = {}, []
    for g in GROUPS:
        df = pd.concat([pd.read_pickle(OUT / f"rows_{s}.pkl") for s in GROUPS[g]], ignore_index=True)
        per = period(df["T"].to_numpy())
        X = df[FEATS].to_numpy(float)
        cat = np.array([f in CATEG for f in FEATS])
        for k in KS:
            y = df[f"y_{KN[k]}"].to_numpy(float)
            tres = df[f"tres_{KN[k]}"].to_numpy()
            p = np.full(len(df), np.nan)
            for w, (cutoff, pers) in WINDOWS.items():
                cdt = np.datetime64(cutoff)
                tr = (df["T"].to_numpy() < cdt) & np.isfinite(y) & (tres < cdt)
                clf = HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05, min_samples_leaf=1000,
                                                     categorical_features=cat, early_stopping=False, random_state=30)
                clf.fit(X[tr], y[tr].astype(int))
                sc = np.isin(per, pers)
                p[sc] = clf.predict_proba(X[sc])[:, 1]
            for s in GROUPS[g]:
                scores.setdefault(s, {})[k] = p[df["sym"].to_numpy() == s]
            for pr in PER:
                mk = (per == pr) & np.isfinite(y)
                yy, pp = y[mk], p[mk]
                conf = np.abs(pp - 0.5)
                top = conf >= np.quantile(conf, 0.9)
                acc = float(((pp > 0.5) == (yy > 0.5)).mean())
                quality.append(dict(g=g, k=k, per=pr, n=int(mk.sum()), up=float(yy.mean()), acc=acc,
                                    acc_top=float(((pp[top] > 0.5) == (yy[top] > 0.5)).mean()),
                                    auc=float(roc_auc_score(yy, pp)),
                                    share55=float(((p[per == pr] >= 0.55) | (p[per == pr] <= 0.45)).mean())))
            print(f"fit {g} k{k}: " + ", ".join(f"{q['per']} right {q['acc']:.3f} (top tenth {q['acc_top']:.3f}) AUC "
                                              f"{q['auc']:.3f} confident {q['share55']:.1%}" for q in quality[-3:]), flush=True)
    with open(OUT / "scores.pkl", "wb") as f:
        pickle.dump({"scores": scores, "quality": quality}, f)


# ------------------------------------------------------------------ stage 3: the trading rules
def first_stop(m, a, b, d, stop):
    while a <= b:
        e = min(b, a + 2879)
        hit = (m.l[a:e + 1] <= stop) if d > 0 else (m.h[a:e + 1] + m.sp[a:e + 1] >= stop)
        if hit.any():
            return a + int(np.argmax(hit))
        a = e + 1
    return None


def stop_fill(m, s, d, stop):
    return min(stop, m.o[s]) if d > 0 else max(stop, m.o[s] + m.sp[s])


def bracket(m, j, d, px, risk, end):
    """Target and stop both k ATR away; stop checked from j, target from j+1; stop wins ties; time exit at end."""
    stop, tp = px - d * risk, px + d * risk
    a = j
    while a <= end:
        e = min(end, a + 2879)
        sl = slice(a, e + 1)
        if d > 0:
            adv, fav = m.l[sl] <= stop, m.h[sl] >= tp
        else:
            adv, fav = m.h[sl] + m.sp[sl] >= stop, m.l[sl] + m.sp[sl] <= tp
        if a == j:
            fav[0] = False
        s = int(np.argmax(adv)) if adv.any() else None
        f = int(np.argmax(fav)) if fav.any() else None
        if s is not None and (f is None or s <= f):
            return a + s, stop_fill(m, a + s, d, stop)
        if f is not None:
            i = a + f
            return i, (max(tp, m.o[i]) if d > 0 else min(tp, m.o[i] + m.sp[i]))
        a = e + 1
    return end, m.c[end] + (m.sp[end] if d < 0 else 0.0)


def held(m, j, d, px, risk, end):
    """Held from j to the open of minute `end` (time exit) unless the safety stop is hit first."""
    stop = px - d * risk
    s = first_stop(m, j, end - 1, d, stop)
    if s is not None:
        return s, stop_fill(m, s, d, stop)
    return end, m.o[end] + (m.sp[end] if d < 0 else 0.0)


def rvalue(m, j, x, d, px, fill, risk):
    return ((fill - px) * d + m.swap(j, x, d, px)) / risk


def want_of(rule, p, pos):
    if rule == "ALWAYS-IN":
        return 1 if p >= 0.52 else (-1 if p <= 0.48 else pos)
    if pos == 0:
        return 1 if p >= 0.55 else (-1 if p <= 0.45 else 0)
    if pos > 0:
        return -1 if p <= 0.45 else (0 if p < 0.50 else 1)
    return 1 if p >= 0.55 else (0 if p > 0.50 else -1)


def run_rules(m, df, P):
    J = np.searchsorted(m.t, df["tj"].to_numpy().astype("datetime64[ns]"))
    J = np.minimum(J, m.n - 1)
    okj = m.t[J] == df["tj"].to_numpy().astype("datetime64[ns]")
    T, A = df["T"].to_numpy(), df["atr"].to_numpy()
    out = {}
    for k in KS:
        p = P[k]
        good = np.flatnonzero(okj & np.isfinite(p))
        for rule in RULES:
            tr = []
            if rule == "BET":
                busy = -1
                for r in good:
                    j = J[r]
                    if j <= busy or 0.45 < p[r] < 0.55:
                        continue
                    d = 1 if p[r] >= 0.55 else -1
                    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                    risk = k * A[r]
                    end = m.idx_at(m.t[j] + LIMIT)
                    x, fill = bracket(m, j, d, px, risk, end)
                    tr.append((T[r], m.t[j], d, rvalue(m, j, x, d, px, fill, risk), m.t[x], k * A[r] / px))
                    busy = x
            else:
                pos, px, risk, jin, chk = 0, 0.0, 0.0, 0, 0
                tin = None
                for r in good:
                    j = J[r]
                    if pos != 0:
                        stop = px - pos * risk
                        s = first_stop(m, chk, j - 1, pos, stop)
                        if s is not None:
                            tr.append((tin, m.t[jin], pos, rvalue(m, jin, s, pos, px, stop_fill(m, s, pos, stop), risk),
                                       m.t[s], risk / px))
                            pos = 0
                        else:
                            chk = j
                    w = want_of(rule, p[r], pos)
                    if w != pos:
                        if pos != 0:
                            fill = m.o[j] + (m.sp[j] if pos < 0 else 0.0)
                            tr.append((tin, m.t[jin], pos, rvalue(m, jin, j, pos, px, fill, risk), m.t[j], risk / px))
                            pos = 0
                        if w != 0:
                            pos, px, risk, jin, chk, tin = w, m.o[j] + (m.sp[j] if w > 0 else 0.0), k * A[r], j, j, T[r]
                if pos != 0:
                    e = m.n - 1
                    stop = px - pos * risk
                    s = first_stop(m, chk, e, pos, stop)
                    x, fill = (s, stop_fill(m, s, pos, stop)) if s is not None else (e, m.c[e] + (m.sp[e] if pos < 0 else 0))
                    tr.append((tin, m.t[jin], pos, rvalue(m, jin, x, pos, px, fill, risk), m.t[x], risk / px))
            out[(k, rule)] = tr
    return out


def rand_for(m, rng, tj, d, ratio_atr, dur, rule, k):
    """Same market, same side, same clock time on a random day within +-60 days, same safety stop (k ATR), held as long
    (BET: same k-ATR bracket)."""
    for _ in range(6):
        off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
        tt = np.datetime64(tj, "ns") + off * DAY
        j = int(np.searchsorted(m.t, tt))
        if j >= m.n - 2 or abs(m.t[j] - tt) > 2 * MIN:
            continue
        a = m.atr[m.di[j - 1]]
        if not np.isfinite(a):
            continue
        risk = k * a
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        if rule == "BET":
            end = m.idx_at(m.t[j] + LIMIT)
            x, fill = bracket(m, j, d, px, risk, end)
        else:
            end = m.idx_at(m.t[j] + dur)
            if end <= j:
                continue
            x, fill = held(m, j, d, px, risk, end)
        return rvalue(m, j, x, d, px, fill, risk)
    return np.nan


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    df = pd.read_pickle(OUT / f"rows_{sym}.pkl")
    with open(OUT / "scores.pkl", "rb") as f:
        P = pickle.load(f)["scores"][sym]
    res = run_rules(m, df, P)
    rand = {}
    if TAG == "today":
        rng = np.random.default_rng(3000 + MARKETS.index(sym))
        c0 = np.datetime64(PER["CHECK"][0])
        for key, tr in res.items():
            k, rule = key
            rand[key] = [np.array([rand_for(m, rng, tj, d, None, tx - tj, rule, k) for _ in range(NR)]) if T >= c0 else None
                         for (T, tj, d, R, tx, _) in tr]
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"{sym} [{TAG}] trades done in {time.time() - t0:.0f}s: "
          + ", ".join(f"k{k} {r[:3]} {len(v)}" for (k, r), v in res.items()), flush=True)
    return sym


# ------------------------------------------------------------------ stage 4: report
def load_tag(tag):
    out = {}
    for s in MARKETS:
        p = OUT / tag / f"trades_{s}.pkl"
        if p.exists():
            with open(p, "rb") as f:
                out[s] = pickle.load(f)
    return out


def pooled(data, g, key, with_rand=False):
    T, R, S, RD = [], [], [], []
    for s in GROUPS[g]:
        tr = data[s]["res"][key]
        T += [x[0] for x in tr]
        R += [x[3] for x in tr]
        S += [s] * len(tr)
        if with_rand:
            RD += data[s]["rand"][key]
    T = np.array(T, "datetime64[ns]")
    R = np.array(R, float)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], ([RD[i] for i in o] if with_rand else None)


def report():
    pst = R28.pst
    rng = np.random.default_rng(30)
    main, x15, net = load_tag("today"), load_tag("today_x1.5"), load_tag("net")
    with open(OUT / "scores.pkl", "rb") as f:
        S = pickle.load(f)
    L = ["Round 30: catch the big move, predict when it ends, reverse (plan: results/ROUND30_PLAN.md). Today's XM costs; "
         "1R = k daily ranges (ATR) at entry; $ = R x $33.", ""]
    L.append("A. The best case with hindsight: every swing of at least k ATR (hourly closes), bought at the exact bottom and "
             "sold at the exact top. Per market per month.")
    for g in GROUPS:
        for k in KS:
            parts = []
            for p, (a, b) in PER.items():
                months = (pd.Timestamp(b) - pd.Timestamp(a)).days / 30.44
                sw = []
                for s in GROUPS[g]:
                    with open(OUT / f"swings_{s}.pkl", "rb") as f:
                        sw += [x for x in pickle.load(f)[k] if np.datetime64(a) <= x[0] < np.datetime64(b)]
                if not sw:
                    continue
                sz = np.array([x[2] for x in sw])
                hrs = np.array([x[3] for x in sw])
                cost = np.array([x[4] for x in sw])
                nm = len(GROUPS[g])
                parts.append(f"{p} {len(sw) / nm / months:5.1f} swings, avg {sz.mean():.2f}R ({sz.mean() * k:.2f} ATR) over "
                             f"{np.median(hrs):.0f}h, perfect {sz.sum() / nm / months:6.1f}R = ${sz.sum() / nm / months * DOLLARS:,.0f}"
                             f" (after spread ${(sz - cost).sum() / nm / months * DOLLARS:,.0f})")
            L.append(f"   {g:6s} k={k:<3g}: " + " | ".join(parts))
    L.append("")
    L.append("B. How often the model calls the direction of the next k-ATR move right (coin toss 50%); its most confident "
             "tenth of hours; share of hours with p >= 0.55 or <= 0.45")
    for q in S["quality"]:
        L.append(f"   {q['g']:6s} k={q['k']:<3g} {q['per']:5s} ({'in-sample' if q['per'] == 'BUILD' else 'UNSEEN':9s}): "
                 f"up-first {q['up']:.1%} of hours, model right {q['acc']:.1%}, most confident tenth right {q['acc_top']:.1%},"
                 f" AUC {q['auc']:.3f}, confident hours {q['share55']:.1%}")
    L.append("")
    rows = []
    for g in GROUPS:
        for k in KS:
            for rule in RULES:
                key = (k, rule)
                T, R, Sy, RD = pooled(main, g, key, with_rand=True)
                st = {p: pst(T, R, *PER[p]) for p in PER}
                Tx, Rx, _, _ = pooled(x15, g, key) if x15 else (T, R * np.nan, None, None)
                Tn, Rn, _, _ = pooled(net, g, key) if net else (T, R * np.nan, None, None)
                xs = {p: pst(Tx, Rx, *PER[p]) for p in PER}
                old = {p: pst(Tn, Rn, *PER[p]) for p in PER}
                mk = [pst(T[Sy == s], R[Sy == s], *PER["CHECK"]) for s in GROUPS[g]]
                mk_pos = sum(1 for x in mk if x["n"] >= 3 and x["avg"] > 0)
                beat, ravg = {}, {}
                for p in ("CHECK", "EXAM"):
                    a, b = PER[p]
                    idx = [i for i in np.flatnonzero((T >= np.datetime64(a)) & (T < np.datetime64(b))) if RD[i] is not None]
                    if len(idx) >= 3:
                        Aa = np.array([RD[i] for i in idx])
                        draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
                        beat[p], ravg[p] = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
                    else:
                        beat[p], ravg[p] = np.nan, np.nan
                C, E = st["CHECK"], st["EXAM"]
                need = {"FX": 4, "GOLD": 1, "CRYPTO": 2}[g]
                g1 = (C["n"] >= 50 and C["avg"] >= 0.05 and C["td"] >= 2.0 and mk_pos >= need and beat["CHECK"] >= 0.95
                      and xs["CHECK"].get("avg", -1) > 0) if C["n"] >= 3 else False
                g2 = g1 and E["n"] >= 3 and E["avg"] > 0 and E["usd_mo"] > 0 and xs["EXAM"].get("avg", -1) > 0
                rows.append(dict(g=g, k=k, rule=rule, st=st, xs=xs, old=old, mk_pos=mk_pos, nmk=len(GROUPS[g]),
                                 beat=beat, ravg=ravg, g1=g1, g2=g2))

    def f(st, key, fmt):
        return format(st[key], fmt) if st.get("n", 0) >= 3 and key in st else "-"

    L.append("C. The 27 trading systems (2017-22 = in-sample reference; 2023-24 and 2025-26 unseen)")
    L.append("   group  k    rule      | 17-22 avg | 2023-24: trades /mo  win%   avg R  $/mo    t  mkts+ random avg(beat) x1.5 |"
             " 2025-26: trades  avg R  $/mo  random(beat) x1.5 | gate")
    for r in rows:
        B, C, E = r["st"]["BUILD"], r["st"]["CHECK"], r["st"]["EXAM"]
        gate = "PASS" if r["g2"] else ("pass 2023-24, fail 2025-26" if r["g1"] else "fail")
        tpm = C["n"] / 24 if C.get("n", 0) else 0
        L.append(f"   {r['g']:6s} {r['k']:<4g} {r['rule']:9s} | {f(B, 'avg', '+.3f'):>7s} | {f(C, 'n', 'd'):>6s} {tpm:4.0f} "
                 f"{f(C, 'win', '.0%'):>5s} {f(C, 'avg', '+.3f'):>7s} {f(C, 'usd_mo', '+.0f'):>5s} {f(C, 'td', '.2f'):>5s}  "
                 f"{r['mk_pos']}/{r['nmk']} {r['ravg']['CHECK']:+.3f}({r['beat']['CHECK']:.0%}) {f(r['xs']['CHECK'], 'avg', '+.3f'):>7s} |"
                 f" {f(E, 'n', 'd'):>6s} {f(E, 'avg', '+.3f'):>7s} {f(E, 'usd_mo', '+.0f'):>5s} "
                 f"{r['ravg']['EXAM']:+.3f}({r['beat']['EXAM']:.0%}) {f(r['xs']['EXAM'], 'avg', '+.3f'):>7s} | {gate}")
    L.append("")
    L.append("D. Pain and detail, unseen years, best 12 by 2023-24 average")
    for r in sorted(rows, key=lambda z: -(z["st"]["CHECK"].get("avg", -9)))[:12]:
        for p in ("CHECK", "EXAM"):
            s = r["st"][p]
            if s.get("n", 0) >= 3:
                L.append(f"   {r['g']:6s} k={r['k']:<3g} {r['rule']:9s} {p}: {s['n']} trades, win {s['win']:.0%}, avg {s['avg']:+.3f}R,"
                         f" ${s['usd_mo']:+.0f}/month, t {s['td']:.2f}, months up {s['mo_up']:.0%}, longest losing streak "
                         f"{s['streak']}, worst drop ${s['dd']:,.0f}; old spreads avg {f(r['old'][p], 'avg', '+.3f')}")
    L.append("")
    L.append(f"Summary: {sum(r['g1'] for r in rows)} pass 2023-24, {sum(r['g2'] for r in rows)} pass both unseen periods "
             f"(of {len(rows)}).")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    with open(OUT / "rows.pkl", "wb") as fh:
        pickle.dump(rows, fh)
    print(txt)


if __name__ == "__main__":
    cmd = sys.argv[1]
    t0 = time.time()
    if cmd in ("label", "trade"):
        syms = sys.argv[2:] or MARKETS
        fn = label if cmd == "label" else trade
        with Pool(min(3, len(syms))) as p:
            for _ in p.imap_unordered(fn, syms):
                pass
        print(f"{cmd} [{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    elif cmd == "fit":
        fit()
    else:
        report()
