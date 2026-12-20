"""Round 79: WHY gold's big moves don't pay - a deep dive (ledger, capture, shakeouts, years, entry-time clues, one real move).

Plan (written before any result): results/ROUND79_PLAN.md
    python tools/round79.py                    -> results/round79/results.txt + case_study.png (today's XM costs)
    R27_MODE=gross python tools/round79.py     -> results/round79/results_gross.txt (ledger with no costs)
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round77 as R77  # noqa: E402

R74, R71, R47, R32, R31, R30, R29, R28 = R77.R74, R77.R71, R77.R47, R77.R32, R77.R31, R77.R30, R77.R29, R77.R28
MODE = R77.MODE
OUT = ROOT / "results/round79"
DOL = 33.0
MIN = np.timedelta64(1, "m")
PNAMES = ("BUILD", "CHECK", "EXAM")
PLAB = {"BUILD": "2017-22", "CHECK": "2023-24", "EXAM": "2025-26"}
MONTHS = {p: b - a for p, (a, b) in R77.PM.items()}
PB = {p: (np.datetime64(a), np.datetime64(b)) for p, (a, b) in R77.PER.items()}
IMP, ZONE, NTURN = 3.0, "24-50", 2
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def per_of(T):
    out = np.full(len(T), -1)
    for i, p in enumerate(PNAMES):
        a, b = PB[p]
        out[(T >= a) & (T < b)] = i
    return out


# ------------------------------------------------------------------ detector with wave details (same signals as round 77)
def waves2(hi, lo, cl, atr, ok, imp, rmin, rmax, nturn):
    out = []
    L0, H1, state, PL, pli, l0i, h1i = lo[0], hi[0], 0, 0.0, 0, 0, 0
    for i in range(1, len(cl)):
        h, l, c = hi[i], lo[i], cl[i]
        if state == 0:
            if l < L0:
                L0, H1, l0i, h1i = l, h, i, i
            elif h > H1:
                H1, h1i = h, i
            a = atr[i]
            if a > 0 and H1 - L0 >= imp * a and H1 - l >= rmin * (H1 - L0):
                state, PL, pli = 1, l, i
            continue
        if h > H1:
            H1, h1i, state = h, i, 0
            continue
        if l < PL:
            PL, pli = l, i
        W = H1 - L0
        depth = (H1 - PL) / W
        if depth > rmax:
            seg = hi[pli:i + 1]
            mx = max(seg)
            L0, l0i, H1, h1i, state = PL, pli, mx, pli + seg.index(mx), 0
            continue
        if depth >= rmin and i >= nturn and c > max(hi[i - nturn:i]) and c < H1 and ok[i]:
            out.append((i, PL, W, l0i, h1i, pli, depth))
            L0, l0i, H1, h1i, state = PL, pli, h, i, 0
    return out


def sigs_for(P, d):
    rmin, rmax = R77.ZONES[ZONE]
    s = waves2(*R77.lists_for(P, d), IMP, rmin, rmax, NTURN)
    return s if d > 0 else [(k, -pl, w, a, b, c, dp) for k, pl, w, a, b, c, dp in s]


# ------------------------------------------------------------------ big moves, all years
def legs_all(P, tf, rev=3.0, big=10.0):
    bh, bl, a, tc = P["bh"], P["bl"], P["a"], P["tc"]
    n = len(bh)
    i0 = int(np.argmax(np.isfinite(a) & (a > 0)))
    H, Lo, A = bh.tolist(), bl.tolist(), a.tolist()
    piv, d, ei, hi_i, lo_i = [], 0, i0, i0, i0
    for i in range(i0 + 1, n):
        if d == 0:
            if H[i] > H[hi_i]:
                hi_i = i
            if Lo[i] < Lo[lo_i]:
                lo_i = i
            if H[hi_i] - Lo[lo_i] >= rev * A[i]:
                if hi_i > lo_i:
                    d, ei = 1, hi_i
                    piv.append((lo_i, -1))
                else:
                    d, ei = -1, lo_i
                    piv.append((hi_i, 1))
            continue
        if d == 1:
            if H[i] >= H[ei]:
                ei = i
            elif H[ei] - Lo[i] >= rev * A[ei]:
                piv.append((ei, 1))
                d, ei = -1, i
        else:
            if Lo[i] <= Lo[ei]:
                ei = i
            elif H[i] - Lo[ei] >= rev * A[ei]:
                piv.append((ei, -1))
                d, ei = 1, i
    rows = []
    for (p0, t0), (p1, t1) in zip(piv[:-1], piv[1:]):
        if t0 == -1:
            dd, s0, s1 = 1, Lo[p0], H[p1]
        else:
            dd, s0, s1 = -1, H[p0], Lo[p1]
        size = (s1 - s0) * dd
        if size >= big * A[p0]:
            rows.append((dd, tc[p0] - tf * MIN, tc[p1], s0, s1, size, p0, p1))
    lg = {}
    for dd in (1, -1):
        r = [x for x in rows if x[0] == dd]
        lg[dd] = {"s": np.array([x[1] for x in r], "datetime64[ns]"), "e": np.array([x[2] for x in r], "datetime64[ns]"),
                  "p0": np.array([x[3] for x in r]), "p1": np.array([x[4] for x in r]), "size": np.array([x[5] for x in r]),
                  "b0": np.array([x[6] for x in r], np.int64), "b1": np.array([x[7] for x in r], np.int64)}
    return lg


def leg_of(lg, d, T):
    s, e = lg[d]["s"], lg[d]["e"]
    i = np.searchsorted(s, T, side="right") - 1
    ok = i >= 0
    ok[ok] &= T[ok] < e[i[ok]]
    return np.where(ok, i, -1)


# ------------------------------------------------------------------ fixed versions: full trade arrays
def entry_stop(m, P, k, pl, d):
    a = P["a"][k]
    j = P["last"][k] + 1
    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
    stop = pl - d * 0.25 * a
    if (px - stop) * d < 0.5 * a:
        stop = px - d * 0.5 * a
    return j, px, stop, (px - stop) * d


def version(m, P, d, ctx, ses, ex):
    sigs = sigs_for(P, d)
    s3 = [(x[0], x[1], x[2]) for x in sigs]
    K, res = R77.sim_set(m, P, s3, d, exits=(ex,))
    J, X, R, _ = res[ex]
    T = P["tc"][K]
    mi = R77.month_idx(T)
    kp = R77.one_position(J, X, R77.ctx_mask(P, K, d, ctx, ses) & (mi >= 0) & (mi < R77.NMO))
    rows = []
    for i in kp.tolist():
        k, pl = sigs[i][0], sigs[i][1]
        j, px, stop, risk = entry_stop(m, P, k, pl, d)
        rows.append((k, int(J[i]), int(X[i]), float(R[i]), px, stop, risk, d))
    return rows


def as_arr(rows, m):
    if not rows:
        return None
    A = {nm: np.array([r[i] for r in rows]) for i, nm in enumerate(("k", "j", "x", "R", "px", "stop", "risk", "d"))}
    A["k"], A["j"], A["x"], A["d"] = (A[q].astype(np.int64) for q in ("k", "j", "x", "d"))
    A["T"] = m.t[A["j"]]
    A["per"] = per_of(A["T"])
    A["sp"] = m.sp[A["j"]]
    o = np.argsort(A["j"], kind="stable")
    return {q: v[o] for q, v in A.items()}


# ------------------------------------------------------------------ A-E
def section_sizes(m, tf, P, lg, V):
    a_bar = P["a"]
    for p in PNAMES:
        a, b = PB[p]
        wk = (b - a) / np.timedelta64(7, "D")
        sz = np.concatenate([lg[d]["size"][(lg[d]["s"] >= a) & (lg[d]["s"] < b)] for d in (1, -1)])
        tcm = (P["tc"] >= a) & (P["tc"] < b)
        pm = V["per"] == PNAMES.index(p)
        say(f"   {tf:>3}m {PLAB[p]}: {len(sz) / wk:5.1f} big moves a week, median size ${np.median(sz):6.2f} an ounce | bar ATR "
            f"${np.nanmedian(a_bar[tcm]):5.2f} | V{tf} stop ${np.median(V['risk'][pm]):5.2f}, spread ${np.median(V['sp'][pm]):4.2f} "
            f"= {np.median(V['sp'][pm] / V['risk'][pm]):.0%} of the stop paid at entry")


def ledger(lab, V, lg):
    li = np.full(len(V["j"]), -1)
    for d in (1, -1):
        s = V["d"] == d
        li[s] = leg_of(lg, d, V["T"][s])
    V["leg"] = li
    out = []
    for pi, p in enumerate(PNAMES):
        pm = V["per"] == pi
        ib, ot = pm & (li >= 0), pm & (li < 0)
        mo = MONTHS[p]
        f = lambda s: (int(s.sum()), float((V["R"][s] > 0).mean()) if s.any() else np.nan, float(V["R"][s].sum() * DOL / mo))
        nb_, wb, ub = f(ib)
        no, wo, uo = f(ot)
        out.append(f"{PLAB[p]}: inside big moves {nb_} trades (win {wb:.0%}) ${ub:+.0f}/mo | false starts {no} (win {wo:.0%}) "
                   f"${uo:+.0f}/mo | total ${ub + uo:+.0f}/mo")
    say(f"   {lab}:")
    for s in out:
        say(f"      {s}")


def capture(lab, V, lg):
    say(f"   {lab}:")
    for pi, p in enumerate(PNAMES):
        pm = (V["per"] == pi) & (V["leg"] >= 0)
        rows = []
        for d in (1, -1):
            s = pm & (V["d"] == d)
            for li in np.unique(V["leg"][s]):
                t = s & (V["leg"] == li)
                size = lg[d]["size"][li]
                first_px = V["px"][t][0]
                kept = float((V["R"][t] * V["risk"][t]).sum())
                last_exit = V["px"][t][-1] + d * V["R"][t][-1] * V["risk"][t][-1]
                rows.append((size, (first_px - lg[d]["p0"][li]) * d / size, kept / size, (lg[d]["p1"][li] - last_exit) * d / size,
                             float(V["sp"][t].sum()) / size, int(t.sum())))
        if not rows:
            continue
        r = np.array(rows)
        nlegs = sum(int(((lg[d]["s"] >= PB[p][0]) & (lg[d]["s"] < PB[p][1])).sum()) for d in (1, -1))
        say(f"      {PLAB[p]}: traded in {len(r)} of {nlegs} big moves; typical move ${np.median(r[:, 0]):.2f}: "
            f"{np.median(r[:, 1]):.0%} gone before the first entry, {np.median(r[:, 2]):+.0%} kept (mean {r[:, 2].mean():+.0%}), "
            f"{np.median(r[:, 3]):.0%} after the last exit, spread {np.median(r[:, 4]):.1%}; {np.median(r[:, 5]):.0f} trades per move; "
            f"kept > 0 in {(r[:, 2] > 0).mean():.0%}")


def shakeouts(m, P, lab, V):
    lo = V["R"] <= -0.9
    went = 0
    for i in np.flatnonzero(lo):
        k, x, d, px, risk = V["k"][i], V["x"][i], V["d"][i], V["px"][i], V["risk"][i]
        endc = min(P["last"][min(k + R77.MAXBARS, P["nb"] - 1)] + 1, m.n - 1)
        if endc <= x:
            continue
        tg = px + d * 2 * risk
        hit = (m.h[x:endc + 1].max() >= tg) if d > 0 else ((m.l[x:endc + 1] + m.sp[x:endc + 1]).min() <= tg)
        went += int(hit)
    say(f"   {lab}: {lo.sum()} trades lost a full stop; {went / max(lo.sum(), 1):.0%} of them then went on to the 2R level within "
        f"{R77.MAXBARS} bars (the shakeout share)")


def stop_widths(m, P, lab, ctx, ses, sides):
    res = {}
    for sm in (0.25, 0.5, 1.0, 2.0):
        allR, allT = [], []
        for d in sides:
            sigs = sigs_for(P, d)
            K = np.array([s[0] for s in sigs], np.int64)
            T = P["tc"][K]
            mi = R77.month_idx(T)
            msk = R77.ctx_mask(P, K, d, ctx, ses) & (mi >= 0) & (mi < R77.NMO)
            n = len(sigs)
            J, X, R = np.full(n, -1, np.int64), np.full(n, -1, np.int64), np.full(n, np.nan)
            for i in np.flatnonzero(msk):
                k, pl = sigs[i][0], sigs[i][1]
                a = P["a"][k]
                j = P["last"][k] + 1
                if j >= m.n - 2:
                    continue
                px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                stop = pl - d * sm * a
                if (px - stop) * d < 0.5 * a:
                    stop = px - d * 0.5 * a
                risk = (px - stop) * d
                endc = min(P["last"][min(k + R77.MAXBARS, P["nb"] - 1)] + 1, m.n - 1)
                if endc <= j:
                    continue
                x, fill = R31.bracket2(m, j, d, px, stop, px + d * 2 * risk, endc)
                J[i], X[i], R[i] = j, x, R30.rvalue(m, j, x, d, px, fill, risk)
            kp = R77.one_position(J, X, msk)
            allR.append(R[kp])
            allT.append(m.t[J[kp]])
        R_, T_ = np.concatenate(allR), np.concatenate(allT)
        pr = per_of(T_)
        res[sm] = [(float(R_[pr == i].mean()), float(R_[pr == i].sum() * DOL / MONTHS[p])) for i, p in enumerate(PNAMES)]
    say(f"   {lab} (2R target):")
    for sm, v in res.items():
        say(f"      stop {sm:g} ATR beyond the pullback low: " + " | ".join(f"{PLAB[p]} {v[i][0]:+.3f}R ${v[i][1]:+.0f}/mo"
                                                                     for i, p in enumerate(PNAMES)))


def daily_tables(m):
    DC = m.c[m.ends - 1]
    sma = pd.Series(DC).rolling(50).mean().to_numpy()
    return DC, sma


def years_and_trend(m, Vs, P30, lg30):
    say("E. Good years vs bad years ($ a year; gold's trendiness):")
    yrs = range(2017, 2027)
    inbig = np.zeros(len(P30["tc"]), bool)
    for d in (1, -1):
        for b0, b1 in zip(lg30[d]["b0"], lg30[d]["b1"]):
            inbig[b0:b1 + 1] = True
    Y = P30["tc"].astype("datetime64[Y]").astype(int) + 1970
    DC = m.c[m.ends - 1]
    DY = m.D.astype("datetime64[Y]").astype(int) + 1970
    head = "   year: " + " ".join(f"{y:>7}" for y in yrs)
    say(head)
    say("   in big move: " + " ".join(f"{inbig[Y == y].mean():7.0%}" for y in yrs))
    eff = []
    for y in yrs:
        c = DC[DY == y]
        eff.append(abs(c[-1] - c[0]) / np.abs(np.diff(c)).sum() if len(c) > 2 else np.nan)
    say("   move/path:   " + " ".join(f"{e:7.0%}" for e in eff))
    for lab, V in Vs.items():
        YY = V["T"].astype("datetime64[Y]").astype(int) + 1970
        say(f"   {lab:12s} " + " ".join(f"{V['R'][YY == y].sum() * DOL:+7.0f}" for y in yrs))
    DCd, sma = daily_tables(m)
    say("   Split by the daily trend (yesterday's close vs its 50-day average, in the trade's direction), $ a month:")
    for lab, V in Vs.items():
        di = m.di[V["j"]] - 1
        ok = di >= 50
        al = np.zeros(len(di), bool)
        al[ok] = (DCd[di[ok]] - sma[di[ok]]) * V["d"][ok] > 0
        parts = []
        for pi, p in enumerate(PNAMES):
            pm = V["per"] == pi
            parts.append(f"{PLAB[p]} with ${V['R'][pm & al].sum() * DOL / MONTHS[p]:+.0f} / against "
                         f"${V['R'][pm & ~al].sum() * DOL / MONTHS[p]:+.0f}")
        say(f"      {lab:12s} " + " | ".join(parts))


# ------------------------------------------------------------------ F: entry-time measures
FEATS = ("hour", "atr_ratio", "wave_atr", "wave_bars", "depth", "pb_bars", "rib_spread", "htf4", "d50", "ret20", "today", "vol_ratio")


def signal_table(m, P, tf, vol_bar):
    win = int(20 * 23 * 60 / tf)
    a = P["a"]
    a_avg = pd.Series(a).rolling(win, min_periods=win // 2).mean().shift(1).to_numpy()
    E8, E55 = R71.ema(P["bc"], 8), R71.ema(P["bc"], 55)
    v10 = pd.Series(vol_bar).rolling(10).sum().to_numpy()
    v10avg = pd.Series(v10).rolling(2000, min_periods=500).mean().shift(10).to_numpy()
    DC, sma = daily_tables(m)
    datr = m.atr
    hr = pd.DatetimeIndex(P["tc"] - MIN).hour.to_numpy()
    rows = []
    for d in (1, -1):
        sigs = sigs_for(P, d)
        s3 = [(x[0], x[1], x[2]) for x in sigs]
        K, res = R77.sim_set(m, P, s3, d, exits=("SWING",))
        J, X, R, _ = res["SWING"]
        for i, (k, pl, w, l0i, h1i, pli, dp) in enumerate(sigs):
            if J[i] < 0:
                continue
            j, px, stop, risk = entry_stop(m, P, k, pl, d)
            endc = min(P["last"][min(k + R77.MAXBARS, P["nb"] - 1)] + 1, m.n - 1)
            x3, f3 = R31.bracket2(m, j, d, px, stop, px + d * 3 * risk, endc)
            mfe3 = (f3 - px) * d > 0
            mi_ = P["last"][k]
            di = m.di[mi_]
            y = di - 1
            da = datr[di]
            day_open = m.o[m.cut[di]]
            f = {"hour": hr[k], "atr_ratio": a[k] / a_avg[k] if a_avg[k] > 0 else np.nan, "wave_atr": w / a[k],
                 "wave_bars": h1i - l0i, "depth": dp, "pb_bars": k - h1i, "rib_spread": (E8[k] - E55[k]) * d / a[k],
                 "htf4": float(P["htf"][d][k]),
                 "d50": (DC[y] - sma[y]) * d / da if y >= 50 and da > 0 else np.nan,
                 "ret20": (DC[y] - DC[y - 20]) * d / da if y >= 20 and da > 0 else np.nan,
                 "today": (P["bc"][k] - day_open) * d / da if da > 0 else np.nan,
                 "vol_ratio": v10[k] / v10avg[k] if v10avg[k] > 0 else np.nan}
            rows.append({"T": m.t[j], "d": d, "j": int(J[i]), "x": int(X[i]), "R": float(R[i]), "mfe3": bool(mfe3),
                         "k": int(k), "px": px, "stop": stop, "risk": risk, "endc": int(endc), **f})
    df = pd.DataFrame(rows).sort_values("j").reset_index(drop=True)
    df["per"] = per_of(df["T"].to_numpy().astype("datetime64[ns]"))
    return df[df["per"] >= 0].reset_index(drop=True)


def group_of(df, f):
    if f == "hour":
        bins = [(18, 23), (0, 2), (3, 5), (6, 8), (9, 11), (12, 15)]
        g = np.full(len(df), -1)
        for gi, (a, b) in enumerate(bins):
            g[(df[f] >= a) & (df[f] <= b)] = gi
        return g, [f"{a:02d}-{b:02d}h" for a, b in bins]
    if f == "htf4":
        return df[f].fillna(-1).astype(int).to_numpy(), ["4h fan no", "4h fan yes"]
    b = df["per"] == 0
    qs = np.nanquantile(df.loc[b, f], [0.2, 0.4, 0.6, 0.8])
    g = np.searchsorted(qs, df[f].to_numpy(), side="right")
    g = np.where(df[f].isna(), -1, g)
    labs = [f"<{qs[0]:.2f}"] + [f"{qs[i]:.2f}-{qs[i + 1]:.2f}" for i in range(3)] + [f">{qs[3]:.2f}"]
    return g, labs


def feature_study(df, tf):
    say(f"   {tf}m: {len(df)} signals; all-signal average R " + " | ".join(
        f"{PLAB[p]} {df.loc[df.per == i, 'R'].mean():+.3f}R (reach +3R {df.loc[df.per == i, 'mfe3'].mean():.0%})"
        for i, p in enumerate(PNAMES)))
    base = [df.loc[df.per == i, "R"].mean() for i in range(3)]
    hits = []
    for f in FEATS:
        g, labs = group_of(df, f)
        best, bv = None, -9
        for gi in range(len(labs)):
            s0 = (g == gi) & (df.per == 0).to_numpy()
            if s0.sum() >= 100 and df.loc[s0, "R"].mean() > bv:
                best, bv = gi, df.loc[s0, "R"].mean()
        if best is None:
            continue
        v = []
        for i in range(3):
            s = (g == best) & (df.per == i).to_numpy()
            v.append((int(s.sum()), df.loc[s, "R"].mean() if s.any() else np.nan, df.loc[s, "mfe3"].mean() if s.any() else np.nan))
        ok = v[0][0] >= 100 and v[0][1] >= 0.10 and all(v[i][1] > 0 and v[i][1] > base[i] for i in (1, 2))
        if ok:
            hits.append(f"{tf}m {f} {labs[best]}")
        say(f"      {f:10s} best 2017-22 group {labs[best]:>14s}: " + " | ".join(
            f"{v[i][0]} sig {v[i][1]:+.3f}R +3R {v[i][2]:.0%}" for i in range(3)) + ("  <- TELLS APART" if ok else ""))
    return hits


def model_study(df, tf):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    Xc = list(FEATS)
    tr = df.per == 0
    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200, random_state=79)
    clf.fit(df.loc[tr, Xc], df.loc[tr, "mfe3"])
    sc = clf.predict_proba(df[Xc])[:, 1]
    thr = np.quantile(sc[tr], 0.8)
    parts = []
    good = True
    for i, p in enumerate(PNAMES):
        s = (df.per == i).to_numpy()
        auc = roc_auc_score(df.loc[s, "mfe3"], sc[s]) if df.loc[s, "mfe3"].nunique() > 1 else np.nan
        top = s & (sc >= thr)
        top2 = s & (sc >= np.quantile(sc[s], 0.8))
        usd = 0.0
        for d in (1, -1):
            q = np.flatnonzero(top & (df.d == d).to_numpy())
            kp = R77.one_position(df["j"].to_numpy()[q], df["x"].to_numpy()[q], np.ones(len(q), bool))
            usd += df["R"].to_numpy()[q][kp].sum() * DOL / MONTHS[p]
        rr = df.loc[top, "R"].mean()
        parts.append(f"{PLAB[p]} AUC {auc:.3f}, top 20% {top.sum()} sig {rr:+.3f}R (period's own top 20% {df.loc[top2, 'R'].mean():+.3f}R), "
                     f"one-at-a-time ${usd:+.0f}/mo")
        if i > 0 and not (rr > 0 and usd > 0):
            good = False
    say(f"   {tf}m model (trained 2017-22): " + " | ".join(parts) + ("  <- TELLS APART" if good else ""))
    return good


# ------------------------------------------------------------------ G: one real move
def case_study(m, P1, lg1, V1, df1):
    end = P1["tc"][-1]
    st = end - np.timedelta64(30, "D")
    s = lg1[1]["s"] >= st
    if not s.any():
        say("   no big up-move in the last 30 days")
        return
    li = np.flatnonzero(s)[np.argmax(lg1[1]["size"][s])]
    a, b = lg1[1]["s"][li], lg1[1]["e"][li]
    size = lg1[1]["size"][li]
    w0, w1 = a - np.timedelta64(120, "m"), b + np.timedelta64(30, "m")
    say(f"   The move: {str(a)[:16]} -> {str(b)[:16]} New York, ${lg1[1]['p0'][li]:.2f} -> ${lg1[1]['p1'][li]:.2f} = "
        f"${size:.2f} an ounce (${size:.0f} on 0.01 lot = 1 ounce; at $33 risk per trade see below)")
    tr = []
    for lab, V in (("V1 (ribbon, London-NY)", V1),):
        sel = (V["T"] >= w0) & (V["T"] <= w1)
        say(f"   {lab}: {sel.sum()} trades in the window")
        for i in np.flatnonzero(sel):
            ex_px = V["px"][i] + V["d"][i] * V["R"][i] * V["risk"][i]
            say(f"      {str(V['T'][i])[11:16]} {'BUY ' if V['d'][i] > 0 else 'SELL'} at {V['px'][i]:.2f}, stop {V['stop'][i]:.2f} "
                f"(${V['risk'][i]:.2f} away) -> out {str(m.t[V['x'][i]])[11:16]} at ~{ex_px:.2f}: {V['R'][i]:+.2f}R = "
                f"${V['R'][i] * DOL:+.0f}")
            tr.append((V["j"][i], V["x"][i], V["d"][i], V["px"][i], V["stop"][i], ex_px, V["R"][i]))
    T1 = df1["T"].to_numpy().astype("datetime64[ns]")
    sel2 = (T1 >= w0) & (T1 <= w1)
    sub = df1[sel2]
    say(f"   Same pullback rule at any hour with no ribbon filter: {len(sub)} signals in the window (each judged alone): "
        f"{(sub.R > 0).sum()} won, {(sub.R <= 0).sum()} lost, sum {sub.R.sum():+.2f}R = ${sub.R.sum() * DOL:+.0f}")
    # picture
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams["text.parse_math"] = False
        w1p = max([w1] + [m.t[t_[1]] + np.timedelta64(10, "m") for t_ in tr])
        i0, i1 = int(np.searchsorted(m.t, w0)), int(np.searchsorted(m.t, w1p))
        tt = np.arange(i1 - i0)
        o, h, l, c = m.o[i0:i1], m.h[i0:i1], m.l[i0:i1], m.c[i0:i1]
        cc = m.c[max(0, i0 - 600):i1]
        e = {n: R71.ema(cc, n)[-(i1 - i0):] for n in (8, 13, 21)}
        fig, ax = plt.subplots(figsize=(15, 6.5), dpi=110)
        up = c >= o
        ax.vlines(tt, l, h, color="#555", lw=0.6)
        ax.bar(tt[up], (c - o)[up], bottom=o[up], color="#26a69a", width=0.7)
        ax.bar(tt[~up], (c - o)[~up], bottom=o[~up], color="#ef5350", width=0.7)
        for n, col in ((8, "#e6c200"), (13, "green"), (21, "darkred")):
            ax.plot(tt, e[n], color=col, lw=1.1, label=f"EMA {n}")
        ax.axvspan(int(np.searchsorted(m.t, a)) - i0, int(np.searchsorted(m.t, b)) - i0, color="#2196f3", alpha=0.06,
                   label=f"the big move (${size:.0f} an ounce)")
        for (j, x, d, px, stop, ex_px, R) in tr:
            xj, xx = j - i0, x - i0
            ax.plot([xj], [px], marker="^" if d > 0 else "v", ms=10, color="blue" if d > 0 else "black")
            ax.plot([xj, xj + 8], [stop, stop], color="red", lw=1.2)
            ax.plot([xx], [ex_px], marker="x", ms=9, color="green" if R > 0 else "red")
            ax.annotate(f"${R * DOL:+.0f}", (xx, ex_px), textcoords="offset points", xytext=(4, 6), fontsize=8,
                        color="green" if R > 0 else "red")
        stp = 30 if i1 - i0 < 400 else 60
        lab_t = [str(m.t[i0 + q])[11:16] for q in range(0, i1 - i0, stp)]
        ax.set_xticks(range(0, i1 - i0, stp))
        ax.set_xticklabels(lab_t, fontsize=8)
        ax.set_title(f"GOLD 1-minute, {str(a)[:10]} (New York time). Triangles = entries of the ribbon-pullback rule, "
                     f"red dash = its stop, x = exit with the result at $33 risk")
        ax.legend(loc="upper left", fontsize=8)
        ax.grid(alpha=0.2)
        fig.tight_layout()
        fig.savefig(OUT / "case_study.png")
        say("   picture: results/round79/case_study.png")
    except Exception as ex:  # noqa: BLE001
        say(f"   picture failed: {ex}")


# ------------------------------------------------------------------ main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    m = R29.Mkt("GOLD")
    vol = R29._V.pop("GOLD", None)
    C = R77.contexts(m)
    say(f"Round 79: why gold's big moves don't pay (plan: results/ROUND79_PLAN.md). XM costs mode = {MODE}; $ = R x $33.")
    say("Fixed setup: wave 3 ATR, pullback 23.6-50%, 2-bar turn, stop 0.25 ATR beyond the pullback low. Big move = leg >= 10 ATR.")
    say("")
    Ps, LG, Vs = {}, {}, {}
    for tf in (1, 5, 30):
        P = R77.prep_tf(m, tf, C)
        if tf == 1:   # check: same signals as round 77's detector
            rmin, rmax = R77.ZONES[ZONE]
            ls = R77.lists_for(P, 1)
            a_ = R77.waves(*ls, IMP, rmin, rmax, NTURN)
            b_ = waves2(*ls, IMP, rmin, rmax, NTURN)
            assert [x[:3] for x in a_] == [x[:3] for x in b_], "detector mismatch"
            say(f"Detector check: {len(a_)} 1-minute long signals identical to round 77's.")
        Ps[tf] = P
        LG[tf] = legs_all(P, tf)
        rows = version(m, P, 1, "RIBBON", "ACTIVE", "SWING") + version(m, P, -1, "RIBBON", "ACTIVE", "SWING")
        Vs[f"V{tf}"] = as_arr(rows, m)
        print(f"{tf}m prepared ({time.time() - t0:.0f}s)", flush=True)
    Vs["FIN"] = as_arr(version(m, Ps[30], 1, "RIBBON", "ACTIVE", "MM"), m)

    if MODE != "today":
        say("B (no costs). Where the money goes - trades inside big moves vs false starts:")
        for lab, V in Vs.items():
            ledger(lab, V, LG[30 if lab == "FIN" else int(lab[1:])])
        (OUT / f"results_{MODE}.txt").write_text("\n".join(L), encoding="utf-8")
        return

    say("A. How big is a 'huge' move, in dollars (per ounce = per 0.01 lot):")
    for tf in (1, 5, 30):
        section_sizes(m, tf, Ps[tf], LG[tf], Vs[f"V{tf}"])
    say("")
    say("B. Where the money goes - trades inside big moves (same direction) vs false starts, $ a month at $33 risk:")
    for lab, V in Vs.items():
        ledger(lab, V, LG[30 if lab == "FIN" else int(lab[1:])])
    say("")
    say("C. How much of a caught big move ends up in the pocket:")
    for lab, V in Vs.items():
        capture(lab, V, LG[30 if lab == "FIN" else int(lab[1:])])
    say("")
    say("D. Shakeouts - is the stop too tight?")
    for lab, V in Vs.items():
        shakeouts(m, Ps[30 if lab == "FIN" else int(lab[1:])], lab, V)
    for tf in (1, 5, 30):
        stop_widths(m, Ps[tf], f"V{tf} signals", "RIBBON", "ACTIVE", (1, -1))
    say("")
    years_and_trend(m, {k: v for k, v in Vs.items()}, Ps[30], LG[30])
    say("")
    say("F. Can anything at the moment of entry tell a big move from a false start? (any hour, no ribbon filter; SWING exit)")
    hits, models = [], []
    DF = {}
    for tf in (1, 5, 30):
        P = Ps[tf]
        if vol is not None:
            cs = np.r_[0.0, np.cumsum(vol)]
            vb = cs[P["last"] + 1] - cs[np.r_[0, P["last"][:-1] + 1]]
        else:
            vb = np.ones(P["nb"])
        df = signal_table(m, P, tf, vb)
        DF[tf] = df
        hits += feature_study(df, tf)
        if model_study(df, tf):
            models.append(f"{tf}m model")
        print(f"F {tf}m done ({time.time() - t0:.0f}s)", flush=True)
    say(f"   Measures that tell them apart (clue only): {', '.join(hits) if hits else 'none'}; models: {', '.join(models) if models else 'none'}")
    say("")
    say("G. One real move, trade by trade:")
    case_study(m, Ps[1], LG[1], Vs["V1"], DF[1])
    say("")
    say(f"Run time {time.time() - t0:.0f}s")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
