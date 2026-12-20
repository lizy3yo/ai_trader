"""Round 31: four new ways to predict the big move (chart-shape matching, neural net on raw bars, whole-market model,
their average) plus a model of WHEN a fast 1-ATR move comes (traded with a straddle).

Plan (written before any result): results/ROUND31_PLAN.md. Uses round 30's hourly rows (results/round30/rows_<SYM>.pkl).
    python tools/round31.py hourly     -> results/round31/hourly_<SYM>.pkl
    python tools/round31.py fit        -> results/round31/scores.pkl
    python tools/round31.py trade      -> results/round31/<tag>/trades_<SYM>.pkl  (R28_SPX=1.5 / R27_MODE=net for the checks)
    python tools/round31.py report     -> results/round31/results.txt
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
import round30 as R30  # noqa: E402

R29, R28 = R30.R29, R30.R28
OUT = ROOT / "results/round31"
R30OUT = R30.OUT
MARKETS, GROUPS, PER, TAG = R28.MARKETS, R28.GROUPS, R28.PER, R28.TAG
DOLLARS = 33.0
WAYS = ("SHAPE", "NEURAL", "WHOLE", "AVERAGE")
RULES = R30.RULES
USD_SIGN = {"EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1, "NZDUSD": -1, "USDJPY": 1, "USDCHF": 1, "USDCAD": 1}
HRS = (1, 4, 24, 120)
MIN = np.timedelta64(1, "m")
HOUR = np.timedelta64(1, "h")
DAY = np.timedelta64(1, "D")
NR = 20
WINDOWS = R30.WINDOWS


# ------------------------------------------------------------------ stage 1: hourly bars of every market
def hourly(sym):
    m = R29.Mkt(sym)
    v = R29._V.pop(sym)
    key = m.t.astype("datetime64[h]")
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], m.n] - 1
    H = {"tc": m.t[last] + MIN, "bc": m.c[last], "bh": np.maximum.reduceat(m.h, cut), "bl": np.minimum.reduceat(m.l, cut),
         "bv": np.add.reduceat(v, cut), "atr": m.atr[m.di[last]]}
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"hourly_{sym}.pkl", "wb") as f:
        pickle.dump(H, f)
    print(f"{sym}: {len(H['tc'])} hourly bars", flush=True)
    return sym


def load_h(sym):
    with open(OUT / f"hourly_{sym}.pkl", "rb") as f:
        return pickle.load(f)


def asof(H, when):
    return np.searchsorted(H["tc"], when, "right") - 1


# ------------------------------------------------------------------ inputs
def shape_inputs(H, T, atr):
    b = asof(H, T)
    cols = [(H["bc"][b - i] - H["bc"][b]) / atr for i in range(1, 49)]
    for d in range(1, 11):
        k = asof(H, T - d * DAY)
        cols.append((H["bc"][k] - H["bc"][b]) / atr)
    return np.column_stack(cols)


def raw_inputs(H, T, atr):
    b = asof(H, T)
    bc, bh, bl, bv = H["bc"], H["bh"], H["bl"], H["bv"]
    vavg = pd.Series(bv).rolling(480, min_periods=100).mean().to_numpy()[b]
    cols = []
    for i in range(48):
        cols.append((bc[b - i] - bc[b - i - 1]) / atr)
        cols.append((bh[b - i] - bl[b - i]) / atr)
        cols.append(bv[b - i] / vavg)
    hr = (T.astype("datetime64[h]").astype(np.int64) % 24).astype(float)
    cols += [np.sin(2 * np.pi * hr / 24), np.cos(2 * np.pi * hr / 24)]
    return np.column_stack(cols)


def cross_inputs(HS, sym, T):
    feats, names, ret = [], [], {}
    for M in MARKETS:
        H = HS[M]
        kT = asof(H, T)
        ok = kT >= 0
        a = np.where(ok, H["atr"][np.maximum(kT, 0)], np.nan)
        for h in HRS:
            kh = asof(H, T - h * HOUR)
            r = np.where(ok & (kh >= 0), (H["bc"][np.maximum(kT, 0)] - H["bc"][np.maximum(kh, 0)]) / a, np.nan)
            ret[(M, h)] = r
            feats.append(r)
            names.append(f"x_{M}_{h}h")
    for h in HRS:
        feats.append(np.nanmean(np.column_stack([USD_SIGN[M] * ret[(M, h)] for M in USD_SIGN]), axis=1))
        names.append(f"usd_{h}h")
    for h in (24, 120):
        allr = np.column_stack([ret[(M, h)] for M in MARKETS])
        own = ret[(sym, h)]
        feats.append((allr < own[:, None]).sum(axis=1) / (np.isfinite(allr).sum(axis=1) - 1).clip(1))
        names.append(f"rank_{h}h")
    return np.column_stack(feats), names


# ------------------------------------------------------------------ stage 2: the predictors
def knn_prob(lib_X, lib_y, Q, K=200):
    out = np.full(len(Q), np.nan)
    ln = (lib_X ** 2).sum(1)
    for a in range(0, len(Q), 1000):
        q = Q[a:a + 1000]
        d2 = (q ** 2).sum(1)[:, None] + ln[None, :] - 2 * q @ lib_X.T
        idx = np.argpartition(d2, K, axis=1)[:, :K]
        out[a:a + 1000] = lib_y[idx].mean(1)
    return out


def fit():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    from sklearn.neural_network import MLPClassifier
    from sklearn.preprocessing import StandardScaler
    HS = {s: load_h(s) for s in MARKETS}
    r30 = pickle.load(open(R30OUT / "scores.pkl", "rb"))["scores"]
    scores, quality = {}, []

    def qual(g, name, per, y, p, top_rate=None):
        for pr in PER:
            mk = (per == pr) & np.isfinite(y) & np.isfinite(p)
            if mk.sum() < 100:
                continue
            yy, pp = y[mk], p[mk]
            if name == "TIMING":
                quality.append(dict(g=g, way=name, per=pr, n=int(mk.sum()), base=float(yy.mean()), auc=float(roc_auc_score(yy, pp)),
                                    top=float(yy[top_rate[mk]].mean()) if top_rate[mk].any() else np.nan,
                                    share=float(top_rate[mk].mean())))
                continue
            conf = np.abs(pp - 0.5)
            top = conf >= np.quantile(conf, 0.9)
            quality.append(dict(g=g, way=name, per=pr, n=int(mk.sum()), up=float(yy.mean()),
                                acc=float(((pp > 0.5) == (yy > 0.5)).mean()),
                                acc_top=float(((pp[top] > 0.5) == (yy[top] > 0.5)).mean()), auc=float(roc_auc_score(yy, pp)),
                                share55=float(((pp >= 0.55) | (pp <= 0.45)).mean())))
        print("  " + " | ".join(f"{q['per']} " + (f"right {q['acc']:.3f} AUC {q['auc']:.3f}" if 'acc' in q else
                                                 f"AUC {q['auc']:.3f} base {q['base']:.3f} top {q['top']:.3f}")
                                for q in quality if q["g"] == g and q["way"] == name), flush=True)

    for g in GROUPS:
        t0 = time.time()
        df = pd.concat([pd.read_pickle(R30OUT / f"rows_{s}.pkl") for s in GROUPS[g]], ignore_index=True)
        T = df["T"].to_numpy().astype("datetime64[ns]")
        sy = df["sym"].to_numpy()
        per = R30.period(T)
        y = df["y_k1"].to_numpy(float)
        tres = df["tres_k1"].to_numpy()
        atr = df["atr"].to_numpy(float)
        cuts = {w: np.datetime64(c) for w, (c, _) in WINDOWS.items()}
        P = {w: np.full(len(df), np.nan) for w in WAYS + ("TIMING",)}
        # 1. chart-shape matching, per market
        for s in GROUPS[g]:
            mk = sy == s
            X = shape_inputs(HS[s], T[mk], atr[mk])
            ys, ts, ps, Ts = y[mk], tres[mk], per[mk], T[mk]
            out = np.full(mk.sum(), np.nan)
            for w, (c, pers) in WINDOWS.items():
                lib = np.flatnonzero((Ts < cuts[w]) & np.isfinite(ys) & (ts < cuts[w]))[::2]
                q = np.isin(ps, pers) & (ps != "BUILD")
                out[q] = knn_prob(X[lib], ys[lib], X[q])
            P["SHAPE"][mk] = out
        qual(g, "SHAPE", per, y, P["SHAPE"])
        # 2. neural net on raw bars, per group
        XR = np.vstack([raw_inputs(HS[s], T[sy == s], atr[sy == s]) for s in GROUPS[g]])
        order = np.concatenate([np.flatnonzero(sy == s) for s in GROUPS[g]])
        Xr = np.empty_like(XR)
        Xr[order] = XR
        Xr = np.nan_to_num(Xr, nan=0.0, posinf=0.0, neginf=0.0)
        for w, (c, pers) in WINDOWS.items():
            tr = (T < cuts[w]) & np.isfinite(y) & (tres < cuts[w])
            sc = StandardScaler().fit(Xr[tr])
            nn = MLPClassifier(hidden_layer_sizes=(64, 32), alpha=1e-3, batch_size=512, max_iter=30, early_stopping=True,
                               validation_fraction=0.1, n_iter_no_change=5, random_state=31)
            nn.fit(np.clip(sc.transform(Xr[tr]), -8, 8), y[tr].astype(int))
            q = np.isin(per, pers)
            P["NEURAL"][q] = nn.predict_proba(np.clip(sc.transform(Xr[q]), -8, 8))[:, 1]
        qual(g, "NEURAL", per, y, P["NEURAL"])
        # 3. whole-market model, and 5. timing model on the same inputs
        XC = np.empty((len(df), 0))
        parts = []
        for s in GROUPS[g]:
            mk = sy == s
            xc, names = cross_inputs(HS, s, T[mk])
            parts.append((np.flatnonzero(mk), xc))
        XC = np.full((len(df), parts[0][1].shape[1]), np.nan)
        for idx, xc in parts:
            XC[idx] = xc
        XW = np.column_stack([df[R30.FEATS].to_numpy(float), XC])
        cat = np.array([f in R30.CATEG for f in R30.FEATS] + [False] * XC.shape[1])
        fast = (pd.to_datetime(df["tres_k1"]) - pd.to_datetime(df["tj"]) <= pd.Timedelta(hours=8)).to_numpy().astype(float)
        top = np.zeros(len(df), bool)
        for w, (c, pers) in WINDOWS.items():
            tr = (T < cuts[w]) & np.isfinite(y) & (tres < cuts[w])
            q = np.isin(per, pers)
            clf = HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05, min_samples_leaf=1000,
                                                 categorical_features=cat, early_stopping=False, random_state=31)
            clf.fit(XW[tr], y[tr].astype(int))
            P["WHOLE"][q] = clf.predict_proba(XW[q])[:, 1]
            trf = (T < cuts[w]) & ((tres < cuts[w]) | pd.isna(df["tres_k1"]).to_numpy()) & (T < cuts[w] - 20 * DAY)
            tm = HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05, min_samples_leaf=1000,
                                                categorical_features=cat, early_stopping=False, random_state=31)
            tm.fit(XW[trf], fast[trf].astype(int))
            thr = np.quantile(tm.predict_proba(XW[trf])[:, 1], 0.9)
            P["TIMING"][q] = tm.predict_proba(XW[q])[:, 1]
            top[q] = P["TIMING"][q] >= thr
        qual(g, "WHOLE", per, y, P["WHOLE"])
        # 4. average of the four direction models (round 30 included)
        p30 = np.full(len(df), np.nan)
        for s in GROUPS[g]:
            p30[sy == s] = r30[s][1.0]
        stack = np.column_stack([P["SHAPE"], P["NEURAL"], P["WHOLE"], p30])
        P["AVERAGE"] = np.where(np.isfinite(stack).sum(1) >= 3, np.nanmean(stack, axis=1), np.nan)
        qual(g, "AVERAGE", per, y, P["AVERAGE"])
        qual(g, "TIMING", per, fast, P["TIMING"], top_rate=top)
        for s in GROUPS[g]:
            mk = sy == s
            scores[s] = {w: P[w][mk] for w in WAYS + ("TIMING",)}
            scores[s]["TOP"] = top[mk]
        print(f"fit {g} done in {time.time() - t0:.0f}s", flush=True)
    with open(OUT / "scores.pkl", "wb") as f:
        pickle.dump({"scores": scores, "quality": quality}, f)


# ------------------------------------------------------------------ stage 3: trades
def bracket2(m, j, d, px, stop, tp, end):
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
            return a + s, R30.stop_fill(m, a + s, d, stop)
        if f is not None:
            i = a + f
            return i, (max(tp, m.o[i]) if d > 0 else min(tp, m.o[i] + m.sp[i]))
        a = e + 1
    return end, m.c[end] + (m.sp[end] if d < 0 else 0.0)


def straddle(m, j, a):
    """Buy stop 0.25 ATR above / sell stop 0.25 ATR below the last close, 2 hours; returns (fill minute, side, R, exit minute)."""
    c0 = m.c[j - 1]
    U, D = c0 + 0.25 * a, c0 - 0.25 * a
    w = int(np.searchsorted(m.t, m.t[j] + 2 * HOUR)) - 1
    if w < j:
        return None
    up, dn = m.h[j:w + 1] > U, m.l[j:w + 1] < D
    ku = int(np.argmax(up)) if up.any() else 10 ** 9
    kd = int(np.argmax(dn)) if dn.any() else 10 ** 9
    if ku == kd:
        return None
    if ku < kd:
        i, d = j + ku, 1
        px = max(U, m.o[i]) + m.sp[i]
        stop, tp = D - m.sp[i], px + a
    else:
        i, d = j + kd, -1
        px = min(D, m.o[i])
        stop, tp = U + 2 * m.sp[i], px - a
    end = m.idx_at(m.t[i] + 24 * HOUR)
    if end <= i:
        return None
    x, fill = bracket2(m, i, d, px, stop, tp, end)
    return i, d, R30.rvalue(m, i, x, d, px, fill, abs(px - stop)), x


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    df = pd.read_pickle(R30OUT / f"rows_{sym}.pkl")
    S = pickle.load(open(OUT / "scores.pkl", "rb"))["scores"][sym]
    nan = np.full(len(df), np.nan)
    res, rand = {}, {}
    for w in WAYS:
        out = R30.run_rules(m, df, {0.5: nan, 1.0: S[w], 2.0: nan})
        for rule in RULES:
            res[(w, rule)] = out[(1.0, rule)]
    # straddle outcome at every hour (for the model's hours and for the random-day control)
    T = df["T"].to_numpy().astype("datetime64[ns]")
    J = np.searchsorted(m.t, df["tj"].to_numpy().astype("datetime64[ns]"))
    A = df["atr"].to_numpy(float)
    tjv = df["tj"].to_numpy().astype("datetime64[ns]")
    allst = [straddle(m, int(J[r]), A[r]) if J[r] < m.n and m.t[J[r]] == tjv[r] else None for r in range(len(df))]
    tr, busy = [], -1
    for r in np.flatnonzero(S["TOP"]):
        if J[r] <= busy or allst[r] is None:
            continue
        i, d, Rv, x = allst[r]
        tr.append((T[r], m.t[i], d, Rv, m.t[x], 0.0))
        busy = x
    res[("TIMING", "STRADDLE")] = tr
    if TAG == "today":
        rng = np.random.default_rng(3100 + MARKETS.index(sym))
        c0 = np.datetime64(PER["CHECK"][0])
        pos = {t: r for r, t in enumerate(T.tolist())}
        for key, trs in res.items():
            if key[0] == "TIMING":
                lst = []
                for (Tq, tj, d, Rv, tx, _) in trs:
                    if Tq < c0:
                        lst.append(None)
                        continue
                    vals = np.full(NR, np.nan)
                    for a in range(NR):
                        for _ in range(6):
                            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                            r2 = pos.get((np.datetime64(Tq, "ns") + off * DAY).astype("datetime64[ns]").tolist())
                            if r2 is not None and allst[r2] is not None:
                                vals[a] = allst[r2][2]
                                break
                    lst.append(vals)
                rand[key] = lst
            else:
                rand[key] = [np.array([R30.rand_for(m, rng, tj, d, None, tx - tj, key[1], 1.0) for _ in range(NR)])
                             if Tq >= c0 else None for (Tq, tj, d, Rv, tx, _) in trs]
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand, "all_straddle": [x[2] if x else np.nan for x in allst], "T": T}, f)
    print(f"{sym} [{TAG}] done in {time.time() - t0:.0f}s: " + ", ".join(f"{k[0][:5]}/{k[1][:3]} {len(v)}" for k, v in res.items()),
          flush=True)
    return sym


# ------------------------------------------------------------------ stage 4: report
def report():
    pst = R28.pst
    rng = np.random.default_rng(31)
    main, x15, net = load_tag("today"), load_tag("today_x1.5"), load_tag("net")
    S = pickle.load(open(OUT / "scores.pkl", "rb"))
    L = ["Round 31: four new ways to predict the big move + a model of WHEN (plan: results/ROUND31_PLAN.md). Today's XM "
         "costs; 1R = 1 ATR (straddle: the distance to its stop); $ = R x $33.", ""]
    L.append("A. Direction of the next 1-ATR move: how often each predictor is right (coin toss 50%), its most confident tenth, "
             "AUC (0.5 = chance). Round 30's model for comparison: see results/round30/results.txt")
    for q in [q for q in S["quality"] if q["way"] != "TIMING"]:
        L.append(f"   {q['g']:6s} {q['way']:8s} {q['per']:5s} ({'in-sample' if q['per'] == 'BUILD' else 'UNSEEN':9s}): "
                 f"up first {q['up']:.1%}, right {q['acc']:.1%}, most confident tenth {q['acc_top']:.1%}, AUC {q['auc']:.3f}, "
                 f"hours with p >= 0.55 / <= 0.45 {q['share55']:.1%}")
    L.append("")
    L.append("B. WHEN: a 1-ATR move (either way) within 8 hours - all hours vs the model's top-tenth hours")
    for q in [q for q in S["quality"] if q["way"] == "TIMING"]:
        L.append(f"   {q['g']:6s} {q['per']:5s} ({'in-sample' if q['per'] == 'BUILD' else 'UNSEEN':9s}): all hours {q['base']:.1%}, "
                 f"top hours {q['top']:.1%} (x{q['top'] / max(q['base'], 1e-9):.2f}, {q['share']:.0%} of hours), AUC {q['auc']:.3f}")
    for g in GROUPS:
        parts = []
        for p, (a, b) in PER.items():
            v = []
            for s in GROUPS[g]:
                T, Rv = main[s]["T"], np.array(main[s]["all_straddle"])
                mk = (T >= np.datetime64(a)) & (T < np.datetime64(b)) & np.isfinite(Rv)
                v.append(Rv[mk])
            v = np.concatenate(v)
            parts.append(f"{p} {v.mean():+.3f}R ({len(v)} hours)")
        L.append(f"   {g:6s} the same straddle at EVERY hour (no model): " + ", ".join(parts))
    L.append("")
    keys = [(w, r) for w in WAYS for r in RULES] + [("TIMING", "STRADDLE")]
    rows = []
    for g in GROUPS:
        for key in keys:
            T, R, Sy, RD = R30.pooled(main, g, key, with_rand=True)
            st = {p: pst(T, R, *PER[p]) for p in PER}
            Tx, Rx, _, _ = R30.pooled(x15, g, key) if x15 else (T, R * np.nan, None, None)
            Tn, Rn, _, _ = R30.pooled(net, g, key) if net else (T, R * np.nan, None, None)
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
            rows.append(dict(g=g, key=key, st=st, xs=xs, old=old, mk_pos=mk_pos, nmk=len(GROUPS[g]), beat=beat, ravg=ravg,
                             g1=g1, g2=g2))

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    L.append("C. The 39 trading systems (2023-24 and 2025-26 unseen)")
    L.append("   group  predictor/rule      | 2023-24: trades  win%   avg R  $/mo    t  mkts+ random avg(beat) x1.5 | 2025-26: "
             "trades  avg R  $/mo  random(beat) x1.5 | gate")
    for r in rows:
        C, E = r["st"]["CHECK"], r["st"]["EXAM"]
        gate = "PASS" if r["g2"] else ("pass 2023-24, fail 2025-26" if r["g1"] else "fail")
        nm = f"{r['key'][0]}/{r['key'][1]}"
        L.append(f"   {r['g']:6s} {nm:19s} | {f(C, 'n', 'd'):>6s} {f(C, 'win', '.0%'):>5s} {f(C, 'avg', '+.3f'):>7s} "
                 f"{f(C, 'usd_mo', '+.0f'):>5s} {f(C, 'td', '.2f'):>5s}  {r['mk_pos']}/{r['nmk']} {r['ravg']['CHECK']:+.3f}"
                 f"({r['beat']['CHECK']:.0%}) {f(r['xs']['CHECK'], 'avg', '+.3f'):>7s} | {f(E, 'n', 'd'):>6s} "
                 f"{f(E, 'avg', '+.3f'):>7s} {f(E, 'usd_mo', '+.0f'):>5s} {r['ravg']['EXAM']:+.3f}({r['beat']['EXAM']:.0%}) "
                 f"{f(r['xs']['EXAM'], 'avg', '+.3f'):>7s} | {gate}")
    L.append("")
    L.append("D. Detail, best 10 by 2023-24 average")
    for r in sorted(rows, key=lambda z: -(z["st"]["CHECK"].get("avg", -9)))[:10]:
        for p in ("CHECK", "EXAM"):
            s = r["st"][p]
            if s.get("n", 0) >= 3:
                L.append(f"   {r['g']:6s} {r['key'][0]}/{r['key'][1]} {p}: {s['n']} trades, win {s['win']:.0%}, avg {s['avg']:+.3f}R,"
                         f" ${s['usd_mo']:+.0f}/month, t {s['td']:.2f}, longest losing streak {s['streak']}, worst drop "
                         f"${s['dd']:,.0f}; old spreads avg {f(r['old'][p], 'avg', '+.3f')}")
    L.append("")
    L.append(f"Summary: {sum(r['g1'] for r in rows)} pass 2023-24, {sum(r['g2'] for r in rows)} pass both unseen periods "
             f"(of {len(rows)}).")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    with open(OUT / "rows.pkl", "wb") as fh:
        pickle.dump(rows, fh)
    print(txt)


def load_tag(tag):
    out = {}
    for s in MARKETS:
        p = OUT / tag / f"trades_{s}.pkl"
        if p.exists():
            with open(p, "rb") as f:
                out[s] = pickle.load(f)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    t0 = time.time()
    if cmd in ("hourly", "trade"):
        syms = sys.argv[2:] or MARKETS
        with Pool(min(3, len(syms))) as p:
            for _ in p.imap_unordered(hourly if cmd == "hourly" else trade, syms):
                pass
        print(f"{cmd} [{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    elif cmd == "fit":
        fit()
    else:
        report()
