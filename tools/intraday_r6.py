"""Intraday round 6: breakout meta-labeling, overnight-range breakout / fade, intraday index pairs.

Plan (written before any result): results/INTRADAY_R6_PLAN.md
    python tools/intraday_r6.py   ->  results/intraday_r6/results.txt
"""
from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import scalp_search as SS  # noqa: E402

OUT = ROOT / "results/intraday_r6"
US0, US1 = 570, 955            # 09:30 - 15:55 NY
EU0, EU1 = 180, 685            # 03:00 - 11:25 NY
NONE = 10 ** 9


# ------------------------------------------------------------------ data
def load_min(sym: str) -> dict:
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"])
    d = d[d.ny >= "2016-06-01"].sort_values("ny").drop_duplicates("ny").reset_index(drop=True)
    rec = d.spread.to_numpy(float) * float(econ["point"])
    c = d.close.to_numpy(float)
    last = d.ny.iloc[-1]
    recent = (d.ny >= last - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
    floor = np.median(rec[recent]) * c / np.median(c[recent])        # today's typical spread, scaled by price
    t = d.ny
    return {"sym": sym, "t": t.to_numpy(), "o": d.open.to_numpy(float), "h": d.high.to_numpy(float),
            "l": d.low.to_numpy(float), "c": c, "v": d.tick_volume.to_numpy(float), "sp": np.maximum(rec, floor),
            "mins": (t.dt.hour * 60 + t.dt.minute).to_numpy(), "date": t.dt.normalize().to_numpy()}


def sessions(M, s0, s1, need=0.8):
    """[(date, index array)] of sessions with >= need of their minutes and starting at s0."""
    idx = np.flatnonzero((M["mins"] >= s0) & (M["mins"] < s1))
    dates = M["date"][idx]
    cut = np.flatnonzero(np.r_[True, dates[1:] != dates[:-1]])
    out = []
    for a, b in zip(cut, np.r_[cut[1:], len(idx)]):
        ii = idx[a:b]
        if len(ii) >= need * (s1 - s0) and M["mins"][ii[0]] == s0:
            out.append((dates[a], ii))
    return out


def period_of(ts):
    for p, (a, b) in SS.PERIODS.items():
        if np.datetime64(a) <= ts < np.datetime64(b):
            return p
    return None


def pstats(R, T, per):
    a, b = SS.PERIODS[per]
    m = (T >= np.datetime64(a)) & (T < np.datetime64(b))
    return SS.stats(R[m], T[m])


def stop_exit(o, h, l, c, sp, d, jf, stop, tgt=None, end=None):
    """Exit from minute jf (inclusive) to end: stop first, then target (plain touch), else the last close."""
    end = len(o) - 1 if end is None else end
    sl = slice(jf, end + 1)
    hs = (l[sl] <= stop) if d > 0 else (h[sl] + sp[sl] >= stop)
    ht = np.zeros(end - jf + 1, bool) if tgt is None else ((h[sl] >= tgt) if d > 0 else (l[sl] + sp[sl] <= tgt))
    i_s = int(np.argmax(hs)) if hs.any() else NONE
    i_t = int(np.argmax(ht)) if ht.any() else NONE
    if i_s == NONE and i_t == NONE:
        return c[end] + (sp[end] if d < 0 else 0.0)
    if i_s <= i_t:
        i = jf + i_s
        return min(stop, o[i]) if d > 0 else max(stop, o[i] + sp[i])
    i = jf + i_t
    return max(tgt, o[i]) if d > 0 else min(tgt, o[i] + sp[i])


# ------------------------------------------------------------------ A. meta-labeling the breakout
def vbo_trades(sym):
    M = load_min(sym)
    S = sessions(M, US0, US1)
    O = np.array([M["o"][ii[0]] for _, ii in S])
    C = np.array([M["c"][ii[-1]] for _, ii in S])
    H = np.array([M["h"][ii].max() for _, ii in S])
    L = np.array([M["l"][ii].min() for _, ii in S])
    rng = H - L
    unit = 0.5 * pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
    unit100 = 0.5 * pd.Series(rng).rolling(100).mean().shift(1).to_numpy()
    rows, prevR = [], 0.0
    for n, (dt, ii) in enumerate(S):
        if n < 21 or not (np.isfinite(unit[n]) and unit[n] > 0 and np.isfinite(unit100[n])):
            continue
        o, h, l, c, sp = M["o"][ii], M["h"][ii], M["l"][ii], M["c"][ii], M["sp"][ii]
        u, pv, o0 = unit[n], rng[n - 1], o[0]
        hl, hs = np.flatnonzero(h + sp >= o0 + 0.5 * pv), np.flatnonzero(l <= o0 - 0.5 * pv)
        jl, js = (hl[0] if len(hl) else NONE), (hs[0] if len(hs) else NONE)
        if jl == js:
            continue
        d, j = (1, jl) if jl < js else (-1, js)
        jf = j + 1
        if jf >= len(o):
            continue
        px = o[jf] + (sp[jf] if d > 0 else 0.0)
        stop = max(px - 2 * u, o0) if d > 0 else min(px + 2 * u, o0 + sp[jf])
        dist = abs(px - stop)
        if dist <= 0:
            continue
        R = (stop_exit(o, h, l, c, sp, d, jf, stop) - px) * d / dist
        loc = (C[n - 1] - L[n - 1]) / rng[n - 1] if rng[n - 1] > 0 else 0.5
        rows.append({"date": dt, "sym": sym, "R": R, "trig": j, "side": d,
                     "gap": d * (o0 - C[n - 1]) / u, "prevrng": pv / (2 * u), "volreg": u / unit100[n],
                     "tr5": d * (o0 - C[n - 5]) / u, "tr20": d * (o0 - C[n - 20]) / u,
                     "body": d * (C[n - 1] - O[n - 1]) / u, "loc": loc if d > 0 else 1 - loc, "prevR": prevR,
                     "pre": (h[:j + 1].max() - l[:j + 1].min()) / u, "wd": pd.Timestamp(dt).weekday(),
                     "idx": 1.0 if sym == "US100Cash" else 0.0})
        prevR = R
    return pd.DataFrame(rows)


def task_meta(_):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    T = pd.concat([vbo_trades("US100Cash"), vbo_trades("US500Cash")]).sort_values("date").reset_index(drop=True)
    T = T[T.date >= "2017-01-01"].reset_index(drop=True)
    feats = ["trig", "side", "gap", "prevrng", "volreg", "tr5", "tr20", "body", "loc", "prevR", "pre", "wd", "idx"]
    models = {"A1_gbm": lambda: HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200,
                                                               min_samples_leaf=50, l2_regularization=1.0, random_state=0),
              "A2_logit": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000))}
    for name, mk in models.items():
        take = np.full(len(T), np.nan)
        for yr in range(2019, 2027):
            tr = T.date < f"{yr}-01-01"
            te = (T.date >= f"{yr}-01-01") & (T.date < f"{yr + 1}-01-01")
            if not te.any():
                continue
            y = (T.R[tr] > 0).astype(int)
            m = mk().fit(T.loc[tr, feats], y)
            p = m.predict_proba(T.loc[te, feats])[:, 1]
            take[te.to_numpy()] = (p >= y.mean()).astype(float)
        T[name] = take
    return ("A", T)


