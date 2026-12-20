"""Round 80: the two gold clues from round 79 (30-minute entry-time model; 30-minute ribbon pullback with a wider stop) - real or luck?

Plan (written before any result): results/ROUND80_PLAN.md
    python tools/round80.py     -> results/round80/results.txt
"""
from __future__ import annotations

import copy
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round79 as R79  # noqa: E402

R77, R74, R31, R30, R29, R28 = R79.R77, R79.R74, R79.R31, R79.R30, R79.R29, R79.R28
OUT = ROOT / "results/round80"
DOL = 33.0
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
PN, PLAB, MONTHS, PB = R79.PNAMES, R79.PLAB, R79.MONTHS, R79.PB
NR = 20
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def mstats(T, R, a, b):
    s = (T >= a) & (T < b)
    months = pd.period_range(str(a)[:10], pd.Timestamp(str(b)[:10]) - pd.Timedelta(days=1), freq="M")
    if s.sum() < 3:
        return {"n": int(s.sum()), "avg": np.nan, "t": 0.0, "usd": 0.0, "yu": 0, "ny": 0}
    ser = pd.Series(R[s], index=pd.DatetimeIndex(T[s]))
    mo = ser.groupby(ser.index.to_period("M")).sum().reindex(months, fill_value=0.0)
    sd = mo.std(ddof=1)
    yr = ser.groupby(ser.index.year).sum()
    return {"n": int(s.sum()), "avg": float(R[s].mean()), "t": float(mo.mean() / (sd / np.sqrt(len(mo)))) if sd > 0 else 0.0,
            "usd": float(R[s].sum() * DOL / len(months)), "yu": int((yr > 0).sum()), "ny": int(len(yr))}


def fmt(st):
    return f"{st['n']} tr {st['avg']:+.3f}R t {st['t']:.2f} ${st['usd']:+.0f}/mo"


def rand_copies(m, tr, rng, a, b):
    """Round 74's random-timing copies for trades entered in [a, b): tr = (tj, d, tx, ratio, tm)."""
    rd = []
    for (tj, d, tx, ratio, tm) in tr:
        if not (a <= tj < b):
            continue
        dur = tx - tj
        vals = np.full(NR, np.nan)
        for q in range(NR):
            for _ in range(6):
                off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                tt = tj + off * DAY
                jj = int(np.searchsorted(m.t, tt))
                if jj >= m.n - 2 or abs(m.t[jj] - tt) > 2 * MIN:
                    continue
                e = max(m.idx_at(m.t[jj] + dur), jj + 1)
                p = m.o[jj] + (m.sp[jj] if d > 0 else 0.0)
                r = ratio * p
                if tm > 0:
                    x, fill = R31.bracket2(m, jj, d, p, p - d * r, p + d * tm * r, e)
                else:
                    x, fill = R30.held(m, jj, d, p, r, e)
                vals[q] = R30.rvalue(m, jj, x, d, p, fill, r)
                break
        rd.append(vals)
    return np.array(rd).reshape(-1, NR)


def beat(RD, real, rng):
    draws = np.array([np.nanmean(RD[np.arange(len(RD)), rng.integers(0, NR, len(RD))]) for _ in range(200)])
    return float((draws < real).mean()), float(np.nanmean(draws))


# ------------------------------------------------------------------ candidate A: the model
def fit_scores(df, train, label, leaves=15, leaf=200, rate=0.05, seed=79):
    from sklearn.ensemble import HistGradientBoostingClassifier
    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=rate, max_leaf_nodes=leaves, min_samples_leaf=leaf,
                                         random_state=seed)
    X = df[list(R79.FEATS)]
    clf.fit(X[train], df.loc[train, label])
    return clf.predict_proba(X)[:, 1]


