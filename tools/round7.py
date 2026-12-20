"""Round 7: Bitcoin CME-gap fill, weekly opening-range breakout (Crabel), breakout retest entries.

Plan (written before any result): results/INTRADAY_R7_PLAN.md
    python tools/round7.py   ->  results/round7/results.txt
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
import intraday_r6 as R6  # noqa: E402
import scalp_search as SS  # noqa: E402

OUT = ROOT / "results/round7"
MARKETS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "ETHUSD"]   # user scope 2026-11-30
CRYPTO_REF = {"BTCUSD": 75930.0, "ETHUSD": 2235.8}
NONE = 10 ** 9
H = np.timedelta64(60, "m")


def exit_idx(o, h, l, c, sp, d, jf, stop, tgt, end):
    """Like intraday_r6.stop_exit but also returns the exit minute and whether the target filled."""
    sl = slice(jf, end + 1)
    hs = (l[sl] <= stop) if d > 0 else (h[sl] + sp[sl] >= stop)
    ht = np.zeros(end - jf + 1, bool) if tgt is None else ((h[sl] >= tgt) if d > 0 else (l[sl] + sp[sl] <= tgt))
    i_s = int(np.argmax(hs)) if hs.any() else NONE
    i_t = int(np.argmax(ht)) if ht.any() else NONE
    if i_s == NONE and i_t == NONE:
        return c[end] + (sp[end] if d < 0 else 0.0), end, False
    if i_s <= i_t:
        i = jf + i_s
        return (min(stop, o[i]) if d > 0 else max(stop, o[i] + sp[i])), i, False
    i = jf + i_t
    return (max(tgt, o[i]) if d > 0 else min(tgt, o[i] + sp[i])), i, True


def swap_info(sym):
    e = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())

    def per(side):
        v = e[f"swap_{side}_points"]
        return v * e["point"] if e["swap_mode"] == 1 else v / e["contract_size"]
    return per("long"), per("short"), int(e.get("swap_rollover3days_mt5", 3)), sym in CRYPTO_REF


_SWAP_REF: dict = {}


def swap_ref(sym):
    """Price at which XM's swap table (data/<sym>_econ.json) was read. Swaps are a % of the position, so they are
    scaled by price / this reference (same rule as bot/backtest.py swap_ref_price). Round 27 audit fix, 2026-11-30:
    before it, gold / silver / FX were charged today's $ per unit for all of history (gold long 23%/yr in 2017)."""
    if sym in CRYPTO_REF:
        return CRYPTO_REF[sym]
    if sym not in _SWAP_REF:
        when = pd.Timestamp((ROOT / f"data/{sym.lower()}_econ.json").stat().st_mtime, unit="s")
        d = pd.read_csv(ROOT / f"data/{sym.lower()}_h1.csv", usecols=["time", "close"], parse_dates=["time"])
        w = d[(d.time > when - pd.Timedelta(days=10)) & (d.time <= when)]
        if len(w) < 24:
            w = d[d.time >= d.time.iloc[-1] - pd.Timedelta(days=30)]
        _SWAP_REF[sym] = float(w.close.median())
    return _SWAP_REF[sym]


def swap_cost(sym, info, d, t0, t1, px):
    """Swap in price units for a position held from t0 to t1. One rollover at 17:00 New York on each NY date in
    (t0, t1]: every day for crypto, Monday-Friday otherwise with x3 on the MT5 triple day (round 27 fix: the dates
    were one day early before, so Monday was skipped and the triple fell on Thursday). Scaled by px / swap_ref."""
    lng, sht, triple, crypto = info
    a = (pd.Timestamp(t0) - pd.Timedelta(hours=17)).normalize()
    b = (pd.Timestamp(t1) - pd.Timedelta(hours=17)).normalize()
    if b <= a:
        return 0.0
    rolls = pd.date_range(a + pd.Timedelta(days=1), b, freq="D")    # NY dates of the 17:00 rollovers
    if crypto:
        n = len(rolls)
    else:
        wd = (rolls.dayofweek + 1) % 7                                 # MT5: 0 Sunday ... 5 Friday
        n = int(((wd >= 1) & (wd <= 5)).sum() + 2 * (wd == triple).sum())
    per = lng if d > 0 else sht
    return n * per * px / swap_ref(sym)