def meta_report(T):
    L = ["A. META-LABELING THE US100 / US500 BREAKOUT (walk-forward, trained only on earlier years)"]
    pers = {"2019-22": ("2019-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2027-01-01")}

    def sh(r, yrs):
        return r.mean() / r.std() * np.sqrt(len(r) / yrs) if len(r) > 2 and r.std() > 0 else np.nan

    verdict = {}
    for name in ("A1_gbm", "A2_logit"):
        ok_bc, ok_all = True, True
        lines = []
        for sym in ("US100Cash", "US500Cash"):
            for p, (a, b) in pers.items():
                s = T[(T.sym == sym) & (T.date >= a) & (T.date < b)]
                yrs = (min(pd.Timestamp(b), s.date.max() + pd.Timedelta(days=1)) - pd.Timestamp(a)).days / 365.25
                f = s[s[name] == 1]
                keep = len(f) / max(len(s), 1)
                good = (f.R.mean() > s.R.mean()) and (sh(f.R, yrs) > sh(s.R, yrs)) and keep >= 0.4
                if p != "2025-26":
                    ok_bc &= good
                ok_all &= good
                lines.append((sym, p, len(s), s.R.mean(), sh(s.R, yrs), len(f), f.R.mean(), sh(f.R, yrs), keep, good,
                              s.R.sum() * 33 / (yrs * 12), f.R.sum() * 33 / (yrs * 12)))
        verdict[name] = ok_all
        L.append(f"\n{name}: pass 2019-22 + 2023-24 on both = {ok_bc}" + (f"; with 2025-26 = {ok_all}" if ok_bc else " (exam not shown)"))
        L.append(f"  {'market':10} {'years':8} {'all n':>6} {'avg R':>7} {'Sharpe':>7} | {'taken':>6} {'avg R':>7} {'Sharpe':>7} {'kept':>5} better  $/mo all -> taken")
        for (sym, p, n, ar, sr, nf, af, sf, keep, good, ma, mf) in lines:
            if p == "2025-26" and not ok_bc:
                continue
            L.append(f"  {sym:10} {p:8} {n:6d} {ar:+7.3f} {sr:7.2f} | {nf:6d} {af:+7.3f} {sf:7.2f} {keep:5.0%} {str(good):6} ${ma:6.0f} -> ${mf:6.0f}")
    return L, verdict