def picked(df, sel):
    """One position at a time per side among selected signals -> row indices."""
    keep = []
    for d in (1, -1):
        q = np.flatnonzero(sel & (df.d == d).to_numpy())
        kp = R77.one_position(df["j"].to_numpy()[q], df["x"].to_numpy()[q], np.ones(len(q), bool))
        keep.append(q[kp])
    k = np.concatenate(keep)
    return k[np.argsort(df["j"].to_numpy()[k], kind="stable")]


def per_usd(df, rows, Rcol="R"):
    T = df["T"].to_numpy().astype("datetime64[ns]")[rows]
    R = df[Rcol].to_numpy()[rows]
    return {p: mstats(T, R, *PB[p]) for p in PN}, T, R


def add_label(m, df, mult):
    out = np.zeros(len(df), bool)
    for i, (j, d, px, stop, risk, endc) in enumerate(zip(df.j, df.d, df.px, df.stop, df.risk, df.endc)):
        _, f = R31.bracket2(m, int(j), int(d), px, stop, px + d * mult * risk, int(endc))
        out[i] = (f - px) * d > 0
    return out


def cand_a(m, m15, P, vb, rng):
    say("A. 30-minute entry-time model (any hour, no ribbon filter, SWING exit; top 20% of 2017-22 scores):")
    df = R79.signal_table(m, P, 30, vb)
    df15 = R79.signal_table(m15, P, 30, vb)
    assert (df.j.to_numpy() == df15.j.to_numpy()).all() and (df.d.to_numpy() == df15.d.to_numpy()).all()
    df["R15"] = df15["R"].to_numpy()
    df["mfe2"] = add_label(m, df, 2.0)
    df["mfe4"] = add_label(m, df, 4.0)
    tr0 = (df.per == 0).to_numpy()
    sc = fit_scores(df, tr0, "mfe3")
    sel = sc >= np.quantile(sc[tr0], 0.8)
    rows = picked(df, sel)
    st, T, R = per_usd(df, rows)
    say("   rule: " + " | ".join(f"{PLAB[p]} {fmt(st[p])}" for p in PN))
    a, b = PB["CHECK"][0], PB["EXAM"][1]
    s_oos = mstats(T, R, a, b)
    c1 = s_oos["usd"] > 0 and s_oos["t"] >= 1.5
    say(f"   1. 2023-26 together: {fmt(s_oos)} -> {'yes' if c1 else 'NO'}")
    tr = [(df["T"].iloc[i].to_datetime64().astype("datetime64[ns]"), int(df.d.iloc[i]), m.t[int(df.x.iloc[i])],
           float(df.risk.iloc[i] / df.px.iloc[i]), 0.0) for i in rows]
    RD = rand_copies(m, tr, rng, a, b)
    oo = (T >= a) & (T < b)
    bt, rnd = beat(RD, float(R[oo].mean()), rng)
    c2 = bt >= 0.90
    say(f"   2. random timing 2023-26: real {R[oo].mean():+.3f}R vs random {rnd:+.3f}R -> beat {bt:.0%} -> {'yes' if c2 else 'NO'}")
    st15, _, _ = per_usd(df, rows, "R15")
    c3 = st15["CHECK"]["usd"] > 0 and st15["EXAM"]["usd"] > 0
    say(f"   3. 1.5 x spread: " + " | ".join(f"{PLAB[p]} {fmt(st15[p])}" for p in PN) + f" -> {'yes' if c3 else 'NO'}")
    nb = [("top 10%", dict(top=0.10)), ("top 30%", dict(top=0.30)), ("label +2R", dict(label="mfe2")),
          ("label +4R", dict(label="mfe4")), ("7 leaves", dict(leaves=7)), ("31 leaves", dict(leaves=31)),
          (">=100 per leaf", dict(leaf=100)), (">=400 per leaf", dict(leaf=400)), ("rate 0.1", dict(rate=0.1)),
          ("seed 7", dict(seed=7))]
    good = 0
    say("   4. nearby settings (retrained on 2017-22):")
    for lab, kw in nb:
        top = kw.pop("top", 0.20)
        label = kw.pop("label", "mfe3")
        s2 = fit_scores(df, tr0, label, **kw)
        r2 = picked(df, s2 >= np.quantile(s2[tr0], 1 - top))
        st2, _, _ = per_usd(df, r2)
        ok = st2["CHECK"]["usd"] > 0 and st2["EXAM"]["usd"] > 0
        good += ok
        say(f"      {lab:15s}: " + " | ".join(f"{PLAB[p]} {fmt(st2[p])}" for p in PN) + ("  ok" if ok else ""))
    c4 = good >= 7
    say(f"      {good} of 10 positive in both 2023-24 and 2025-26 -> {'yes' if c4 else 'NO'}")
    tr01 = (df.per <= 1).to_numpy()
    s3 = fit_scores(df, tr01, "mfe3")
    r3 = picked(df, (s3 >= np.quantile(s3[tr01], 0.8)) & (df.per == 2).to_numpy())
    st3, _, _ = per_usd(df, r3)
    c5 = st3["EXAM"]["usd"] > 0
    say(f"   5. walk-forward (trained 2017-24): 2025-26 {fmt(st3['EXAM'])} -> {'yes' if c5 else 'NO'}")
    r4 = picked(df, df.htf4.to_numpy() == 1)
    st4, _, _ = per_usd(df, r4)
    r5 = picked(df, np.ones(len(df), bool))
    st5, _, _ = per_usd(df, r5)
    say("   compare - plain '4-hour fan agrees' filter: " + " | ".join(f"{PLAB[p]} {fmt(st4[p])}" for p in PN))
    say("   compare - every signal:                     " + " | ".join(f"{PLAB[p]} {fmt(st5[p])}" for p in PN))
    ok = c1 and c2 and c3 and c4 and c5
    say(f"   Verdict A: {'PASS' if ok else 'FAIL'}")
    extra_a(m, df, rows, r4, sc)
    return ok