# ------------------------------------------------------------------ A. CME gap
A_CFG = [(g, s) for g in (0.10, 0.25, 0.50) for s in (1, 2)]


def task_gap(sym):
    M = R6.load_min(sym)
    t, o, h, l, c, sp = (M[k] for k in ("t", "o", "h", "l", "c", "sp"))
    info = swap_info(sym)
    dd = pd.DataFrame({"date": M["date"], "h": h, "l": l}).groupby("date").agg(h=("h", "max"), l=("l", "min"))
    atr = (dd.h - dd.l).rolling(14).mean().shift(1)
    res = {cfg: ([], [], []) for cfg in A_CFG}
    fridays = [d for d in atr.index if pd.Timestamp(d).dayofweek == 4 and pd.Timestamp(d) >= pd.Timestamp("2018-01-01")]
    for F in fridays:
        F = np.datetime64(F)
        i_f = np.searchsorted(t, F + 17 * H) - 1
        if i_f < 0 or t[i_f] < F + 16 * H:
            continue
        i_s = np.searchsorted(t, F + np.timedelta64(2, "D") + 18 * H)
        if i_s + 1 >= len(t) or t[i_s] >= F + np.timedelta64(2, "D") + 19 * H:
            continue
        a = atr.get(pd.Timestamp(F))
        if a is None or not np.isfinite(a) or a <= 0:
            continue
        pf, ps = c[i_f], o[i_s]
        gap = ps - pf
        end = np.searchsorted(t, F + np.timedelta64(7, "D") + 16 * H + np.timedelta64(55, "m")) - 1
        jf = i_s + 1
        if end <= jf:
            continue
        d = -1 if gap > 0 else 1
        px = o[jf] + (sp[jf] if d > 0 else 0.0)
        for g, s in A_CFG:
            if abs(gap) < g * a or (pf - px) * d <= 0:
                continue
            dist = s * abs(gap)
            xp, xi, filled = exit_idx(o, h, l, c, sp, d, jf, px - d * dist, pf, end)
            pnl = (xp - px) * d + swap_cost(sym, info, d, t[jf], t[xi], px)
            res[(g, s)][0].append(pnl / dist)
            res[(g, s)][1].append(t[jf])
            res[(g, s)][2].append(filled)
    return ("A", sym, {f"g{g}_s{s}": (np.array(v[0]), np.array(v[1], dtype="datetime64[ns]"), np.array(v[2]))
                       for (g, s), v in res.items()})


# ------------------------------------------------------------------ B. weekly opening range
B_CFG = ["B1_stop_other", "B2_stop_mid", "B3_mid_target"]


def task_week(sym):
    M = R6.load_min(sym)
    t, o, h, l, c, sp = (M[k] for k in ("t", "o", "h", "l", "c", "sp"))
    info = swap_info(sym)
    res = {k: ([], []) for k in B_CFG}
    first = pd.Timestamp(t[0]).normalize()
    sundays = pd.date_range(first + pd.Timedelta(days=(6 - first.dayofweek) % 7), pd.Timestamp(t[-1]), freq="7D")
    for S in sundays:
        S = np.datetime64(S)
        a, b = np.searchsorted(t, S + 17 * H), np.searchsorted(t, S + np.timedelta64(1, "D") + 17 * H)
        e = np.searchsorted(t, S + np.timedelta64(5, "D") + 16 * H) - 1
        if b - a < 600 or e <= b + 1:
            continue
        rh, rl = h[a:b].max(), l[a:b].min()
        mid, width = (rh + rl) / 2, rh - rl
        hh, ll, ss = h[b:e + 1], l[b:e + 1], sp[b:e + 1]
        il, is_ = np.flatnonzero(hh + ss >= rh), np.flatnonzero(ll <= rl)
        jl, js = (il[0] if len(il) else NONE), (is_[0] if len(is_) else NONE)
        if jl == js:
            continue
        d, j = (1, jl) if jl < js else (-1, js)
        jf = b + j + 1
        if jf >= e:
            continue
        px = o[jf] + (sp[jf] if d > 0 else 0.0)
        lvl = rh if d > 0 else rl
        for k, stop, tgt in (("B1_stop_other", rl if d > 0 else rh, None), ("B2_stop_mid", mid, None),
                             ("B3_mid_target", mid, lvl + d * width)):
            dist = (px - stop) * d
            if dist <= 0 or (tgt is not None and (tgt - px) * d <= 0):
                continue
            xp, xi, _ = exit_idx(o, h, l, c, sp, d, jf, stop, tgt, e)
            pnl = (xp - px) * d + swap_cost(sym, info, d, t[jf], t[xi], px)
            res[k][0].append(pnl / dist)
            res[k][1].append(t[jf])
    return ("B", sym, {k: (np.array(v[0]), np.array(v[1], dtype="datetime64[ns]")) for k, v in res.items()})