# ------------------------------------------------------------------ B. overnight-range breakout / fade
B_CFG = ["B1_bo_mid", "B2_bo_open", "B3_bo_atr", "B4_fade_mid", "B5_fade_opp"]


def task_on(sym):
    M = load_min(sym)
    S = sessions(M, US0, US1)
    rng = np.array([M["h"][ii].max() - M["l"][ii].min() for _, ii in S])
    A = pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
    res = {k: ([], []) for k in B_CFG}
    t = M["t"]
    for n in range(1, len(S)):
        dt, ii = S[n]
        if not (np.isfinite(A[n]) and A[n] > 0):
            continue
        a = np.searchsorted(t, S[n - 1][0] + np.timedelta64(18 * 60, "m"))
        b = ii[0]
        if b - a < 300:
            continue
        onh, onl = M["h"][a:b].max(), M["l"][a:b].min()
        mid = (onh + onl) / 2
        o, h, l, c, sp, mn = (M[k][ii] for k in ("o", "h", "l", "c", "sp", "mins"))
        o0 = o[0]
        if not (onl < o0 < onh):
            continue
        tt = t[ii]
        # breakout
        hl, hs = np.flatnonzero(h + sp >= onh), np.flatnonzero(l <= onl)
        jl, js = (hl[0] if len(hl) else NONE), (hs[0] if len(hs) else NONE)
        if jl != js:
            d, j = (1, jl) if jl < js else (-1, js)
            jf = j + 1
            if jf < len(o):
                px = o[jf] + (sp[jf] if d > 0 else 0.0)
                lvl = onh if d > 0 else onl
                for k, stop in (("B1_bo_mid", mid), ("B2_bo_open", o0), ("B3_bo_atr", lvl - d * 0.25 * A[n])):
                    dist = (px - stop) * d
                    if dist > 0:
                        res[k][0].append((stop_exit(o, h, l, c, sp, d, jf, stop) - px) * d / dist)
                        res[k][1].append(tt[jf])
        # fade: first touch before 12:00, then a 5-minute close back inside before 12:00
        tu, td_ = np.flatnonzero((h >= onh) & (mn < 720)), np.flatnonzero((l <= onl) & (mn < 720))
        ju, jd = (tu[0] if len(tu) else NONE), (td_[0] if len(td_) else NONE)
        if ju == jd:
            continue
        up = ju < jd
        j = ju if up else jd
        ends = np.arange(4, len(o), 5)                                     # last minute of each 5-minute bar
        ends = ends[(ends >= j) & (mn[ends] < 720)]
        back = ends[(c[ends] < onh)] if up else ends[(c[ends] > onl)]
        if not len(back):
            continue
        e = back[0]
        jf = e + 1
        if jf >= len(o):
            continue
        d = -1 if up else 1
        px = o[jf] + (sp[jf] if d > 0 else 0.0)
        stop = (h[:e + 1].max() + 0.1 * A[n]) if up else (l[:e + 1].min() - 0.1 * A[n])
        dist = (px - stop) * d
        if dist <= 0:
            continue
        for k, tgt in (("B4_fade_mid", mid), ("B5_fade_opp", onl if up else onh)):
            if (tgt - px) * d <= 0:
                continue
            res[k][0].append((stop_exit(o, h, l, c, sp, d, jf, stop, tgt) - px) * d / dist)
            res[k][1].append(tt[jf])
    return ("B", sym, {k: (np.array(v[0]), np.array(v[1], dtype="datetime64[ns]")) for k, v in res.items()})


