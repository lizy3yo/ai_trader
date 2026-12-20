"""Round 29: can we predict the big moves? Small stop, huge target, a model that scores every hour.

Plan (written before any result): results/ROUND29_PLAN.md
    python tools/round29.py label [SYM ...]        -> results/round29/rows_<SYM>.pkl (every hour close, both sides, S1/S2)
    python tools/round29.py fit                    -> results/round29/scores.pkl, trades.pkl
    R28_SPX=1.5 python tools/round29.py reprice    -> results/round29/reprice_today_x1.5.pkl
    R27_MODE=net python tools/round29.py reprice   -> results/round29/reprice_net.pkl
    python tools/round29.py report                 -> results/round29/results.txt
Expected R used by the trade rule = p x T - (1 - p) - spread/stop, as pre-registered (the spread is already inside the
label, so it is counted twice on purpose: a margin for swaps).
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
import round28 as R28  # noqa: E402  (imports round27 -> cost mode from R27_MODE; R28_SPX scales the spread)
import intraday_r6 as R6  # noqa: E402

OUT = ROOT / "results/round29"
MARKETS, GROUPS, PER = R28.MARKETS, R28.GROUPS, R28.PER
TAG = R28.TAG
DOLLARS = 33.0
STOPS = {"S1": 0.10, "S2": 0.25}
EXQ = {"10R": 2, "20R": 3, "30R": 4, "runner": 5}       # column in round28's exit list
TGT = {"10R": 10.0, "20R": 20.0, "30R": 30.0, "runner": 10.0}
MODEL_OF = {"10R": "10R", "20R": "20R", "30R": "30R", "runner": "10R"}
LIMIT = np.timedelta64(10, "D")
MIN = np.timedelta64(1, "m")
START = np.datetime64("2017-01-01")
FEATS = ["side", "mkt", "hour", "dow", "news_to", "news_since", "rng1", "rng4", "rng24", "rng_today", "rng_yday",
         "atr5_50", "vol_ratio", "sp_atr", "ret1", "ret4", "ret24", "ret5d", "ret20d", "dist20", "dist55", "ema50",
         "pos_today", "pos24"]
CATEG = {"mkt", "hour", "dow"}                    # side (+1 / -1) stays numeric: the trees split it the same way
EV_MIN = 0.20
NR = 20

_V = {}
_orig_load = R6.load_min


def _load(sym):                       # keep the tick volume that round28.Mkt does not store
    d = _orig_load(sym)
    _V[sym] = d["v"]
    return d


R6.load_min = _load


class Mkt(R28.Mkt):
    def sim6(self, j, d, px, stop, end):
        """round28.Mkt.sim, but returns the exit minute of every exit (not just the last one)."""
        o, h, l, c, sp = self.o, self.h, self.l, self.c, self.sp
        TG, TRAIL = R28.TG, R28.TRAIL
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
        sw = np.array([self.swap(j, X[q], d, px) for q in range(6)])
        gross = (fill - px) * d / risk
        return gross + sw / risk, X, gross


def news_times():
    e = pd.read_csv(ROOT / "data/news_events.csv")
    return np.sort(pd.to_datetime(e.date + " " + e.time_et).to_numpy().astype("datetime64[ns]"))


# ------------------------------------------------------------------ stage 1: every hour close, both sides, both stops
def label(sym):
    t0 = time.time()
    m = Mkt(sym)
    v = _V.pop(sym)
    n = m.n
    key = m.t.astype("datetime64[h]")
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], n] - 1
    bh, bl, bc, bv = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[last], np.add.reduceat(v, cut)
    tc = m.t[last] + MIN                                            # bar close time = decision time
    day = m.di[last]
    atr = m.atr[day]
    ix = pd.DatetimeIndex(tc)

    def roll(x, w, f):
        return getattr(pd.Series(x, index=ix).rolling(w), f)().to_numpy()

    hi4, lo4, hi24, lo24 = roll(bh, "4h", "max"), roll(bl, "4h", "min"), roll(bh, "24h", "max"), roll(bl, "24h", "min")

    def ago(hours):
        k = np.searchsorted(tc, tc - np.timedelta64(hours, "h"), "right") - 1
        out = np.full(len(tc), np.nan)
        ok = k >= 0
        out[ok] = bc[k[ok]]
        return out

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
    hour = m.mins[last] // 60
    vavg = (pd.DataFrame({"h": hour, "v": bv}).groupby("h")["v"]
            .transform(lambda s: s.rolling(20).mean().shift(1)).to_numpy())
    ev = news_times()
    k = np.searchsorted(ev, tc, "left")
    news_to = np.where(k < len(ev), (ev[np.minimum(k, len(ev) - 1)] - tc) / MIN, 1e9)
    news_since = np.where(k > 0, (tc - ev[np.maximum(k - 1, 0)]) / MIN, 1e9)
    j_all = last + 1
    ok = ((m.mins[last] % 60 == 59) & (j_all < n) & np.isfinite(atr) & (atr > 0) & (tc >= START)
          & np.isfinite(c20d) & np.isfinite(a50) & np.isfinite(ema) & np.isfinite(yrng))
    jj = np.minimum(j_all, n - 1)
    ok &= (m.t[jj] - m.t[last]) <= 5 * MIN
    B = np.flatnonzero(ok)
    hh20, ll20, hh55, ll55 = m.hh[20][day], m.ll[20][day], m.hh[55][day], m.ll[55][day]
    rng_t = np.where(dhi > dlo, dhi - dlo, np.nan)
    rng_24 = np.where(hi24 > lo24, hi24 - lo24, np.nan)
    rows = []
    for b in B:
        i = last[b]
        j = i + 1
        end = m.idx_at(m.t[j] + LIMIT)
        if end <= j + 1:
            continue
        a = atr[b]
        common = {"T": tc[b], "j": j, "tj": m.t[j], "mkt": MARKETS.index(sym), "hour": int(hour[b]),
                  "dow": int(((tc[b].astype("datetime64[D]").astype("int64") + 3) % 7)),
                  "news_to": min(news_to[b], 1440.0), "news_since": min(news_since[b], 1440.0),
                  "rng1": (bh[b] - bl[b]) / a, "rng4": (hi4[b] - lo4[b]) / a, "rng24": (hi24[b] - lo24[b]) / a,
                  "rng_today": (dhi[b] - dlo[b]) / a, "rng_yday": yrng[b] / a, "atr5_50": a5[b] / a50[b],
                  "vol_ratio": bv[b] / vavg[b] if vavg[b] > 0 else np.nan, "sp_atr": m.sp[j] / a, "sp": m.sp[j],
                  "atr": a}
        for d in (1, -1):
            r = dict(common)
            r["side"] = d
            r.update({"ret1": d * (bc[b] - c1[b]) / a, "ret4": d * (bc[b] - c4[b]) / a, "ret24": d * (bc[b] - c24[b]) / a,
                      "ret5d": d * (bc[b] - c5d[b]) / a, "ret20d": d * (bc[b] - c20d[b]) / a,
                      "dist20": ((bc[b] - hh20[b]) if d > 0 else (ll20[b] - bc[b])) / a,
                      "dist55": ((bc[b] - hh55[b]) if d > 0 else (ll55[b] - bc[b])) / a,
                      "ema50": d * (bc[b] - ema[b]) / a,
                      "pos_today": ((bc[b] - dlo[b]) if d > 0 else (dhi[b] - bc[b])) / rng_t[b],
                      "pos24": ((bc[b] - lo24[b]) if d > 0 else (hi24[b] - bc[b])) / rng_24[b]})
            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
            r["px"] = px
            for sk, s in STOPS.items():
                dist = s * a
                R, X, G = m.sim6(j, d, px, px - d * dist, end)
                r[f"risk_{sk}"] = dist
                for ex, q in EXQ.items():
                    r[f"R_{sk}_{ex}"] = R[q]
                    r[f"X_{sk}_{ex}"] = m.t[X[q]]
                    if ex != "runner":
                        r[f"hit_{sk}_{ex}"] = bool(G[q] >= R28.TG[q] - 1e-9)
            rows.append(r)
    df = pd.DataFrame(rows)
    df.insert(0, "sym", sym)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_pickle(OUT / f"rows_{sym}.pkl")
    print(f"{sym}: {len(df)} rows in {time.time() - t0:.0f}s", flush=True)
    return sym


# ------------------------------------------------------------------ stage 2: walk-forward models and the trade rule
WINDOWS = {"A": ("2023-01-01", ("BUILD", "CHECK")), "B": ("2025-01-01", ("EXAM",))}


def load_rows(group):
    return pd.concat([pd.read_pickle(OUT / f"rows_{s}.pkl") for s in GROUPS[group]], ignore_index=True)


def period(T):
    out = np.full(len(T), "", object)
    for p, (a, b) in PER.items():
        out[(T >= np.datetime64(a)) & (T < np.datetime64(b))] = p
    return out


def fit():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    scores, quality, trades = {}, [], []
    for g in GROUPS:
        df = load_rows(g)
        df["per"] = period(df["T"].to_numpy())
        Xf = df[FEATS].to_numpy(float)
        cat = np.array([f in CATEG for f in FEATS])
        for sk in STOPS:
            for tg in ("10R", "20R", "30R"):
                y = df[f"hit_{sk}_{tg}"].to_numpy(bool)
                xt = df[f"X_{sk}_{tg}"].to_numpy()
                p = np.full(len(df), np.nan)
                for w, (cutoff, pers) in WINDOWS.items():
                    cdt = np.datetime64(cutoff)
                    tr = (df["T"].to_numpy() < cdt) & (xt < cdt)
                    clf = HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05,
                                                         min_samples_leaf=1000, categorical_features=cat,
                                                         early_stopping=False, random_state=29)
                    clf.fit(Xf[tr], y[tr])
                    sc = np.isin(df["per"].to_numpy(), pers)
                    p[sc] = clf.predict_proba(Xf[sc])[:, 1]
                scores[(g, sk, tg)] = p
                for per in PER:
                    mk = df["per"].to_numpy() == per
                    yy, pp = y[mk], p[mk]
                    top = pp >= np.quantile(pp, 0.9)
                    quality.append(dict(g=g, sk=sk, tg=tg, per=per, n=int(mk.sum()), base=float(yy.mean()),
                                        top10=float(yy[top].mean()), auc=float(roc_auc_score(yy, pp)),
                                        mean_p=float(pp.mean())))
                print(f"fit {g} {sk} {tg}: " + ", ".join(f"{q['per']} AUC {q['auc']:.3f} base {q['base']:.3f} "
                                                         f"top10% {q['top10']:.3f}" for q in quality[-3:]), flush=True)
        # trade rule per candidate
        for sk in STOPS:
            risk = df[f"risk_{sk}"].to_numpy()
            for ex in EXQ:
                T_ = TGT[ex]
                p = scores[(g, sk, MODEL_OF[ex])]
                evr = p * T_ - (1 - p) - df["sp"].to_numpy() / risk
                elig = (evr >= EV_MIN) & (risk >= 3 * df["sp"].to_numpy())
                sub = df.loc[elig, ["sym", "T", "tj", "side", f"R_{sk}_{ex}", f"X_{sk}_{ex}"]].copy()
                sub["ev"] = evr[elig]
                sub = sub.sort_values(["sym", "T", "ev"], ascending=[True, True, False]).drop_duplicates(["sym", "T"])
                for sym, q in sub.groupby("sym", sort=False):
                    busy = np.datetime64("1970-01-01")
                    for T, tj, d, R, X, e in q[["T", "tj", "side", f"R_{sk}_{ex}", f"X_{sk}_{ex}", "ev"]].itertuples(
                            index=False):
                        if np.datetime64(T) <= busy:
                            continue
                        trades.append(dict(g=g, sk=sk, ex=ex, sym=sym, T=np.datetime64(T), tj=np.datetime64(tj), d=int(d),
                                           R=float(R), X=np.datetime64(X), ev=float(e)))
                        busy = np.datetime64(X)
    with open(OUT / "scores.pkl", "wb") as f:
        pickle.dump({"scores": scores, "quality": quality}, f)
    tdf = pd.DataFrame(trades)
    tdf.to_pickle(OUT / "trades.pkl")
    print(tdf.groupby(["g", "sk", "ex"]).size().to_string(), flush=True)


# ------------------------------------------------------------------ stage 3: re-price the chosen trades (1.5 x spread, old spreads)
def reprice_sym(args):
    sym, rows = args
    m = Mkt(sym)
    _V.pop(sym, None)
    out = []
    for tj, d, sk, ex in rows:
        tj = np.datetime64(tj, "ns")
        j = int(np.searchsorted(m.t, tj))                  # same entry minute as the stored trade
        if j >= m.n or m.t[j] != tj:
            out.append(np.nan)
            continue
        a = m.atr[m.di[j - 1]]
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        end = m.idx_at(m.t[j] + LIMIT)
        R, X, G = m.sim6(j, d, px, px - d * STOPS[sk] * a, end)
        out.append(float(R[EXQ[ex]]))
    return sym, out


def reprice():
    tdf = pd.read_pickle(OUT / "trades.pkl")
    jobs = []
    for sym, q in tdf.groupby("sym"):
        jobs.append((sym, list(zip(q["tj"], q["d"], q["sk"], q["ex"]))))
    res = {}
    with Pool(3) as pool:
        for sym, out in pool.imap_unordered(reprice_sym, jobs):
            res[sym] = out
            print(f"reprice [{TAG}] {sym} {len(out)}", flush=True)
    R = np.full(len(tdf), np.nan)
    for sym, q in tdf.groupby("sym"):
        R[q.index.to_numpy()] = res[sym]
    with open(OUT / f"reprice_{TAG}.pkl", "wb") as f:
        pickle.dump(R, f)


# ------------------------------------------------------------------ stage 4: report
def rand_control(tdf_c, rows_by, rng):
    """For every chosen trade: 20 counterparts = same market, same side, same hour, random day within +-60 days."""
    out = []
    for r in tdf_c.itertuples(index=False):
        tab = rows_by[(r.sym, r.d)]
        Ts, Rr, ok3 = tab["Tv"], tab[f"R_{r.sk}_{r.ex}"], tab[f"ok3_{r.sk}"]
        offs = rng.integers(1, 61, size=(NR, 6)) * np.where(rng.random((NR, 6)) < 0.5, 1, -1)
        cand = np.datetime64(r.T, "ns") + offs * np.timedelta64(1, "D")
        k = np.searchsorted(Ts, cand)
        k = np.minimum(k, len(Ts) - 1)
        good = (Ts[k] == cand) & ok3[k]
        vals = np.full(NR, np.nan)
        for a in range(NR):
            g = np.flatnonzero(good[a])
            if len(g):
                vals[a] = Rr[k[a, g[0]]]
        out.append(vals)
    return np.array(out).reshape(-1, NR)


def report():
    pst = R28.pst
    with open(OUT / "scores.pkl", "rb") as f:
        S = pickle.load(f)
    tdf = pd.read_pickle(OUT / "trades.pkl")
    x15 = pickle.load(open(OUT / "reprice_today_x1.5.pkl", "rb")) if (OUT / "reprice_today_x1.5.pkl").exists() else None
    net = pickle.load(open(OUT / "reprice_net.pkl", "rb")) if (OUT / "reprice_net.pkl").exists() else None
    tdf["R15"] = x15 if x15 is not None else np.nan
    tdf["Rnet"] = net if net is not None else np.nan
    rng = np.random.default_rng(29)
    L = ["Round 29: can we predict the big moves? (plan: results/ROUND29_PLAN.md). Today's XM costs; $ = R x $33.", ""]
    rows_by, allrows = {}, {}
    for g in GROUPS:
        df = load_rows(g)
        df["per"] = period(df["T"].to_numpy())
        allrows[g] = df
        for (sym, d), q in df.groupby(["sym", "side"]):
            tab = {"Tv": q["T"].to_numpy().astype("datetime64[ns]")}
            for sk in STOPS:
                tab[f"ok3_{sk}"] = (q[f"risk_{sk}"] >= 3 * q["sp"]).to_numpy()
                for ex in EXQ:
                    tab[f"R_{sk}_{ex}"] = q[f"R_{sk}_{ex}"].to_numpy()
            rows_by[(sym, d)] = tab
    # 0. base rates
    L.append("0. Every hour, both directions (no prediction): how often does the target come before the stop? "
             "Coin toss = 1 in (T+1).")
    for g, df in allrows.items():
        for sk in STOPS:
            ok3 = df[f"risk_{sk}"] >= 3 * df["sp"]
            parts = []
            for tg in ("10R", "20R", "30R"):
                hb = df.loc[df.per == "BUILD", f"hit_{sk}_{tg}"].mean()
                parts.append(f"{tg} {hb:.1%} (coin {1 / (TGT[tg] + 1):.1%})")
            avg = " | ".join(f"{p} " + " ".join(f"{ex} {df.loc[(df.per == p) & ok3, f'R_{sk}_{ex}'].mean():+.2f}"
                                                for ex in EXQ) for p in PER)
            L.append(f"   {g:6s} {sk} ({STOPS[sk]:.2f} ATR stop): hit 2017-22 " + ", ".join(parts)
                     + f"; rows tradable (stop >= 3 spreads) {ok3.mean():.0%}")
            L.append(f"          average R of ALL tradable hours: {avg}")
    L.append("")
    # 1. single predictors
    L.append("1. Single predictors (S1 stop, 10R target): hit rate of the top / bottom fifth (cut points from 2017-22); "
             "2017-22 -> 2023-24. Coin toss 9.1%.")
    for g, df in allrows.items():
        y = df["hit_S1_10R"].to_numpy(bool)
        pr = df["per"].to_numpy()
        b, c = pr == "BUILD", pr == "CHECK"
        L.append(f"   {g}: all hours {y[b].mean():.1%} -> {y[c].mean():.1%}")
        lines = []
        for f in FEATS:
            x = df[f].to_numpy(float)
            if f in CATEG:
                cats = np.unique(x[b & np.isfinite(x)])
                rate = {k: y[b & (x == k)].mean() for k in cats if (b & (x == k)).sum() >= 300}
                if len(rate) < 2:
                    continue
                kb, kw = max(rate, key=rate.get), min(rate, key=rate.get)
                hb_, hc_ = rate[kb], y[c & (x == kb)].mean() if (c & (x == kb)).any() else np.nan
                lb_, lc_ = rate[kw], y[c & (x == kw)].mean() if (c & (x == kw)).any() else np.nan
                lines.append((hb_ / max(y[b].mean(), 1e-9),
                              f"     {f:11s} best {kb:g}: {hb_:.1%} -> {hc_:.1%} | worst {kw:g}: {lb_:.1%} -> {lc_:.1%}"))
            else:
                ok = np.isfinite(x)
                lo, hi = np.quantile(x[b & ok], [0.2, 0.8])
                tb, tc_ = y[b & ok & (x >= hi)].mean(), y[c & ok & (x >= hi)].mean()
                bb, bc_ = y[b & ok & (x <= lo)].mean(), y[c & ok & (x <= lo)].mean()
                best = max(tb, bb)
                lines.append((best / max(y[b].mean(), 1e-9),
                              f"     {f:11s} top fifth (>= {hi:+.3g}): {tb:.1%} -> {tc_:.1%} | bottom fifth (<= {lo:+.3g}): "
                              f"{bb:.1%} -> {bc_:.1%}"))
        for _, s in sorted(lines, key=lambda z: -z[0]):
            L.append(s)
    L.append("")
    # 2. model quality
    L.append("2. How well the model ranks the hours (AUC 0.5 = no better than chance): hit rate of its best tenth of "
             "hours vs all hours")
    for q in S["quality"]:
        tagp = "in-sample" if q["per"] == "BUILD" else "unseen"
        L.append(f"   {q['g']:6s} {q['sk']} {q['tg']:4s} {q['per']:5s} ({tagp:9s}): AUC {q['auc']:.3f}, all hours "
                 f"{q['base']:.1%}, best tenth {q['top10']:.1%} (x{q['top10'] / max(q['base'], 1e-9):.2f}), model avg "
                 f"{q['mean_p']:.1%}")
    L.append("")
    # 3. candidates
    rows = []
    for g in GROUPS:
        for sk in STOPS:
            for ex in EXQ:
                q = tdf[(tdf.g == g) & (tdf.sk == sk) & (tdf.ex == ex)].sort_values("T") if len(tdf) else tdf
                T = q["T"].to_numpy().astype("datetime64[ns]") if len(q) else np.zeros(0, "datetime64[ns]")
                R = q["R"].to_numpy(float) if len(q) else np.zeros(0)
                st = {p: pst(T, R, *PER[p]) for p in PER}
                R15 = q["R15"].to_numpy(float) if len(q) else np.zeros(0)
                Rn = q["Rnet"].to_numpy(float) if len(q) else np.zeros(0)
                xs = {p: pst(T, R15, *PER[p]) for p in PER}
                old = pst(T, Rn, *PER["BUILD"])
                mk = [pst(T[q["sym"].to_numpy() == s], R[q["sym"].to_numpy() == s], *PER["CHECK"]) for s in GROUPS[g]]
                mk_pos = sum(1 for x in mk if x["n"] >= 3 and x["avg"] > 0)
                beat, ravg = {}, {}
                for p in ("CHECK", "EXAM"):
                    a, b = PER[p]
                    sel = (T >= np.datetime64(a)) & (T < np.datetime64(b))
                    if sel.sum() >= 3:
                        A = rand_control(q[sel], rows_by, rng)
                        real = R[sel].mean()
                        draws = np.array([np.nanmean(A[np.arange(len(A)), rng.integers(0, NR, len(A))]) for _ in range(200)])
                        beat[p], ravg[p] = float((draws < real).mean()), float(np.nanmean(draws))
                    else:
                        beat[p], ravg[p] = np.nan, np.nan
                C, E = st["CHECK"], st["EXAM"]
                need = {"FX": 4, "GOLD": 1, "CRYPTO": 2}[g]
                g1 = (C["n"] >= 50 and C["avg"] >= 0.20 and C["td"] >= 2.0 and mk_pos >= need and beat["CHECK"] >= 0.95
                      and xs["CHECK"].get("avg", -1) > 0) if C["n"] >= 3 else False
                g2 = g1 and E["n"] >= 3 and E["avg"] > 0 and E["usd_mo"] > 0 and xs["EXAM"].get("avg", -1) > 0
                rows.append(dict(g=g, sk=sk, ex=ex, st=st, xs=xs, old=old, mk_pos=mk_pos, nmk=len(GROUPS[g]), beat=beat,
                                 ravg=ravg, g1=g1, g2=g2))

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    L.append("3. Trading only the hours the model likes (expected R >= +0.20): 24 candidates")
    L.append("   group  stop exit   | 2017-22 in-sample: trades avg | 2023-24 UNSEEN: trades win%  avg R  $/mo    t  "
             "mkts+ random avg(beat) x1.5 | 2025-26 UNSEEN: trades avg R  $/mo  random(beat) x1.5 | gate")
    for r in rows:
        B, C, E = r["st"]["BUILD"], r["st"]["CHECK"], r["st"]["EXAM"]
        gate = "PASS" if r["g2"] else ("pass check, exam fail" if r["g1"] else "fail")
        L.append(f"   {r['g']:6s} {r['sk']}  {r['ex']:6s} | {f(B, 'n', 'd'):>6s} {f(B, 'avg', '+.2f'):>6s} | "
                 f"{f(C, 'n', 'd'):>5s} {f(C, 'win', '.1%'):>6s} {f(C, 'avg', '+.3f'):>7s} {f(C, 'usd_mo', '+.0f'):>5s} "
                 f"{f(C, 'td', '.2f'):>5s}  {r['mk_pos']}/{r['nmk']} {r['ravg']['CHECK']:+.3f}({r['beat']['CHECK']:.0%}) "
                 f"{f(r['xs']['CHECK'], 'avg', '+.3f'):>7s} | {f(E, 'n', 'd'):>5s} {f(E, 'avg', '+.3f'):>7s} "
                 f"{f(E, 'usd_mo', '+.0f'):>5s} {r['ravg']['EXAM']:+.3f}({r['beat']['EXAM']:.0%}) "
                 f"{f(r['xs']['EXAM'], 'avg', '+.3f'):>7s} | {gate}")
    L.append("")
    L.append("4. Pain and detail (2023-24 and 2025-26, unseen years)")
    for r in sorted(rows, key=lambda z: -(z["st"]["CHECK"].get("avg", -9))):
        for p in ("CHECK", "EXAM"):
            s = r["st"][p]
            if s.get("n", 0) >= 3:
                L.append(f"   {r['g']:6s} {r['sk']} {r['ex']:6s} {p}: {s['n']} trades, win {s['win']:.1%}, avg win "
                         f"{s['avgwin']:+.1f}R, avg {s['avg']:+.3f}R, ${s['usd_mo']:+.0f}/month, longest losing streak "
                         f"{s['streak']}, worst drop ${s['dd']:,.0f}, old-spread 2017-22 avg {f(r['old'], 'avg', '+.3f')}")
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
    if cmd == "label":
        t0 = time.time()
        syms = sys.argv[2:] or MARKETS
        with Pool(min(3, len(syms))) as p:
            for _ in p.imap_unordered(label, syms):
                pass
        print(f"label done in {time.time() - t0:.0f}s", flush=True)
    elif cmd == "fit":
        fit()
    elif cmd == "reprice":
        reprice()
    else:
        report()
