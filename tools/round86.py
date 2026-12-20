"""Round 86: one model on the pooled trades of all passed streams; skip / halve the trades it expects to lose.

Plan (written before any result): results/ROUND86_PLAN.md
    python tools/round86.py     -> results/round86/results.txt
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round84 as R84  # noqa: E402

OUT = ROOT / "results/round86"
PER, RISK, MKT = R84.PER, R84.RISK, R84.MKT
MKS = sorted(set(MKT.values()))
QS = (0.10, 0.20, 0.33, 0.50)
FOLDS = ((2017, 2018), (2019, 2020), (2021, 2022))
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def daily_feats():
    F = {}
    for mk in MKS:
        d = pd.read_csv(ROOT / f"data/{mk}_d1.csv", parse_dates=["time"]).set_index("time")
        d = d[~d.index.duplicated()].sort_index()
        h, l, c = d["high"], d["low"], d["close"]
        pc = c.shift(1)
        tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
        a20 = tr.rolling(20).mean()
        ch = c.diff().abs()
        f = pd.DataFrame(index=d.index)
        f["atr_ratio"] = tr.rolling(5).mean() / tr.rolling(60).mean()
        for n in (10, 20, 40):
            f[f"er{n}"] = (c - c.shift(n)).abs() / ch.rolling(n).sum()
        f["mv20"] = (c - c.shift(20)) / a20
        f["mv60"] = (c - c.shift(60)) / a20
        f["d50"] = (c - c.rolling(50).mean()) / a20
        f["d200"] = (c - c.rolling(200).mean()) / a20
        hh, ll = h.rolling(20).max(), l.rolling(20).min()
        f["rpos"] = (c - ll) / (hh - ll)
        f["yrange"] = (h - l) / a20
        f["ymove"] = (c - pc) / a20
        F[mk] = f
    allx = pd.DataFrame({mk: F[mk]["er20"] for mk in MKS}).sort_index().ffill()
    alla = pd.DataFrame({mk: F[mk]["atr_ratio"] for mk in MKS}).sort_index().ffill()
    X = pd.DataFrame({"all_er20": allx.mean(1), "all_atr": alla.mean(1)})
    for mk, lab in (("btcusd", "btc_mv20"), ("gold", "gold_mv20"), ("us500cash", "spx_mv20")):
        X[lab] = F[mk]["mv20"].reindex(X.index).ffill()
    return F, X


def before(df, ts):
    """Row of df for the last day strictly before ts's day (i.e. known at the open)."""
    i = df.index.searchsorted(ts.normalize(), side="left") - 1
    return df.iloc[i] if i >= 0 else None


def table(tr, F, X):
    names = sorted({x[2] for x in tr})
    code = {n: k for k, n in enumerate(names)}
    by_exit = sorted(tr, key=lambda x: x[1])
    ex_t = np.array([np.datetime64(x[1]) for x in by_exit], "datetime64[ns]")
    ex_cs = np.r_[0.0, np.cumsum([x[3] for x in by_exit])]
    own = {}
    for n in names:
        t = sorted([x for x in tr if x[2] == n], key=lambda x: x[1])
        own[n] = (np.array([np.datetime64(x[1]) for x in t], "datetime64[ns]"), np.r_[0.0, np.cumsum([x[3] for x in t])])
    rows = []
    for x in tr:
        ts = x[0]
        t64 = np.datetime64(ts)
        r = {"stream": code[x[2]], "hour": ts.hour, "wday": ts.weekday()}
        f = before(F[MKT[x[2]]], ts)
        for k in F[MKT[x[2]]].columns:
            r[k] = np.nan if f is None else float(f[k])
        g = before(X, ts)
        for k in X.columns:
            r[k] = np.nan if g is None else float(g[k])
        et, cs = own[x[2]]
        k = int(np.searchsorted(et, t64, side="left"))
        r["own5"] = cs[k] - cs[max(k - 5, 0)]
        r["own20"] = cs[k] - cs[max(k - 20, 0)]
        k1 = int(np.searchsorted(ex_t, t64, side="left"))
        for days in (10, 30):
            k0 = int(np.searchsorted(ex_t, t64 - np.timedelta64(days, "D"), side="left"))
            r[f"all{days}"] = ex_cs[k1] - ex_cs[k0]
        rows.append(r)
    df = pd.DataFrame(rows)
    df["R"] = [x[3] for x in tr]
    df["entry"] = [x[0] for x in tr]
    df["exit"] = [x[1] for x in tr]
    return df, names


