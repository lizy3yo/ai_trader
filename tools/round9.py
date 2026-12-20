"""Round 9: trend ensemble (gold / BTC / ETH), gold-silver ratio, walk-forward ML on 4-hour bars.

Plan (written before any result): results/ROUND9_PLAN.md
    python tools/round9.py   ->  results/round9/results.txt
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
import round7 as R7  # noqa: E402
import round8 as R8  # noqa: E402
import scalp_search as SS  # noqa: E402

OUT = ROOT / "results/round9"
MARKETS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "ETHUSD"]
PERS = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2026-12-01")}


def atr_arr(h, l, c, n):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    return pd.Series(tr).rolling(n).mean().to_numpy()


# ------------------------------------------------------------------ A. trend ensemble
def task_ens(sym):
    M = R6.load_min(sym)
    info = R7.swap_info(sym)
    out = {}
    for minutes, tf in ((60, "H1"), (240, "H4")):
        b = R8.make_bars(M, minutes)
        o, h, l, c, sp = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "sp"))
        t = b.index.to_numpy()
        for n in (12, 24, 48, 96):
            ema = pd.Series(c).ewm(span=n, adjust=False).mean().to_numpy()
            atr = atr_arr(h, l, c, n)
            rows = []
            i = n + 5
            while i < len(c) - 1:
                if not (np.isfinite(atr[i]) and atr[i] > 0 and c[i] > ema[i] + 2 * atr[i]):
                    i += 1
                    continue
                e = i + 1
                px = o[e] + sp[e]
                dist = 3 * atr[i]
                stop = px - dist
                j, xp, xj = e, None, None
                while j < len(c):
                    if l[j] <= stop:
                        xp, xj = (stop if j == e else min(stop, o[j])), j
                        break
                    if j + 1 >= len(c):
                        xp, xj = c[j], j
                        break
                    if c[j] < ema[j]:
                        xp, xj = o[j + 1], j + 1
                        break
                    j += 1
                pnl = xp - px + R7.swap_cost(sym, info, 1, t[e], t[xj], px)
                rows.append((t[e], t[xj], pnl / dist))
                i = xj
            out[(tf, n)] = rows
    return ("A", sym, out)


def monthly(dates, usd, a, b):
    s = pd.Series(np.asarray(usd, float), index=pd.DatetimeIndex(dates))
    s = s[(s.index >= a) & (s.index < b)]
    idx = pd.period_range(pd.Timestamp(a).to_period("M"), (pd.Timestamp(b) - pd.Timedelta(days=1)).to_period("M"), freq="M")
    m = s.groupby(s.index.to_period("M")).sum().reindex(idx, fill_value=0.0)
    m = m[m.index <= pd.Period("2026-11", "M")]
    d = s.groupby(s.index.normalize()).sum().sort_index()
    eq = d.cumsum()
    dd = float((eq - np.maximum(eq.cummax(), 0)).min()) if len(eq) else 0.0
    sh = m.mean() / m.std() * np.sqrt(12) if m.std() > 0 else np.nan
    return m.mean(), sh, dd


def bot_trades(stem):
    t = pd.read_csv(ROOT / f"data/backtests/{stem}.csv", parse_dates=["close_time"])
    t = t[(t["mode"] == "backtest") & (t.close_time >= "2017-01-01") & (t.risk_amount > 0)]
    return t.close_time.to_numpy(), (t.pnl / t.risk_amount * 33).to_numpy()


def report_A(A, L):
    L.append("A. TREND ENSEMBLE (8 Keltner components per market, each 1/8 of $33) vs THE CURRENT BOTS ($33 a trade)")
    bots = {"GOLD": "config", "BTCUSD": "config_btc_keltner", "ETHUSD": "config_eth_keltner"}
    port_e, port_b = ([], []), ([], [])
    verdict = {}
    for sym in ("GOLD", "BTCUSD", "ETHUSD"):
        ed, eu = [], []
        for k, rows in A[sym].items():
            for (_, x, r) in rows:
                ed.append(x)
                eu.append(r * 33 / 8)
        bd, bu = bot_trades(bots[sym])
        port_e[0].extend(ed); port_e[1].extend(eu)
        port_b[0].extend(bd); port_b[1].extend(bu)
        for p, (a, b) in PERS.items():
            em, es, edd = monthly(ed, eu, a, b)
            bm, bs, bdd = monthly(bd, bu, a, b)
            L.append(f"  {sym:7} {p}: ensemble ${em:6.1f}/mo Sharpe {es:5.2f} worst drop ${edd:7.0f} | bot ${bm:6.1f}/mo "
                     f"Sharpe {bs:5.2f} worst drop ${bdd:7.0f}")
    for p, (a, b) in PERS.items():
        em, es, edd = monthly(*port_e, a, b)
        bm, bs, bdd = monthly(*port_b, a, b)
        scaled = em * (bdd / edd) if edd < 0 else np.nan
        ok = es > bs and scaled > bm
        verdict[p] = ok
        if p == "2025-26" and not (verdict["2017-22"] and verdict["2023-24"]):
            L.append(f"  PORTFOLIO {p}: not shown (failed earlier periods)")
            continue
        L.append(f"  PORTFOLIO {p}: ensemble ${em:6.1f}/mo Sharpe {es:5.2f} drop ${edd:7.0f} (at the bots' drop: ${scaled:6.1f}/mo) | "
                 f"bots ${bm:6.1f}/mo Sharpe {bs:5.2f} drop ${bdd:7.0f} -> {'better' if ok else 'not better'}")
    passed = all(verdict.values())
    L.append(f"  verdict: {'PASS' if passed else 'FAIL'}")
    # components, BUILD average R per trade (information)
    L.append("  components 2017-22 avg R per trade (n): " + "; ".join(
        f"{sym[:4]} {tf}{n} {np.mean([r for (e, _, r) in rows if e < np.datetime64('2023-01-01') and e >= np.datetime64('2017-01-01')]):+.2f}"
        f"({sum(1 for (e, _, _) in rows if np.datetime64('2017-01-01') <= e < np.datetime64('2023-01-01'))})"
        for sym in ("GOLD", "BTCUSD", "ETHUSD") for (tf, n), rows in A[sym].items()))
    L.append("")


# ------------------------------------------------------------------ B. gold / silver ratio
def load_h1(sym):
    d = pd.read_csv(ROOT / f"data/{sym.lower()}_h1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"]).sort_values("ny").drop_duplicates("ny")
    d = d[d.ny >= "2015-06-01"].reset_index(drop=True)
    rec = d.spread.to_numpy(float) * econ["point"]
    rec_ok = (d.ny >= d.ny.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
    floor = np.median(rec[rec_ok]) * d.close.to_numpy() / np.median(d.close.to_numpy()[rec_ok])
    d["sp"] = np.maximum(rec, floor)
    return d.set_index("ny")


def task_ratio(_):
    G, S = load_h1("GOLD"), load_h1("SILVER")
    gi, si = R7.swap_info("GOLD"), R7.swap_info("SILVER")
    j = G.index.intersection(S.index)
    j = j[j.hour == 10]                               # the 10:00-11:00 New York hourly bar
    G2, S2 = G.loc[j], S.loc[j]
    lr = np.log(G2.close / S2.close)
    res = {}
    for L_ in (60, 120):
        mu, sd = lr.rolling(L_).mean(), lr.rolling(L_).std()
        z = ((lr - mu) / sd).to_numpy()
        sdv = sd.to_numpy()
        for zk in (1.5, 2.0, 2.5):
            R, T = [], []
            k = L_
            while k < len(j) - 1:
                if not (np.isfinite(z[k]) and abs(z[k]) >= zk):
                    k += 1
                    continue
                d = -np.sign(z[k])                          # +1 = buy gold / sell silver
                ent = j[k] + pd.Timedelta(hours=1)
                if ent not in G.index or ent not in S.index:
                    k += 1
                    continue
                ge, se = G.loc[ent], S.loc[ent]
                risk = (3.5 - abs(z[k])) * sdv[k]
                x = None
                for q in range(k + 1, min(k + 41, len(j))):
                    if np.sign(z[q]) != np.sign(z[k]) or abs(z[q]) >= 3.5 or q == k + 40:
                        x = q
                        break
                if x is None:
                    break
                ext = j[x] + pd.Timedelta(hours=1)
                if ext not in G.index or ext not in S.index:
                    k = x + 1
                    continue
                gx, sx = G.loc[ext], S.loc[ext]
                gross = d * (np.log(gx.open / ge.open) - np.log(sx.open / se.open))
                cost = (ge.sp / ge.open + gx.sp / gx.open) / 2 + (se.sp / se.open + sx.sp / sx.open) / 2
                swp = R7.swap_cost("GOLD", gi, d, ent, ext, ge.open) / ge.open + \
                    R7.swap_cost("SILVER", si, -d, ent, ext, se.open) / se.open
                R.append((gross - cost + swp) / risk)
                T.append(np.datetime64(ent))
                k = x + 1
            res[f"z{zk}_L{L_}"] = (np.array(R), np.array(T, dtype="datetime64[ns]"))
    return ("B", "GOLD/SILVER", res)


# ------------------------------------------------------------------ C. ML on 4-hour bars
def task_feats(sym):
    M = R6.load_min(sym)
    b = R8.make_bars(M, 240)
    o, h, l, c, sp = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "sp"))
    atr = atr_arr(h, l, c, 14)
    atr100 = atr_arr(h, l, c, 100)
    cs = pd.Series(c)
    F = pd.DataFrame(index=b.index)
    for k in (1, 3, 6, 12, 24, 48):
        F[f"r{k}"] = (cs - cs.shift(k)).to_numpy() / atr
    for n in (20, 50, 200):
        F[f"e{n}"] = (c - cs.ewm(span=n, adjust=False).mean().to_numpy()) / atr
    d = cs.diff()
    up, dn = d.clip(lower=0).rolling(14).mean(), (-d.clip(upper=0)).rolling(14).mean()
    F["rsi"] = (100 - 100 / (1 + up / dn)).to_numpy()
    m20, s20 = cs.rolling(20).mean(), cs.rolling(20).std()
    F["bb"] = ((cs - m20) / (2 * s20)).to_numpy()
    hh, ll = pd.Series(h).rolling(20).max(), pd.Series(l).rolling(20).min()
    F["chan"] = ((cs - ll) / (hh - ll)).to_numpy()
    F["atrr"] = atr / atr100
    F["hour"] = b.index.hour
    F["wd"] = b.index.dayofweek
    F["grp"] = 0 if len(sym) == 6 and sym not in ("BTCUSD", "ETHUSD") else (1 if sym == "GOLD" else 2)
    if sym == "GOLD":
        F["grp"] = 1
    F["y"] = (np.r_[c[6:], [np.nan] * 6] > np.r_[o[1:], [np.nan]]).astype(float)
    F.loc[F.index[-6:], "y"] = np.nan
    return ("C", sym, {"F": F, "o": o, "h": h, "l": l, "c": c, "sp": sp, "atr": atr, "t": b.index.to_numpy()},
            R7.swap_info(sym))


def ml_trades(sym, D, info, p_up, thr):
    o, h, l, c, sp, atr, t = (D[k] for k in ("o", "h", "l", "c", "sp", "atr", "t"))
    R, T = [], []
    i = 0
    n = len(c)
    while i < n - 8:
        p = p_up[i]
        if not np.isfinite(p) or not (np.isfinite(atr[i]) and atr[i] > 0) or (thr > p > 1 - thr):
            i += 1
            continue
        d = 1 if p >= thr else -1
        e = i + 1
        px = o[e] + (sp[e] if d > 0 else 0.0)
        dist = 2 * atr[i]
        stop = px - d * dist
        x_last = e + 5
        xp, xj = None, None
        for j in range(e, x_last + 1):
            if d > 0 and l[j] <= stop:
                xp, xj = (stop if j == e else min(stop, o[j])), j
                break
            if d < 0 and h[j] + sp[j] >= stop:
                xp, xj = (stop if j == e else max(stop, o[j] + sp[j])), j
                break
        if xp is None:
            xj = x_last + 1
            xp = o[xj] + (sp[xj] if d < 0 else 0.0)
        R.append(((xp - px) * d + R7.swap_cost(sym, info, d, t[e], t[xj], px)) / dist)
        T.append(t[e])
        i = xj
    return np.array(R), np.array(T, dtype="datetime64[ns]")


def run_ml(Cs, L):
    from sklearn.ensemble import HistGradientBoostingClassifier
    feats = None
    allF = []
    for sym, (D, info) in Cs.items():
        F = D["F"].copy()
        F["sym"] = sym
        F["row"] = np.arange(len(F))
        allF.append(F)
    X = pd.concat(allF)
    feats = [c for c in X.columns if c not in ("y", "sym", "row")]
    X["p"] = np.nan
    for yr in range(2019, 2027):
        start, end = pd.Timestamp(f"{yr}-01-01"), pd.Timestamp(f"{yr + 1}-01-01")
        tr = (X.index >= "2017-01-01") & (X.index < start - pd.Timedelta(days=2)) & X.y.notna()
        te = (X.index >= start) & (X.index < end)
        if not te.any():
            continue
        m = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=200,
                                           l2_regularization=1.0, random_state=0)
        m.fit(X.loc[tr, feats], X.loc[tr, "y"].astype(int))
        X.loc[te, "p"] = m.predict_proba(X.loc[te, feats])[:, 1]
    res = {}
    for thr in (0.55, 0.60):
        res[f"p{thr}"] = {}
        for sym, (D, info) in Cs.items():
            p = X[X.sym == sym].sort_values("row").p.to_numpy()
            res[f"p{thr}"][sym] = ml_trades(sym, D, info, p, thr)
    rows, store = [], {}
    for cfg, per in res.items():
        parts = [(s, *per[s]) for s in MARKETS]
        pooled = ("POOLED", np.concatenate([q[1] for q in parts]), np.concatenate([q[2] for q in parts]))
        for name, R, T in parts + [pooled]:
            o = np.argsort(T, kind="stable")
            R, T = R[o], T[o]
            store[(cfg, name)] = (R, T)
            mb = (T >= np.datetime64("2019-01-01")) & (T < np.datetime64("2023-01-01"))
            b = SS.stats(R[mb], T[mb])
            a, z = SS.PERIODS["check"]
            mc = (T >= np.datetime64(a)) & (T < np.datetime64(z))
            c = SS.stats(R[mc], T[mc])
            g1 = b.get("n", 0) >= 250 and b["avg"] >= 0.05 and b["td"] >= 3 and b["yrs_pos"] >= 3
            g2 = g1 and c.get("n", 0) >= 20 and c["avg"] >= 0.03 and c["td"] >= 1.5
            rows.append({"config": cfg, "market": name, "b_n": b.get("n", 0), "b_avg": b.get("avg"), "b_t": b.get("td"),
                         "b_yrs": b.get("yrs_pos"), "c_n": c.get("n", 0), "c_avg": c.get("avg"), "c_t": c.get("td"),
                         "G1": g1, "G2": g2})
    df = pd.DataFrame(rows)
    L.append(f"C. ML ON 4-HOUR BARS (walk-forward; BUILD = 2019-22 predictions): {len(df)} tests, BUILD gate {int(df.G1.sum())}, "
             f"BUILD + CHECK {int(df.G2.sum())}")
    L.append(df.round(3).to_string(index=False))
    for _, r in df[df.G2].iterrows():
        R, T = store[(r.config, r.market)]
        a, z = SS.PERIODS["exam"]
        m = (T >= np.datetime64(a)) & (T < np.datetime64(z))
        e = SS.stats(R[m], T[m])
        ok = e.get("n", 0) >= 20 and e["avg"] > 0.03 and e["td"] >= 2 and e["mo_pos"] >= 0.5
        L.append(f"  EXAM {r.config} {r.market}: n {e.get('n', 0)} avg {e.get('avg', np.nan):+.3f} t {e.get('td', np.nan):.2f} -> {'PASS' if ok else 'fail'}")
    L.append("")


# ------------------------------------------------------------------ main
def run(task):
    kind, arg = task
    return {"A": task_ens, "B": task_ratio, "C": task_feats}[kind](arg)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tasks = [("A", s) for s in ("GOLD", "BTCUSD", "ETHUSD")] + [("B", None)] + [("C", s) for s in MARKETS]
    with Pool(4) as pool:
        out = pool.map(run, tasks)
    pd.set_option("display.width", 220)
    L = ["ROUND 9 (plan results/ROUND9_PLAN.md) - XM spreads + swaps, R after costs; 1R = $33",
         f"Run {time.strftime('%Y-%m-%d %H:%M')}", ""]
    report_A({o[1]: o[2] for o in out if o[0] == "A"}, L)
    B = next(o[2] for o in out if o[0] == "B")
    L.append("B. GOLD / SILVER RATIO (gate: 2017-22 n>=30, avg>=+0.10R, per-trade t>=3; 2023-24 avg>0; exam avg>0, t>=1.5)")
    for cfg, (R, T) in B.items():
        st = {}
        for p, (a, z) in SS.PERIODS.items():
            m = (T >= np.datetime64(a)) & (T < np.datetime64(z))
            r = R[m]
            st[p] = (len(r), r.mean() if len(r) else np.nan, r.mean() / (r.std() / np.sqrt(len(r))) if len(r) > 2 and r.std() > 0 else np.nan)
        g = st["build"][0] >= 30 and st["build"][1] >= 0.10 and st["build"][2] >= 3 and st["check"][1] > 0
        ex = f" | 2025-26 n {st['exam'][0]} avg {st['exam'][1]:+.3f} t {st['exam'][2]:.2f}" if g else ""
        L.append(f"  {cfg:9} 2017-22 n {st['build'][0]:3d} avg {st['build'][1]:+.3f} t {st['build'][2]:5.2f} | 2023-24 n {st['check'][0]:3d} "
                 f"avg {st['check'][1]:+.3f}{ex} -> {'to exam' if g else 'fail'}")
    L.append("")
    Cs = {o[1]: (o[2], o[3]) for o in out if o[0] == "C"}
    run_ml(Cs, L)
    L.insert(1, f"Run time {time.time() - t0:.0f}s")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
