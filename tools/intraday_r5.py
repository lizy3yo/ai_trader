"""Intraday round 5: limit-order VWAP fades, round numbers (Osler), intraday periodicity (Heston-Korajczyk-Sadka).

Plan (written before any result): results/INTRADAY_R5_PLAN.md
    python tools/intraday_r5.py   ->  results/intraday_r5/results.txt, configs.csv
"""
from __future__ import annotations

import json
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import scalp_search as SS  # noqa: E402

OUT = ROOT / "results/intraday_r5"
MARKETS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "US500Cash", "US100Cash"]
INDEX = {"US500Cash", "US100Cash"}
GRID = {"EURUSD": .01, "GBPUSD": .01, "USDJPY": 1.0, "USDCHF": .01, "USDCAD": .01, "AUDUSD": .01, "NZDUSD": .01,
        "GOLD": 10.0, "BTCUSD": 1000.0, "US500Cash": 50.0, "US100Cash": 100.0}
F1 = [(k, s) for k in (1.5, 2.0, 2.5) for s in (1.0, 2.0)]
F2 = [(mode, m, tg) for mode in ("reject", "break") for m in (1, 2) for tg in (1, 2)]
F3 = [(N, tau) for N in (20, 40, 60) for tau in (0.5, 1.0, 2.0)]
MAX_TRADES = 4
NONE = 10 ** 9


# ------------------------------------------------------------------ exits
def run_exit(D, dirn, e, fill, stop, tgt, tgt_dyn, E):
    """Walk minutes e..E. Stop first on ties; a target cannot fill in the entry minute; limit targets need a
    one-point trade-through. Returns (exit index, profit in price)."""
    o, h, l, c, sp, pt = D["o"], D["h"], D["l"], D["c"], D["sp"], D["pt"]
    sl = slice(e, E + 1)
    n = E - e + 1
    tp_arr = tgt_dyn[sl] if tgt_dyn is not None else (np.full(n, tgt) if tgt is not None else None)
    if dirn > 0:
        hs = l[sl] <= stop
        ht = (h[sl] >= tp_arr + pt) if tp_arr is not None else np.zeros(n, bool)
    else:
        hs = h[sl] + sp[sl] >= stop
        ht = (l[sl] + sp[sl] <= tp_arr - pt) if tp_arr is not None else np.zeros(n, bool)
    ht = ht & np.isfinite(tp_arr) if tp_arr is not None else ht
    ht[0] = False
    i_s = int(np.argmax(hs)) if hs.any() else NONE
    i_t = int(np.argmax(ht)) if ht.any() else NONE
    if i_s == NONE and i_t == NONE:
        x = E
        px = c[x] if dirn > 0 else c[x] + sp[x]
    elif i_s <= i_t:
        x = e + i_s
        if dirn > 0:
            px = stop if x == e else min(stop, o[x])
        else:
            px = stop if x == e else max(stop, o[x] + sp[x])
    else:
        x = e + i_t
        tv = tp_arr[i_t]
        px = max(tv, o[x]) if dirn > 0 else min(tv, o[x] + sp[x])
    return x, (px - fill) if dirn > 0 else (fill - px)


# ------------------------------------------------------------------ families
def f1_day(D, k, s, market_entry=False):
    o, h, l, c, sp, v, mins, pt = D["o"], D["h"], D["l"], D["c"], D["sp"], D["v"], D["mins"], D["pt"]
    tp = (h + l + c) / 3
    w = np.maximum(v, 1.0)
    cw = np.cumsum(w)
    vw = np.cumsum(tp * w) / cw
    sd = np.sqrt(np.maximum(np.cumsum(w * tp * tp) / cw - vw ** 2, 0.0))
    vwp, sdp = np.r_[np.nan, vw[:-1]], np.r_[np.nan, sd[:-1]]
    act = (mins >= D["s0"] + 30) & (mins < D["s1"] - 60)
    last = len(o) - 1
    with np.errstate(invalid="ignore"):
        if not market_entry:
            L, U = vwp - k * sdp, vwp + k * sdp
            gate = act & (sdp > 0) & (s * sdp >= 4 * sp)
            lf, sf = gate & (l + sp <= L - pt), gate & (h >= U + pt)
        else:
            L, U = vw - k * sd, vw + k * sd
            gate = act & (sd > 0) & (s * sd >= 4 * sp)
            lf, sf = gate & (c <= L), gate & (c >= U)
    ev = lf | sf
    out, pos = [], 0
    while len(out) < MAX_TRADES:
        cand = np.flatnonzero(ev[pos:])
        if not len(cand):
            break
        j = pos + int(cand[0])
        if lf[j] and sf[j]:
            pos = j + 1
            continue
        dirn = 1 if lf[j] else -1
        if not market_entry:
            e, risk = j, s * sdp[j]
            fill = min(L[j], o[j] + sp[j]) if dirn > 0 else max(U[j], o[j])
        else:
            e, risk = j + 1, s * sd[j]
            if e >= last:
                break
            fill = o[e] + sp[e] if dirn > 0 else o[e]
        stop = fill - dirn * risk
        x, pnl = run_exit(D, dirn, e, fill, stop, None, vwp, min(e + 60, last))
        out.append((e, pnl / risk))
        pos = x + 1
    return out