def model():
    return HistGradientBoostingRegressor(max_leaf_nodes=15, min_samples_leaf=100, learning_rate=0.05, max_iter=150,
                                         categorical_features=[0], random_state=86)


def scores(df, feats):
    y = df["R"].clip(-1.5, 4.0).to_numpy()
    Xv = df[feats].to_numpy()
    ey = df["entry"].dt.year.to_numpy()
    done = (df["exit"] < pd.Timestamp("2023-01-01")).to_numpy()
    s = np.full(len(df), np.nan)
    fm = {}
    for fy in FOLDS:
        test = np.isin(ey, fy)
        trn = done & ~test
        m = model().fit(Xv[trn], y[trn])
        s[test] = m.predict(Xv[test])
        fm[fy] = (m, test)
    m = model().fit(Xv[done], y[done])
    late = ey >= 2023
    s[late] = m.predict(Xv[late])
    return s, fm


def apply(tr, s, cut, mult):
    return [(x[0], x[1], x[2], x[3] * (mult if sc < cut else 1.0)) for x, sc in zip(tr, s) if not (mult == 0 and sc < cut)]


def in_per(tr, p):
    a, b = pd.Timestamp(PER[p][0]), pd.Timestamp(PER[p][1])
    return np.array([a <= x[1] < b for x in tr])


def rand_beat(tr, s, cut, mult, p, rng, n=1000):
    ip = in_per(tr, p)
    idx = np.flatnonzero(ip)
    k = int(np.sum(ip & (s < cut)))
    model_lost = R84.stats(apply(tr, s, cut, mult), *PER[p])["lost"]
    sub = [tr[i] for i in idx]
    worse = 0
    for _ in range(n):
        pick = set(rng.choice(len(sub), k, replace=False).tolist())
        t = [(x[0], x[1], x[2], x[3] * (mult if j in pick else 1.0)) for j, x in enumerate(sub) if not (mult == 0 and j in pick)]
        if R84.stats(t, *PER[p])["lost"] > model_lost:
            worse += 1
    return worse / n, k


