"""Round 8: crypto weekend-gap continuation, variance-ratio regime switch, market intraday momentum at settlements.

Plan (written before any result): results/ROUND8_PLAN.md
    python tools/round8.py   ->  results/round8/results.txt
"""
from __future__ import annotations

import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import intraday_r6 as R6  # noqa: E402
import round7 as R7  # noqa: E402
import scalp_search as SS  # noqa: E402

OUT = ROOT / "results/round8"
MARKETS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "ETHUSD"]
CRYPTO = {"BTCUSD", "ETHUSD"}
H = np.timedelta64(60, "m")


# ------------------------------------------------------------------ A. weekend-gap continuation
def task_gapcont(sym):
    M = R6.load_min(sym)
    t, o, h, l, c, sp = (M[k] for k in ("t", "o", "h", "l", "c", "sp"))
    info = R7.swap_info(sym)
    dd = pd.DataFrame({"date": M["date"], "h": h, "l": l}).groupby("date").agg(h=("h", "max"), l=("l", "min"))
    atr = (dd.h - dd.l).rolling(14).mean().shift(1)
    res = {g: ([], []) for g in (0.10, 0.25, 0.50)}
    for F in [d for d in atr.index if pd.Timestamp(d).dayofweek == 4 and pd.Timestamp(d) >= pd.Timestamp("2018-01-01")]:
        F = np.datetime64(F)
        i_f = np.searchsorted(t, F + 17 * H) - 1
        i_s = np.searchsorted(t, F + np.timedelta64(2, "D") + 18 * H)
        if i_f < 0 or t[i_f] < F + 16 * H or i_s + 1 >= len(t) or t[i_s] >= F + np.timedelta64(2, "D") + 19 * H:
            continue
        a = atr.get(pd.Timestamp(F))
        if a is None or not np.isfinite(a) or a <= 0:
            continue
        pf, gap = c[i_f], o[i_s] - c[i_f]
        end = np.searchsorted(t, F + np.timedelta64(7, "D") + 16 * H + np.timedelta64(55, "m")) - 1
        jf = i_s + 1
        if end <= jf or gap == 0:
            continue
        d = 1 if gap > 0 else -1
        px = o[jf] + (sp[jf] if d > 0 else 0.0)
        dist = (px - pf) * d
        if dist <= 0:
            continue
        for g in res:
            if abs(gap) < g * a:
                continue
            xp, xi, _ = R7.exit_idx(o, h, l, c, sp, d, jf, pf, None, end)
            res[g][0].append(((xp - px) * d + R7.swap_cost(sym, info, d, t[jf], t[xi], px)) / dist)
            res[g][1].append(t[jf])
    return ("A", sym, {f"g{g}": (np.array(v[0]), np.array(v[1], dtype="datetime64[ns]")) for g, v in res.items()})


# ------------------------------------------------------------------ B. variance-ratio regime switch
def make_bars(M, minutes):
    df = pd.DataFrame({"o": M["o"], "h": M["h"], "l": M["l"], "c": M["c"], "sp": M["sp"]}, index=pd.DatetimeIndex(M["t"]))
    rule = f"{minutes}min"
    kw = {"offset": "1h"} if minutes == 240 else {}
    b = df.resample(rule, label="left", closed="left", **kw).agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "sp": "first"}).dropna()
    b = b[b.index >= "2016-06-01"]
    return b


def task_regime(arg):
    sym, minutes = arg
    M = R6.load_min(sym)
    info = R7.swap_info(sym)
    b = make_bars(M, minutes)
    o, h, l, c, sp = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "sp"))
    t = b.index.to_numpy()
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    cs = pd.Series(c)
    dh20, dl20 = pd.Series(h).rolling(20).max().shift(1).to_numpy(), pd.Series(l).rolling(20).min().shift(1).to_numpy()
    dh10, dl10 = pd.Series(h).rolling(10).max().shift(1).to_numpy(), pd.Series(l).rolling(10).min().shift(1).to_numpy()
    mid, sd = cs.rolling(20).mean().to_numpy(), cs.rolling(20).std().to_numpy()
    lr = np.log(cs)
    v1 = lr.diff().rolling(120).var()
    v4 = lr.diff(4).rolling(120).var()
    vr = (v4 / (4 * v1)).to_numpy()
    res = {}
    for mode in ("SWITCH", "TREND", "FADE"):
        R, T = [], []
        pos = 0
        i = 130
        while i < len(c) - 1:
            if pos == 0:
                if not (np.isfinite(atr[i]) and atr[i] > 0 and np.isfinite(vr[i])):
                    i += 1
                    continue
                use = mode if mode != "SWITCH" else ("TREND" if vr[i] > 1.1 else "FADE" if vr[i] < 0.9 else None)
                d = 0
                if use == "TREND":
                    d = 1 if c[i] > dh20[i] else -1 if c[i] < dl20[i] else 0
                elif use == "FADE":
                    d = 1 if c[i] < mid[i] - 2 * sd[i] else -1 if c[i] > mid[i] + 2 * sd[i] else 0
                if d == 0:
                    i += 1
                    continue
                e = i + 1
                px = o[e] + (sp[e] if d > 0 else 0.0)
                dist = 2 * atr[i]
                stop = px - d * dist
                pos, kind = d, use
                j = e
                xp, xj = None, None
                while j < len(c):
                    if d > 0 and l[j] <= stop:
                        xp, xj = (stop if j == e else min(stop, o[j])), j
                        break
                    if d < 0 and h[j] + sp[j] >= stop:
                        xp, xj = (stop if j == e else max(stop, o[j] + sp[j])), j
                        break
                    if j + 1 >= len(c):
                        xp, xj = c[j] + (sp[j] if d < 0 else 0.0), j
                        break
                    if kind == "TREND":
                        out = (c[j] < dl10[j]) if d > 0 else (c[j] > dh10[j])
                    else:
                        out = ((c[j] >= mid[j]) if d > 0 else (c[j] <= mid[j])) or (j - e + 1 >= 20)
                    if out:
                        xp, xj = o[j + 1] + (sp[j + 1] if d < 0 else 0.0), j + 1
                        break
                    j += 1
                pnl = (xp - px) * d + R7.swap_cost(sym, info, d, t[e], t[xj], px)
                R.append(pnl / dist)
                T.append(t[e])
                pos = 0
                i = xj
            else:
                i += 1
        res[mode] = (np.array(R), np.array(T, dtype="datetime64[ns]"))
    tf = "H1" if minutes == 60 else "H4"
    return ("B", f"{sym}|{tf}", res)