def f2_day(D, G, mode, m, tg):
    o, h, l, sp, A, pt = D["o"], D["h"], D["l"], D["sp"], D["A"], D["pt"]
    cp, hmax, lmin = D["cprev"], D["hmax30"], D["lmin30"]
    n = len(o)
    Rup = (np.floor(cp / G + 1e-9) + 1) * G
    Rdn = (np.ceil(cp / G - 1e-9) - 1) * G
    d = 0.1 * A
    with np.errstate(invalid="ignore"):
        okA = np.isfinite(A) & (A > 0)
        fu = okA & (hmax < Rup - d)
        fd = okA & (lmin > Rdn + d)
        if mode == "reject":
            Pu, Pd = Rup - d, Rdn + d
            eu, ed = fu & (h >= Pu + pt), fd & (l + sp <= Pd - pt)
        else:
            Pu, Pd = Rup + d, Rdn - d
            eu, ed = fu & (h + sp >= Pu), fd & (l <= Pd)
    ev = eu | ed
    used, out, pos = set(), [], 0
    while len(out) < MAX_TRADES:
        cand = np.flatnonzero(ev[pos:])
        if not len(cand):
            break
        j = pos + int(cand[0])
        if j >= n - 1:
            break
        if eu[j] and ed[j]:
            pos = j + 1
            continue
        up = bool(eu[j])
        R = Rup[j] if up else Rdn[j]
        key = (int(round(R / G)), up)
        if key in used:
            pos = j + 1
            continue
        used.add(key)
        if mode == "reject":
            if up:
                dirn, fill, stop = -1, max(Pu[j], o[j]), R + m * A[j]
            else:
                dirn, fill, stop = 1, min(Pd[j], o[j] + sp[j]), R - m * A[j]
        else:
            if up:
                dirn, fill, stop = 1, max(Pu[j], o[j] + sp[j]), R - m * A[j]
            else:
                dirn, fill, stop = -1, min(Pd[j], o[j]), R + m * A[j]
        risk = (fill - stop) * dirn
        if not risk > 0:
            pos = j + 1
            continue
        x, pnl = run_exit(D, dirn, j, fill, stop, fill + dirn * tg * risk, None, n - 1)
        out.append((j, pnl / risk))
        pos = x + 1
    return out


# ------------------------------------------------------------------ market run
def prepare(sym):
    M = SS.load(sym)
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    pt = float(econ["point"])
    t = M["t"]
    k5 = np.searchsorted(M["t5"] + np.timedelta64(5, "m"), t, side="right") - 1
    A = np.where(k5 >= 0, M["atr5"][np.clip(k5, 0, None)], np.nan)
    # 30-minute ATR(14), completed bars only
    g = pd.DataFrame({"h": M["h"], "l": M["l"], "c": M["c"]}, index=pd.DatetimeIndex(t))
    b30 = g.resample("30min", label="left", closed="left").agg({"h": "max", "l": "min", "c": "last"}).dropna()
    pc = b30.c.shift()
    tr = np.maximum(b30.h - b30.l, np.maximum((b30.h - pc).abs(), (b30.l - pc).abs()))
    atr30 = tr.rolling(14).mean().to_numpy()
    k30 = np.searchsorted((b30.index + pd.Timedelta("30min")).to_numpy(), t, side="right") - 1
    A30 = np.where(k30 >= 0, atr30[np.clip(k30, 0, None)], np.nan)
    hmax30 = pd.Series(M["h"]).rolling(30).max().shift(1).to_numpy()
    lmin30 = pd.Series(M["l"]).rolling(30).min().shift(1).to_numpy()
    cprev = np.r_[np.nan, M["c"][:-1]]
    s0, s1 = (570, 955) if sym in INDEX else (180, 720)
    mins = M["mins"]
    idx = np.flatnonzero((mins >= s0) & (mins < s1))
    days = M["day"][idx]
    cut = np.flatnonzero(np.r_[True, days[1:] != days[:-1]])
    sessions = []
    for a, b in zip(cut, np.r_[cut[1:], len(idx)]):
        ii = idx[a:b]
        if len(ii) >= 0.6 * (s1 - s0):
            sessions.append(ii)
    return M, dict(pt=pt, A=A, A30=A30, hmax30=hmax30, lmin30=lmin30, cprev=cprev, s0=s0, s1=s1), sessions