# ------------------------------------------------------------------ C. breakout retest entry
C_CFG = ["BASE", "C1_level", "C2_half", "C3_vwap"]


def task_retest(sym):
    M = R6.load_min(sym)
    pt = float(json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())["point"])
    S = R6.sessions(M, R6.US0, R6.US1)
    rng = np.array([M["h"][ii].max() - M["l"][ii].min() for _, ii in S])
    unit = 0.5 * pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
    res = {k: ([], []) for k in C_CFG}
    for n in range(1, len(S)):
        dt, ii = S[n]
        u, pv = unit[n], rng[n - 1]
        if not (np.isfinite(u) and u > 0):
            continue
        o, h, l, c, sp, v, mn = (M[k][ii] for k in ("o", "h", "l", "c", "sp", "v", "mins"))
        o0 = o[0]
        X = {1: o0 + 0.5 * pv, -1: o0 - 0.5 * pv}
        il, is_ = np.flatnonzero(h + sp >= X[1]), np.flatnonzero(l <= X[-1])
        jl, js = (il[0] if len(il) else NONE), (is_[0] if len(is_) else NONE)
        if jl == js:
            continue
        d, j = (1, jl) if jl < js else (-1, js)
        if j + 1 >= len(o):
            continue
        tp = (h + l + c) / 3
        w = np.maximum(v, 1.0)
        vwp = np.r_[np.nan, (np.cumsum(tp * w) / np.cumsum(w))[:-1]]
        for k in C_CFG:
            if k == "BASE":
                jf = j + 1
                px = o[jf] + (sp[jf] if d > 0 else 0.0)
            else:
                lim = {"C1_level": np.full(len(o), X[d]), "C2_half": np.full(len(o), (X[d] + o0) / 2), "C3_vwap": vwp}[k]
                win = np.arange(j + 1, len(o))
                win = win[mn[win] < 13 * 60]
                hit = (l[win] + sp[win] <= lim[win] - pt) if d > 0 else (h[win] >= lim[win] + pt)
                if not hit.any():
                    continue
                jf = int(win[np.argmax(hit)])
                px = min(lim[jf], o[jf] + sp[jf]) if d > 0 else max(lim[jf], o[jf])
            stop = max(px - 2 * u, o0) if d > 0 else min(px + 2 * u, o0 + sp[jf])
            dist = (px - stop) * d
            if dist <= 0:
                continue
            xp, _, _ = exit_idx(o, h, l, c, sp, d, jf, stop, None, len(o) - 1)
            res[k][0].append((xp - px) * d / dist)
            res[k][1].append(M["t"][ii[jf]])
    return ("C", sym, {k: (np.array(v[0]), np.array(v[1], dtype="datetime64[ns]")) for k, v in res.items()})


# ------------------------------------------------------------------ report
def run(task):
    kind, sym = task
    return {"A": task_gap, "B": task_week}[kind](sym)