# ------------------------------------------------------------------ C. market intraday momentum
def task_mim(sym):
    M = R6.load_min(sym)
    t, o, c, sp, h, l = (M[k] for k in ("t", "o", "c", "sp", "h", "l"))
    days = pd.DatetimeIndex(np.unique(M["date"]))
    if sym in CRYPTO:
        closes = [(pd.Timestamp(d) + pd.Timedelta(days=1)).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
                  for d in days]
        closes = sorted({x for x in closes})
        closes = [pd.Timestamp(x) for x in closes]
        closes = [(pd.Timestamp(d.date()) + pd.Timedelta(hours=0)) for d in []] or closes
    else:
        hh, mm = (13, 30) if sym == "GOLD" else (15, 0)
        closes = [pd.Timestamp(d) + pd.Timedelta(hours=hh, minutes=mm) for d in days if pd.Timestamp(d).dayofweek < 5]
    rows = []
    two = np.timedelta64(2, "m")
    for ct in closes:
        ct = np.datetime64(ct)
        ic = np.searchsorted(t, ct)
        if ic <= 0 or ic >= len(t) or t[ic - 1] < ct - two:
            continue
        rows.append({"ct": ct, "pclose": c[ic - 1], "ic": ic})
    out = {}
    for W in (30, 60):
        recs = []
        for k in range(1, len(rows)):
            r0, r1 = rows[k - 1], rows[k]
            ws = r1["ct"] - np.timedelta64(W, "m")
            iw = np.searchsorted(t, ws)
            if iw <= 0 or iw >= r1["ic"] or t[iw] > ws + two or t[iw - 1] < ws - np.timedelta64(10, "m"):
                continue
            sig = c[iw - 1] / r0["pclose"] - 1
            recs.append({"t": t[iw], "iw": iw, "ie": r1["ic"] - 1, "sig": sig,
                         "wret": c[r1["ic"] - 1] - o[iw]})
        D = pd.DataFrame(recs)
        D["wsd"] = D.wret.rolling(60).std().shift(1)
        D["ssd"] = D.sig.rolling(60).std().shift(1)
        for thr in (False, True):
            R, T = [], []
            for _, r in D.iterrows():
                if not (np.isfinite(r.wsd) and r.wsd > 0 and np.isfinite(r.ssd)) or r.sig == 0:
                    continue
                if thr and abs(r.sig) <= r.ssd:
                    continue
                d = 1 if r.sig > 0 else -1
                e, x = int(r.iw), int(r.ie)
                px = o[e] + (sp[e] if d > 0 else 0.0)
                xp, _, _ = R7.exit_idx(o, h, l, c, sp, d, e, px - d * 2 * r.wsd, None, x)
                R.append((xp - px) * d / r.wsd)
                T.append(r.t)
            out[f"W{W}_{'thr' if thr else 'all'}"] = (np.array(R), np.array(T, dtype="datetime64[ns]"))
    return ("C", sym, out)


# ------------------------------------------------------------------ main
def run(task):
    kind, arg = task
    return {"A": task_gapcont, "B": task_regime, "C": task_mim}[kind](arg)