def day_arrays(M, X, ii):
    return {"o": M["o"][ii], "h": M["h"][ii], "l": M["l"][ii], "c": M["c"][ii], "sp": M["sp"][ii], "v": M["v"][ii],
            "mins": M["mins"][ii], "A": X["A"][ii], "A30": X["A30"][ii], "hmax30": X["hmax30"][ii],
            "lmin30": X["lmin30"][ii], "cprev": X["cprev"][ii], "pt": X["pt"], "s0": X["s0"], "s1": X["s1"]}


def f3_market(M, X, sessions, D_list):
    """Same-slot seasonality: trailing N-day mean/t of the slot's return decides the side."""
    s0 = X["s0"]
    nslot = int(np.ceil((X["s1"] - s0) / 30))
    rows, first, lastm = [], [], []
    for D in D_list:
        slot = (D["mins"] - s0) // 30
        r = np.full(nslot, np.nan)
        f = np.full(nslot, -1)
        z = np.full(nslot, -1)
        for s in range(nslot):
            ix = np.flatnonzero(slot == s)
            if len(ix) >= 15:
                f[s], z[s] = ix[0], ix[-1]
                r[s] = D["c"][ix[-1]] / D["o"][ix[0]] - 1
        rows.append(r)
        first.append(f)
        lastm.append(z)
    R = pd.DataFrame(rows)
    res = {}
    for N, tau in F3:
        sh = R.shift(1)
        mu = sh.rolling(N, min_periods=N).mean()
        sdv = sh.rolling(N, min_periods=N).std()
        tt = (mu / (sdv / np.sqrt(N))).to_numpy()
        out_r, out_t = [], []
        for di, D in enumerate(D_list):
            for s in range(nslot):
                tv = tt[di, s]
                e, E = first[di][s], lastm[di][s]
                if not np.isfinite(tv) or abs(tv) <= tau or e < 0:
                    continue
                A = D["A30"][e]
                if not (np.isfinite(A) and A > 0):
                    continue
                dirn = 1 if tv > 0 else -1
                fill = D["o"][e] + D["sp"][e] if dirn > 0 else D["o"][e]
                _, pnl = run_exit(D, dirn, e, fill, fill - dirn * A, None, None, E)
                out_r.append(pnl / A)
                out_t.append(M["t"][sessions[di][e]])
        res[("F3", f"N{N}_t{tau}")] = (np.array(out_r), np.array(out_t, dtype="datetime64[ns]"))
    return res


def run_market(sym):
    t0 = time.time()
    M, X, sessions = prepare(sym)
    D_list = [day_arrays(M, X, ii) for ii in sessions]
    res = {}

    def collect(key, fn):
        rr, tt = [], []
        for ii, D in zip(sessions, D_list):
            for e, r in fn(D):
                rr.append(r)
                tt.append(M["t"][ii[e]])
        res[key] = (np.array(rr), np.array(tt, dtype="datetime64[ns]"))

    for k, s in F1:
        collect(("F1", f"k{k}_s{s}"), lambda D, k=k, s=s: f1_day(D, k, s))
        collect(("F1mkt", f"k{k}_s{s}"), lambda D, k=k, s=s: f1_day(D, k, s, market_entry=True))
    G = GRID[sym]
    for mode, m, tg in F2:
        collect(("F2", f"{mode}_m{m}_tg{tg}"), lambda D, mode=mode, m=m, tg=tg: f2_day(D, G, mode, m, tg))
    res.update(f3_market(M, X, sessions, D_list))
    print(f"{sym}: {len(sessions)} sessions, {time.time() - t0:.0f}s", flush=True)
    return sym, res


# ------------------------------------------------------------------ scoring
def period_stats(R, T, per):
    a, b = SS.PERIODS[per]
    m = (T >= np.datetime64(a)) & (T < np.datetime64(b))
    return SS.stats(R[m], T[m])


def g1(s):
    return s.get("n", 0) >= 250 and s["avg"] >= 0.05 and s["td"] >= 3 and s["yrs_pos"] >= 4


def g2(s):
    return s.get("n", 0) >= 20 and s["avg"] >= 0.03 and s["td"] >= 1.5