def pstats(R, T, a, b):
    m = (T >= np.datetime64(a)) & (T < np.datetime64(b))
    return SS.stats(R[m], T[m]), R[m]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tasks = [("A", "BTCUSD"), ("A", "ETHUSD")] + [("B", s) for s in MARKETS]
    with Pool(4) as pool:
        out = pool.map(run, tasks)
    pd.set_option("display.width", 220)
    P = SS.PERIODS
    L = ["ROUND 7 (plan results/INTRADAY_R7_PLAN.md) - XM 1-minute bars, XM spread floor + swaps, R after costs; 1R = $33",
         f"Run {time.strftime('%Y-%m-%d %H:%M')}, {time.time() - t0:.0f}s", ""]

    # A
    A = {o[1]: o[2] for o in out if o[0] == "A"}
    L.append("A. BITCOIN CME-GAP FILL (gate: BTC 2018-22 n>=100, avg>=+0.05R, t>=3, 3/5 yrs up; 2023-24 avg>=+0.03R, t>=1.5; ETH 2021-26 avg>0)")
    for cfg in A["BTCUSD"]:
        R, T, F = A["BTCUSD"][cfg]
        b, rb = pstats(R, T, "2018-01-01", "2023-01-01")
        c, _ = pstats(R, T, *P["check"])
        Re, Te, _ = A["ETHUSD"][cfg]
        eth = Re[Te >= np.datetime64("2021-01-01")]
        yb = pd.Series(rb).groupby(pd.DatetimeIndex(T[(T >= np.datetime64("2018-01-01")) & (T < np.datetime64("2023-01-01"))]).year).mean()
        g1 = b.get("n", 0) >= 100 and b["avg"] >= 0.05 and b["td"] >= 3 and (yb > 0).sum() >= 3
        g2 = g1 and c.get("n", 0) >= 20 and c["avg"] >= 0.03 and c["td"] >= 1.5 and len(eth) and eth.mean() > 0
        L.append(f"  {cfg:9} BTC 2018-22 n {b.get('n', 0):3d} avg {b.get('avg', np.nan):+.3f} t {b.get('td', np.nan):5.2f} yrs+ {int((yb > 0).sum())}/5 "
                 f"fill {F[T < np.datetime64('2023-01-01')].mean():.0%} | 2023-24 n {c.get('n', 0):3d} avg {c.get('avg', np.nan):+.3f} "
                 f"t {c.get('td', np.nan):5.2f} | ETH 2021-26 n {len(eth)} avg {eth.mean() if len(eth) else np.nan:+.3f} | pass {g2}")
        if g2:
            e, _ = pstats(R, T, *P["exam"])
            L.append(f"     EXAM 2025-26: n {e.get('n', 0)} avg {e.get('avg', np.nan):+.3f} t {e.get('td', np.nan):.2f} -> "
                     f"{'PASS' if e.get('n', 0) >= 10 and e['avg'] > 0.03 and e['td'] >= 2 else 'fail'}")
    L.append("")

    # B
    B = {o[1]: o[2] for o in out if o[0] == "B"}
    rows, store = [], {}
    for cfg in B_CFG:
        parts = [(s, *B[s][cfg]) for s in MARKETS]
        pooled = ("POOLED", np.concatenate([p[1] for p in parts]), np.concatenate([p[2] for p in parts]))
        for name, R, T in parts + [pooled]:
            o = np.argsort(T, kind="stable")
            R, T = R[o], T[o]
            store[(cfg, name)] = (R, T)
            b, _ = pstats(R, T, *P["build"])
            c, _ = pstats(R, T, *P["check"])
            nmin = 250 if name == "POOLED" else 150
            g1 = b.get("n", 0) >= nmin and b["avg"] >= 0.05 and b["td"] >= 3 and b["yrs_pos"] >= 4
            g2 = g1 and c.get("n", 0) >= 20 and c["avg"] >= 0.03 and c["td"] >= 1.5
            rows.append({"config": cfg, "market": name, "b_n": b.get("n", 0), "b_avg": b.get("avg"), "b_t": b.get("td"),
                         "b_yrs": b.get("yrs_pos"), "c_n": c.get("n", 0), "c_avg": c.get("avg"), "c_t": c.get("td"),
                         "G1": g1, "G2": g2})
    df = pd.DataFrame(rows)
    L.append(f"B. WEEKLY OPENING-RANGE BREAKOUT: {len(df)} tests, BUILD gate {int(df.G1.sum())}, BUILD + CHECK {int(df.G2.sum())}")
    L.append(df.round(3).to_string(index=False))
    for _, r in df[df.G2].iterrows():
        R, T = store[(r.config, r.market)]
        e, _ = pstats(R, T, *P["exam"])
        ok = e.get("n", 0) >= 20 and e["avg"] > 0.03 and e["td"] >= 2 and e["mo_pos"] >= 0.5
        L.append(f"  EXAM {r.config} {r.market}: n {e.get('n', 0)} avg {e.get('avg', np.nan):+.3f} t {e.get('td', np.nan):.2f} -> {'PASS' if ok else 'fail'}")
    L.append("")

    L.append("C. breakout retest entry: dropped (US indices out of scope, user 2026-11-30)")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