# ------------------------------------------------------------------ C. intraday index pairs
PAIRS = [("US100Cash", "US500Cash", US0, US1), ("US30Cash", "US500Cash", US0, US1),
         ("US2000Cash", "US500Cash", US0, US1), ("GER40Cash", "EU50Cash", EU0, EU1)]
ZK = (2.0, 2.5, 3.0)


def session_grid(M, s0, s1):
    """date -> (o, c, sp) arrays on the full minute grid of the session (gaps forward-filled)."""
    out = {}
    L = s1 - s0
    for dt, ii in sessions(M, s0, s1):
        off = M["mins"][ii] - s0
        o, c, sp = (np.full(L, np.nan) for _ in range(3))
        o[off], c[off], sp[off] = M["o"][ii], M["c"][ii], M["sp"][ii]
        c = pd.Series(c).ffill().to_numpy()
        o = np.where(np.isnan(o), c, o)
        sp = pd.Series(sp).ffill().to_numpy()
        out[dt] = (o, c, sp)
    return out


def task_pair(pair):
    a_sym, b_sym, s0, s1 = pair
    GA, GB = session_grid(load_min(a_sym), s0, s1), session_grid(load_min(b_sym), s0, s1)
    days = sorted(set(GA) & set(GB))
    L = s1 - s0
    ends = np.arange(4, L, 5)
    hist = []                                                    # per day: (5-min log returns A, B)
    res = {zk: ([], []) for zk in ZK}
    for dt in days:
        oa, ca, spa = GA[dt]
        ob, cb, spb = GB[dt]
        la, lb = np.log(np.r_[oa[0], ca[ends]]), np.log(np.r_[ob[0], cb[ends]])
        ra, rb = np.diff(la), np.diff(lb)
        if len(hist) >= 60:
            HA = np.concatenate([h[0] for h in hist[-60:]])
            HB = np.concatenate([h[1] for h in hist[-60:]])
            beta = float((HA * HB).sum() / (HB * HB).sum())
            sig = float(np.std(HA - beta * HB, ddof=1))
            if beta > 0 and sig > 0:
                s = (la[1:] - la[0]) - beta * (lb[1:] - lb[0])
                z = s / (sig * np.sqrt(np.arange(1, len(ends) + 1)))
                for zk in ZK:
                    k, ntr = 0, 0
                    while k < len(ends) and ntr < 3:
                        m = ends[k]
                        if not (m >= 30 and m < L - 60 and abs(z[k]) >= zk):
                            k += 1
                            continue
                        dirn = -np.sign(z[k])                     # +1 = buy A / sell B
                        e = m + 1
                        risk = 1.5 * sig * np.sqrt(k + 1)
                        x, kk = L - 1, k + 1
                        while kk < len(ends):
                            if np.sign(z[kk]) != np.sign(z[k]) or abs(z[kk]) >= zk + 1.5:
                                x = min(ends[kk] + 1, L - 1)
                                break
                            kk += 1
                        pa_e, pa_x = (oa[e], oa[x] if x != L - 1 else ca[x])
                        pb_e, pb_x = (ob[e], ob[x] if x != L - 1 else cb[x])
                        gross = dirn * ((np.log(pa_x) - np.log(pa_e)) - beta * (np.log(pb_x) - np.log(pb_e)))
                        cost = (spa[e] / pa_e + spa[x] / pa_x) / 2 + beta * (spb[e] / pb_e + spb[x] / pb_x) / 2
                        res[zk][0].append((gross - cost) / risk)
                        res[zk][1].append(np.datetime64(dt) + np.timedelta64(int(s0 + e), "m"))
                        ntr += 1
                        k = kk + 1 if kk < len(ends) else len(ends)
        hist.append((ra, rb))
    name = f"{a_sym.replace('Cash', '')}/{b_sym.replace('Cash', '')}"
    return ("C", name, {f"z{zk}": (np.array(v[0]), np.array(v[1], dtype="datetime64[ns]")) for zk, v in res.items()})