def extra_a(m, df, rows, r_fan, sc):
    """Information only (after the verdict): what the passing model's trades look like."""
    say("   Extra checks (information only, after the verdict):")
    T = df["T"].to_numpy().astype("datetime64[ns]")[rows]
    R = df["R"].to_numpy()[rows]
    D = df["d"].to_numpy()[rows]
    a, b = PB["CHECK"][0], PB["EXAM"][1]
    oo = (T >= a) & (T < b)
    Ro = np.sort(R[oo])[::-1]
    say(f"      2023-26: {oo.sum()} trades ({oo.sum() / 47:.1f} a month), win {(R[oo] > 0).mean():.0%}, median {np.median(R[oo]):+.2f}R, "
        f"best 3 trades {Ro[:3].round(1).tolist()}R = {Ro[:3].sum() / max(R[oo].sum(), 1e-9):.0%} of the total; without them "
        f"${(R[oo].sum() - Ro[:3].sum()) * DOL / 47:+.0f}/mo")
    for d, lab in ((1, "buys"), (-1, "sells")):
        s = oo & (D == d)
        s0 = (T < a) & (D == d)
        say(f"      {lab}: 2017-22 {s0.sum()} tr {R[s0].mean():+.3f}R | 2023-26 {s.sum()} tr {R[s].mean() if s.any() else np.nan:+.3f}R "
            f"${R[s].sum() * DOL / 47:+.0f}/mo")
    Y = T.astype("datetime64[Y]").astype(int) + 1970
    say("      $ a year: " + " ".join(f"{y} {R[Y == y].sum() * DOL:+.0f}" for y in range(2017, 2027)))
    eq = np.cumsum(R[oo]) * DOL
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min())
    run = streak = 0
    for x in R[oo]:
        run = run + 1 if x <= 0 else 0
        streak = max(streak, run)
    hold = (m.t[df["x"].to_numpy()[rows][oo]] - m.t[df["j"].to_numpy()[rows][oo]]) / np.timedelta64(1, "h")
    say(f"      2023-26 worst drop ${dd:.0f}, longest losing run {streak} trades, median hold {np.median(hold):.1f} h")
    both = len(set(rows.tolist()) & set(r_fan.tolist()))
    say(f"      overlap with the plain 4-hour-fan filter: {both} of {len(rows)} model trades")
    risk = df["risk"].to_numpy()[rows]
    rr = risk[T >= PB["EXAM"][0]]
    say(f"      Lot check: 2025-26 median stop ${np.median(rr):.2f} an ounce -> $33 risk = {33 / np.median(rr) / 100:.3f} lot; "
        f"XM minimum 0.01 lot risks ${np.median(rr):.2f} (max stop ${rr.max():.2f})")
    imp = pd.Series(np.zeros(len(R79.FEATS)), index=list(R79.FEATS))
    tr0 = (df.per == 0).to_numpy()
    top = sc >= np.quantile(sc[tr0], 0.8)
    say("      What the model picks (2017-22 top 20% vs the rest, median): " + ", ".join(
        f"{f} {df.loc[tr0 & top, f].median():.2f} vs {df.loc[tr0 & ~top, f].median():.2f}" for f in R79.FEATS))
    del imp