def gates(R, T, nmin=250):
    P = SS.PERIODS
    out = {}
    for p in ("build", "check"):
        a, b = P[p]
        m = (T >= np.datetime64(a)) & (T < np.datetime64(b))
        out[p] = SS.stats(R[m], T[m])
    b, c = out["build"], out["check"]
    g1 = b.get("n", 0) >= nmin and b["avg"] >= 0.05 and b["td"] >= 3 and b["yrs_pos"] >= 4
    g2 = g1 and c.get("n", 0) >= 20 and c["avg"] >= 0.03 and c["td"] >= 1.5
    return b, c, g1, g2


def exam(R, T):
    a, b = SS.PERIODS["exam"]
    m = (T >= np.datetime64(a)) & (T < np.datetime64(b))
    e = SS.stats(R[m], T[m])
    return e, e.get("n", 0) >= 20 and e["avg"] > 0.03 and e["td"] >= 2 and e["mo_pos"] >= 0.5


def table(units, cfgs, title, gated_cfgs, L):
    rows, store = [], {}
    for cfg in cfgs:
        parts = [(name, *u[cfg]) for name, u in units]
        pooled = ("POOLED", np.concatenate([p[1] for p in parts]), np.concatenate([p[2] for p in parts]))
        for name, R, T in parts + [pooled]:
            o = np.argsort(T, kind="stable")
            R, T = R[o], T[o]
            store[(cfg, name)] = (R, T)
            b, c, g1, g2 = gates(R, T)
            gated = cfg in gated_cfgs
            rows.append({"config": cfg, "market": name, "b_n": b.get("n", 0), "b_avg": b.get("avg"), "b_t": b.get("td"),
                         "b_yrs": b.get("yrs_pos"), "c_n": c.get("n", 0), "c_avg": c.get("avg"), "c_t": c.get("td"),
                         "G1": gated and g1, "G2": gated and g2})
    df = pd.DataFrame(rows)
    g = df[df.config.isin(gated_cfgs)]
    L.append(f"{title}: {len(g)} gated tests, BUILD gate {int(g.G1.sum())}, BUILD + CHECK {int(g.G2.sum())}")
    L.append(df.round(3).to_string(index=False))
    for _, r in df[df.G2].iterrows():
        e, ok = exam(*store[(r.config, r.market)])
        L.append(f"  EXAM {r.config} {r.market}: n {e.get('n', 0)} avg {e.get('avg', np.nan):+.3f} t {e.get('td', np.nan):.2f} "
                 f"months up {e.get('mo_pos', np.nan):.0%} -> {'PASS' if ok else 'fail'}")
    L.append("")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tasks = [("A", "BTCUSD"), ("A", "ETHUSD")] + [("B", (s, m)) for s in MARKETS for m in (60, 240)] + [("C", s) for s in MARKETS]
    with Pool(4) as pool:
        out = pool.map(run, tasks)
    pd.set_option("display.width", 220)
    L = ["ROUND 8 (plan results/ROUND8_PLAN.md) - scope gold + 7 majors + BTC + ETH; XM spreads + swaps; R after costs; 1R = $33",
         f"Run {time.strftime('%Y-%m-%d %H:%M')}, {time.time() - t0:.0f}s", ""]
    A = {o[1]: o[2] for o in out if o[0] == "A"}
    L.append("A. CRYPTO WEEKEND-GAP CONTINUATION (exam-only: BTC 2025-26 avg >= +0.05R, t >= 2, ETH 2025-26 avg > 0)")
    for g in A["BTCUSD"]:
        parts = []
        ok = True
        for sym in ("BTCUSD", "ETHUSD"):
            R, T = A[sym][g]
            old = R[T < np.datetime64("2025-01-01")]
            new_m = T >= np.datetime64("2025-01-01")
            e = SS.stats(R[new_m], T[new_m]) if new_m.sum() >= 20 else {"n": int(new_m.sum()), "avg": R[new_m].mean() if new_m.any() else np.nan, "td": np.nan}
            if sym == "BTCUSD":
                ok &= e.get("n", 0) >= 10 and e.get("avg", -1) >= 0.05 and e.get("td", 0) >= 2
            else:
                ok &= e.get("avg", -1) > 0
            parts.append(f"{sym[:3]} 2018-24 n {len(old)} avg {old.mean() if len(old) else np.nan:+.3f} | 2025-26 n {e.get('n', 0)} "
                         f"avg {e.get('avg', np.nan):+.3f} t {e.get('td', np.nan):.2f}")
        L.append(f"  {g:6} " + " || ".join(parts) + f" -> {'PASS' if ok else 'fail'}")
    L.append("")
    B = [(o[1], o[2]) for o in out if o[0] == "B"]
    for tf in ("H1", "H4"):
        units = [(n.split("|")[0], u) for n, u in B if n.endswith(tf)]
        table(units, ["SWITCH", "TREND", "FADE"], f"B. VARIANCE-RATIO REGIME SWITCH {tf} (TREND / FADE = controls)", ["SWITCH"], L)
    C = [(o[1], o[2]) for o in out if o[0] == "C"]
    cfgs = list(C[0][1].keys())
    table(C, cfgs, "C. MARKET INTRADAY MOMENTUM AT SETTLEMENT", cfgs, L)
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