def spearman(a, b):
    return float(pd.Series(np.asarray(a, float)).rank().corr(pd.Series(np.asarray(b, float)).rank()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(86)
    tr = R84.streams()
    F, X = daily_feats()
    df, names = table(tr, F, X)
    feats = [c for c in df.columns if c not in ("R", "entry", "exit")]
    say("Round 86: one model on the pooled trades of all passed streams (plan: results/ROUND86_PLAN.md). $33 a trade.")
    say(f"   {len(df)} trades, {len(names)} streams, {len(feats)} inputs; 2017-22 entries: {int(((df.entry >= '2017-01-01') & (df.entry < '2023-01-01')).sum())}; first entry {df.entry.min():%Y-%m-%d}")
    s, fm = scores(df, feats)
    b17 = ((df.entry >= pd.Timestamp("2017-01-01")) & (df.entry < pd.Timestamp("2023-01-01"))).to_numpy()
    say("")
    say("A. Information: how well the score ranks trades (rank correlation score vs R; 0 = no skill):")
    for p in PER:
        ip = in_per(tr, p)
        say(f"   {p}: {spearman(s[ip], df.R[ip]):+.3f} ({int(ip.sum())} trades)")
    say("   Per stream, 2023-26 (rank corr):")
    late = (df.entry >= pd.Timestamp("2023-01-01")).to_numpy()
    for k, n in enumerate(names):
        mm = late & (df.stream == k).to_numpy()
        if mm.sum() >= 20:
            say(f"      {n:20s} {mm.sum():5d} trades {spearman(s[mm], df.R[mm]):+.3f}")
    # permutation importance on the cross-fitted 2017-22 scores
    Xv = df[feats].to_numpy()
    base = spearman(s[b17], df.R[b17])
    imp = []
    for j, f in enumerate(feats):
        sp = s.copy()
        for fy, (m, test) in fm.items():
            Xp = Xv[test].copy()
            Xp[:, j] = rng.permutation(Xp[:, j])
            sp[test] = m.predict(Xp)
        imp.append((base - spearman(sp[b17], df.R[b17]), f))
    imp.sort(reverse=True)
    say("   Inputs the model leans on (drop in 2017-22 rank corr when shuffled): " + ", ".join(f"{f} {v:+.3f}" for v, f in imp[:8]))
    base_st = {p: R84.stats(tr, *PER[p]) for p in PER}
    say("")
    say("B. No change: " + " || ".join(f"{p} {R84.fmt(base_st[p])}" for p in PER))
    best, bs, res = None, -np.inf, {}
    for mode, mult in (("SKIP", 0.0), ("HALF", 0.5)):
        for q in QS:
            cut = float(np.quantile(s[b17], q))
            t = apply(tr, s, cut, mult)
            st = {p: R84.stats(t, *PER[p]) for p in PER}
            lab = f"{mode} bottom {int(round(q * 100))}%"
            res[lab] = (t, st, cut, mult)
            kept = []
            for p in PER:
                ip = in_per(tr, p)
                lo = ip & (s < cut)
                hi = ip & (s >= cut)
                kept.append(f"{p} cut {df.R[lo].mean():+.2f}R / kept {df.R[hi].mean():+.2f}R")
            sc = st["2017-22"]["day"] / abs(st["2017-22"]["dd"]) if st["2017-22"]["dd"] < 0 else np.inf
            say(f"   {lab}: " + " || ".join(f"{p} {R84.fmt(st[p])}" for p in PER))
            say(f"      " + " | ".join(kept))
            if sc > bs:
                best, bs = lab, sc
    t, st, cut, mult = res[best]
    ok1 = all(st[p]["lost"] < base_st[p]["lost"] for p in ("2023-24", "2025-26"))
    ok2 = all(st[p]["day"] >= 0.8 * base_st[p]["day"] for p in ("2023-24", "2025-26"))
    beats = {p: rand_beat(tr, s, cut, mult, p, rng) for p in ("2023-24", "2025-26")}
    ok3 = all(v[0] >= 0.90 for v in beats.values())
    say(f"   CHOSEN on 2017-22: {best}")
    say(f"      1. days lost lower in both: {'yes' if ok1 else 'no'} ({st['2023-24']['lost']:.0f} vs {base_st['2023-24']['lost']:.0f}; "
        f"{st['2025-26']['lost']:.0f} vs {base_st['2025-26']['lost']:.0f})")
    say(f"      2. $ a day >= 80% in both: {'yes' if ok2 else 'no'} (${st['2023-24']['day']:.2f} vs ${base_st['2023-24']['day']:.2f}; "
        f"${st['2025-26']['day']:.2f} vs ${base_st['2025-26']['day']:.2f})")
    say(f"      3. beats random cutting of the same number of trades: " + "; ".join(
        f"{p} {v[0]:.0%} ({v[1]} trades cut)" for p, v in beats.items()) + f" -> {'yes' if ok3 else 'no'}")
    verdict = ok1 and ok2 and ok3
    say(f"   -> {'WORKS' if verdict else 'does not work'}")
    say("")
    say("C. Back to $1,000:")
    for lab, tt in (("no change", tr), (best, t)):
        s0 = R84.stats(tt, *PER["2017-22"])
        size = RISK * 300 / abs(s0["dd"])
        say(f"   {lab}: ${size:.2f} a trade for a $300 worst drop in 2017-22 -> " + " | ".join(
            f"{p} ${R84.stats(tt, *PER[p], size=size)['day']:+.2f} a day (drop ${R84.stats(tt, *PER[p], size=size)['dd']:+,.0f})" for p in PER))
        s23 = R84.stats(tt, "2023-01-01", PER["2025-26"][1])
        size30 = RISK * 30 / s23["day"]
        say(f"      for $30 a day in 2023-26: ${size30:.0f} a trade -> 2023-26 worst drop "
            f"${R84.stats(tt, '2023-01-01', PER['2025-26'][1], size=size30)['dd']:+,.0f}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