# ------------------------------------------------------------------ candidate B: wider stop, 2R
def b_trades(m, P, imp=3.0, zone="24-50", nturn=2, sm=0.5, tmult=2.0, ses="ACTIVE"):
    rmin, rmax = R77.ZONES[zone]
    out = []
    for d in (1, -1):
        sigs = R77.waves(*R77.lists_for(P, d), imp, rmin, rmax, nturn)
        if d < 0:
            sigs = [(k, -pl, w) for k, pl, w in sigs]
        n = len(sigs)
        if n == 0:
            continue
        K = np.array([s[0] for s in sigs], np.int64)
        mi = R77.month_idx(P["tc"][K])
        msk = R77.ctx_mask(P, K, d, "RIBBON", ses) & (mi >= 0) & (mi < R77.NMO)
        J, X, R, RA = np.full(n, -1, np.int64), np.full(n, -1, np.int64), np.full(n, np.nan), np.zeros(n)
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
            x, fill = R31.bracket2(m, j, d, px, stop, px + d * tmult * risk, endc)
            J[i], X[i], R[i], RA[i] = j, x, R30.rvalue(m, j, x, d, px, fill, risk), risk / px
        for i in R77.one_position(J, X, msk).tolist():
            cap_end = min(P["last"][min(sigs[i][0] + R77.MAXBARS, P["nb"] - 1)] + 1, m.n - 1)
            out.append((m.t[J[i]], d, m.t[X[i]], RA[i], tmult, R[i], m.t[cap_end]))
    out.sort(key=lambda x: x[0])
    return out


def b_stats(tr):
    T = np.array([x[0] for x in tr], "datetime64[ns]")
    R = np.array([x[5] for x in tr])
    return {p: mstats(T, R, *PB[p]) for p in PN}, T, R