# ------------------------------------------------------------------ main
def g1(s):
    return s.get("n", 0) >= 250 and s["avg"] >= 0.05 and s["td"] >= 3 and s["yrs_pos"] >= 4


def g2(s):
    return s.get("n", 0) >= 20 and s["avg"] >= 0.03 and s["td"] >= 1.5


def g3(s):
    return s.get("n", 0) >= 20 and s["avg"] > 0.03 and s["td"] >= 2 and s["mo_pos"] >= 0.5


def run(task):
    kind, arg = task
    if kind == "A":
        return task_meta(arg)
    if kind == "B":
        return task_on(arg)
    return task_pair(arg)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tasks = [("A", None)] + [("B", s) for s in ("US100Cash", "US500Cash", "US30Cash", "US2000Cash", "GOLD")] + \
            [("C", p) for p in PAIRS]
    with Pool(4) as pool:
        out = pool.map(run, tasks)
    L = ["INTRADAY ROUND 6 (plan results/INTRADAY_R6_PLAN.md) - XM 1-minute bars, XM spread floor, R after costs; 1R = $33",
         f"Run {time.strftime('%Y-%m-%d %H:%M')}, {time.time() - t0:.0f}s", ""]
    A = next(o[1] for o in out if o[0] == "A")
    la, _ = meta_report(A)
    L += la + [""]
    rows, store = [], {}
    for fam in ("B", "C"):
        units = [o for o in out if o[0] == fam]
        cfgs = list(units[0][2].keys())
        for cfg in cfgs:
            parts = [(u[1], *u[2][cfg]) for u in units]
            pooled = ("POOLED", np.concatenate([p[1] for p in parts]), np.concatenate([p[2] for p in parts]))
            for name, R, T in parts + [pooled]:
                o = np.argsort(T, kind="stable")
                R, T = R[o], T[o]
                store[(fam, cfg, name)] = (R, T)
                b, c = pstats(R, T, "build"), pstats(R, T, "check")
                rows.append({"family": fam, "config": cfg, "market": name, "b_n": b.get("n", 0), "b_avg": b.get("avg"),
                             "b_t": b.get("td"), "b_yrs": b.get("yrs_pos"), "c_n": c.get("n", 0), "c_avg": c.get("avg"),
                             "c_t": c.get("td"), "G1": g1(b), "G2": g1(b) and g2(c)})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "configs.csv", index=False)
    pd.set_option("display.width", 220)
    for fam, title in (("B", "B. OVERNIGHT-RANGE BREAKOUT / FADE"), ("C", "C. INTRADAY INDEX PAIRS")):
        g = df[df.family == fam]
        L.append(f"{title}: {len(g)} tests, BUILD gate {int(g.G1.sum())}, BUILD + CHECK {int(g.G2.sum())}")
        L.append(g[["config", "market", "b_n", "b_avg", "b_t", "b_yrs", "c_n", "c_avg", "c_t", "G1", "G2"]].round(3).to_string(index=False))
        L.append("")
    fin = df[df.G2].sort_values("c_t", ascending=False).head(10)
    L.append(f"EXAM 2025-26 (run once; {len(fin)} finalists from B / C):")
    for _, r in fin.iterrows():
        R, T = store[(r.family, r.config, r.market)]
        e = pstats(R, T, "exam")
        L.append(f"  {r.family} {r.config} {r.market}: n {e.get('n', 0)}, avg {e.get('avg', np.nan):+.3f}R, t {e.get('td', np.nan):.2f}, "
                 f"months up {e.get('mo_pos', np.nan):.0%} -> {'PASS' if g3(e) else 'fail'}")
    if not len(fin):
        L.append("  none reached the exam")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