def g3(s):
    return s.get("n", 0) >= 20 and s["avg"] > 0.03 and s["td"] >= 2 and s["mo_pos"] >= 0.5


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with Pool(4) as pool:
        allres = dict(pool.map(run_market, MARKETS))
    keys = sorted({k for r in allres.values() for k in r})
    rows = []
    store = {}
    for fam, cfg in keys:
        units = [(sym, *allres[sym][(fam, cfg)]) for sym in MARKETS]
        pooled = ("POOLED", np.concatenate([u[1] for u in units]), np.concatenate([u[2] for u in units]))
        for sym, R, T in units + [pooled]:
            o = np.argsort(T, kind="stable")
            R, T = R[o], T[o]
            store[(fam, cfg, sym)] = (R, T)
            b, c = period_stats(R, T, "build"), period_stats(R, T, "check")
            rows.append({"family": fam, "config": cfg, "market": sym,
                         "b_n": b.get("n", 0), "b_avg": b.get("avg"), "b_t": b.get("td"), "b_yrs": b.get("yrs_pos"),
                         "b_perday": b.get("per_day"),
                         "c_n": c.get("n", 0), "c_avg": c.get("avg"), "c_t": c.get("td"),
                         "G1": fam != "F1mkt" and g1(b), "G2": fam != "F1mkt" and g1(b) and g2(c)})
    df = pd.DataFrame(rows)
    gated = df[df.family != "F1mkt"]
    finals = gated[gated.G2].sort_values("c_t", ascending=False).head(10)
    exam = []
    for _, r in finals.iterrows():
        R, T = store[(r.family, r.config, r.market)]
        e = period_stats(R, T, "exam")
        exam.append({**r.to_dict(), "e_n": e.get("n", 0), "e_avg": e.get("avg"), "e_t": e.get("td"),
                     "e_mo": e.get("mo_pos"), "G3": g3(e)})
    df.to_csv(OUT / "configs.csv", index=False)

    L = ["INTRADAY ROUND 5 (plan results/INTRADAY_R5_PLAN.md) - XM 1-minute bars + recorded spreads, R per trade after costs",
         f"Run {time.strftime('%Y-%m-%d %H:%M')}, {time.time() - t0:.0f}s. 1R = $33 at 2% of $1,650 ($10 at 2% of $500).", ""]
    for fam, name in (("F1", "F1 VWAP-band limit fade"), ("F2", "F2 Round numbers"), ("F3", "F3 Intraday periodicity")):
        g = gated[gated.family == fam]
        L.append(f"{name}: {len(g)} tests, BUILD gate {int(g.G1.sum())}, BUILD + CHECK {int(g.G2.sum())}")
    L.append(f"All: {len(gated)} tests (chance BUILD passes at t>=3: ~{len(gated) * 0.00135:.1f}); "
             f"BUILD {int(gated.G1.sum())}, BUILD+CHECK {int(gated.G2.sum())}")
    L += ["", "POOLED (all 11 markets) per config, BUILD 2017-22 | CHECK 2023-24:"]
    pd.set_option("display.width", 200)
    pool_t = df[df.market == "POOLED"][["family", "config", "b_n", "b_avg", "b_t", "b_yrs", "b_perday", "c_n", "c_avg", "c_t"]]
    L.append(pool_t.round(3).to_string(index=False))
    L += ["", "Best 15 single-market tests by BUILD luck score (any gate):"]
    L.append(gated.sort_values("b_t", ascending=False).head(15)[
        ["family", "config", "market", "b_n", "b_avg", "b_t", "b_yrs", "c_n", "c_avg", "c_t", "G1", "G2"]].round(3).to_string(index=False))
    L += ["", "Limit order vs market order (F1, POOLED, BUILD average R):"]
    for k, s in F1:
        cfg = f"k{k}_s{s}"
        a = df[(df.family == "F1") & (df.config == cfg) & (df.market == "POOLED")].iloc[0]
        b = df[(df.family == "F1mkt") & (df.config == cfg) & (df.market == "POOLED")].iloc[0]
        L.append(f"  {cfg}: limit {a.b_avg:+.3f}R (n {a.b_n}) | market {b.b_avg:+.3f}R (n {b.b_n})")
    L += ["", f"EXAM 2025-26 (run once; {len(exam)} finalists):"]
    if exam:
        L.append(pd.DataFrame(exam)[["family", "config", "market", "b_avg", "b_t", "c_avg", "c_t", "e_n", "e_avg", "e_t",
                                     "e_mo", "G3"]].round(3).to_string(index=False))
        with open(OUT / "finalists.pkl", "wb") as f:
            pickle.dump({(r["family"], r["config"], r["market"]): store[(r["family"], r["config"], r["market"])]
                         for r in exam}, f)
    else:
        L.append("  none reached the exam")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