def cand_b(m, m15, P, P15, rng):
    say("B. 30-minute ribbon pullback, London-NY, stop 0.5 ATR beyond the pullback low, 2R target:")
    tr = b_trades(m, P)
    st, T, R = b_stats(tr)
    say("   rule: " + " | ".join(f"{PLAB[p]} {fmt(st[p])}" for p in PN))
    b = st["BUILD"]
    c1 = b["n"] >= 100 and b["avg"] >= 0.10 and b["t"] >= 2.0 and b["yu"] >= 4
    say(f"   1. 2017-22: {b['n']} trades, {b['avg']:+.3f}R, t {b['t']:.2f}, {b['yu']} of {b['ny']} years up -> {'yes' if c1 else 'NO'}")
    a0, b0 = PB["BUILD"]
    # random copies with the hold cap as the time limit (target / stop as shares of price)
    rt = [(x[0], x[1], x[6], x[3], x[4]) for x in tr]
    RD = rand_copies(m, rt, rng, a0, b0)
    bm = (T >= a0) & (T < b0)
    bt, rnd = beat(RD, float(R[bm].mean()), rng)
    c2 = bt >= 0.95
    say(f"   2. random timing 2017-22: real {R[bm].mean():+.3f}R vs random {rnd:+.3f}R -> beat {bt:.0%} -> {'yes' if c2 else 'NO'}")
    c3 = st["CHECK"]["avg"] > 0 and st["CHECK"]["t"] >= 1.0 and st["EXAM"]["avg"] > 0 and st["EXAM"]["usd"] > 0
    say(f"   3. 2023-24 {fmt(st['CHECK'])}; 2025-26 {fmt(st['EXAM'])} -> {'yes' if c3 else 'NO'}")
    st15, _, _ = b_stats(b_trades(m15, P15))
    c4 = all(st15[p]["avg"] > 0 for p in PN)
    say("   4. 1.5 x spread: " + " | ".join(f"{PLAB[p]} {fmt(st15[p])}" for p in PN) + f" -> {'yes' if c4 else 'NO'}")
    nb = [("stop 0.375 ATR", dict(sm=0.375)), ("stop 0.75 ATR", dict(sm=0.75)), ("target 1.5R", dict(tmult=1.5)),
          ("target 2.5R", dict(tmult=2.5)), ("target 3R", dict(tmult=3.0)), ("wave 2 ATR", dict(imp=2.0)),
          ("wave 4 ATR", dict(imp=4.0)), ("pullback 14.6-38.2", dict(zone="14-38")), ("pullback 38.2-61.8", dict(zone="38-62")),
          ("turn 1 bar", dict(nturn=1)), ("turn 3 bars", dict(nturn=3))]
    good = 0
    say("   5. nearby settings:")
    for lab, kw in nb:
        s2, _, _ = b_stats(b_trades(m, P, **kw))
        ok = s2["BUILD"]["avg"] > 0 and s2["BUILD"]["t"] >= 2.0 and s2["CHECK"]["avg"] > 0 and s2["EXAM"]["avg"] > 0
        good += ok
        say(f"      {lab:19s}: " + " | ".join(f"{PLAB[p]} {fmt(s2[p])}" for p in PN) + ("  ok" if ok else ""))
    c5 = good >= 8
    say(f"      {good} of 11 robust -> {'yes' if c5 else 'NO'}")
    ok = c1 and c2 and c3 and c4 and c5
    say(f"   Verdict B: {'PASS' if ok else 'FAIL'}")
    if ok:
        risk_usd = np.array([x[3] for x in tr]) * np.array([m.c[m.idx_at(x[0])] for x in tr])
        rec = risk_usd[T >= PB["EXAM"][0]]
        say(f"   Lot check: 2025-26 median stop ${np.median(rec):.2f} an ounce -> $33 risk = {33 / np.median(rec) / 100:.3f} lot "
            f"(XM minimum 0.01 lot = 1 ounce; risk at 0.01 lot ${np.median(rec):.2f})")
    return ok


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rng = np.random.default_rng(80)
    m = R29.Mkt("GOLD")
    vol = R29._V.pop("GOLD", None)
    m15 = copy.copy(m)
    m15.sp = m.sp * 1.5
    C = R77.contexts(m)
    P = R77.prep_tf(m, 30, C)
    P15 = P            # bars do not depend on the spread; fills use m15
    cs = np.r_[0.0, np.cumsum(vol)] if vol is not None else None
    vb = (cs[P["last"] + 1] - cs[np.r_[0, P["last"][:-1] + 1]]) if cs is not None else np.ones(P["nb"])
    say("Round 80: the two gold clues from round 79 - real or luck? (plan: results/ROUND80_PLAN.md). Today's XM costs; $ = R x $33.")
    say("")
    a = cand_a(m, m15, P, vb, rng)
    say("")
    b = cand_b(m, m15, P, P15, rng)
    say("")
    say(f"Result: A {'PASS' if a else 'FAIL'}, B {'PASS' if b else 'FAIL'}. Run time {time.time() - t0:.0f}s")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
