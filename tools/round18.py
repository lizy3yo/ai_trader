"""Round 18: funding / DVOL exits on the crypto Keltner bots; trade management on the gold trend bot.

Plan (written before any result): results/ROUND18_PLAN.md
    python tools/round18.py   ->  results/round18/results.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round7 as R7  # noqa: E402
import round9 as R9  # noqa: E402
import round12 as R12  # noqa: E402

OUT = ROOT / "results/round18"
DOLLARS = 33.0
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}


def server_to(ts, tz):
    return (pd.DatetimeIndex(ts).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert(tz)
            .tz_localize(None))


# ------------------------------------------------------------------ A. crypto exits
def replay_crypto(sym, fst, dst, stem, conds):
    F, V = R12.funding_daily(fst), R12.dvol_daily(dst)
    info = R7.swap_info(sym)
    h4 = pd.read_csv(ROOT / f"data/{sym.lower()}_h4.csv", parse_dates=["time"])
    h4 = h4[h4.time >= "2019-06-01"].reset_index(drop=True)
    bt = h4.time.to_numpy()
    bo = h4.open.to_numpy(float)
    b_utc = server_to(h4.time, "UTC").to_numpy()
    T = pd.read_csv(ROOT / f"data/backtests/{stem}.csv", parse_dates=["open_time", "close_time"])
    T = T[(T["mode"] == "backtest") & (T.risk_amount > 0) & (T.open_time >= "2019-12-01")]
    rows = []
    for _, tr in T.iterrows():
        dist = tr.open_price - tr.sl
        if not dist > 0:
            continue
        o_ny, c_ny = server_to([tr.open_time, tr.close_time], "America/New_York")

        def r_of(px, t_ny):
            return (px - tr.open_price + R7.swap_cost(sym, info, 1, o_ny, t_ny, tr.open_price)) / dist
        base = r_of(tr.close_price, c_ny)
        out = {"base": base}
        k0 = int(np.searchsorted(bt, np.datetime64(tr.open_time)))
        k1 = int(np.searchsorted(bt, np.datetime64(tr.close_time)))
        for name, kind, thr in conds:
            res = base
            for k in range(k0, max(k0, k1 - 1)):
                when = b_utc[k] + np.timedelta64(4, "h")          # this bar's close
                v = R12.latest(F, "rank", when, 8) if kind == "funding" else R12.latest(V, "z", when, 11)
                if np.isfinite(v) and v >= thr:
                    t_ny = server_to([bt[k + 1]], "America/New_York")[0]
                    res = r_of(bo[k + 1], t_ny)
                    break
            out[name] = res
        open_utc = server_to([tr.open_time], "UTC")[0]
        rows.append({"close_time": server_to([tr.close_time], "UTC")[0], "open_utc": open_utc, **out})
    return pd.DataFrame(rows)


def compare(L, df, cols, per_map, label):
    passes = []
    for c in cols:
        L.append(f"  {c}")
        ok_all = True
        for per, (a, b) in per_map.items():
            if per == "EXAM" and not ok_all:
                L.append("    EXAM : not shown (failed BUILD or CHECK)")
                break
            d = df[(df.close_time >= a) & (df.close_time < b)]
            bm, bs, bdd = R9.monthly(d.close_time, d["base"] * DOLLARS, a, b)
            vm, vs, vdd = R9.monthly(d.close_time, d[c] * DOLLARS, a, b)
            scaled = vm * (bdd / vdd) if vdd < 0 else np.nan
            ok = vm > bm if per == "EXAM" else (d[c].mean() > d["base"].mean() and scaled > bm)
            ok_all = ok_all and ok
            L.append(f"    {per:5}: {label} n {len(d):3d} avg {d['base'].mean():+.2f}R ${bm:6.1f}/mo drop ${bdd:6.0f} | variant "
                     f"avg {d[c].mean():+.2f}R ${vm:6.1f}/mo drop ${vdd:6.0f} (at the same drop ${scaled:6.1f}/mo) "
                     f"-> {'better' if ok else 'not better'}")
        if ok_all:
            passes.append(c)
    return passes


def run_A(L):
    conds = [("A1 exit if funding rank >= 0.95", "funding", 0.95), ("A2 exit if funding rank >= 0.90", "funding", 0.90),
             ("A3 exit if DVOL z >= 2.0", "dvol", 2.0)]
    parts = [replay_crypto(sym, f, d, s, conds) for sym, (f, d, s) in R12.COINS.items()]
    df = pd.concat(parts).sort_values("close_time")
    L.append("A. FUNDING / DVOL EXITS ON THE CRYPTO KELTNER BOTS (BTC + ETH, $33 a trade)")
    p = compare(L, df, [c[0] for c in conds[:2]], R12.A_PER, "bots")
    p += compare(L, df, [conds[2][0]], R12.C_PER, "bots")
    L.append("")
    return p


# ------------------------------------------------------------------ B. gold trade management
def gold_sim(G, variant):
    o, h, l, c, sp = (G[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))
    t = G.index.to_numpy()
    info = R7.swap_info("GOLD")
    prev_c = np.r_[np.nan, c[:-1]]
    hh = pd.Series(h).rolling(360).max().shift(1).to_numpy()
    prev_hh = np.r_[np.nan, hh[:-1]]
    e400 = pd.Series(c).ewm(span=400, adjust=False).mean().to_numpy()
    e100 = pd.Series(c).ewm(span=100, adjust=False).mean().to_numpy()
    pcs = pd.Series(c).shift(1)
    tr = pd.concat([pd.Series(h) - pd.Series(l), (pd.Series(h) - pcs).abs(), (pd.Series(l) - pcs).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    sig = (prev_c <= prev_hh) & (c > hh) & (c > e400)
    sig[:2000] = False
    rows = []
    i, n = 0, len(c)
    while i < n - 2:
        if not sig[i]:
            i += 1
            continue
        e = i + 1
        a = atr[i]
        px = o[e] + sp[e]
        dist = 3 * a
        stop = px - dist
        tp = None if variant == "B1" else px + (8 if variant == "B2" else 5) * a
        hi = h[e]
        xp, xj = None, None
        j = e
        while j < n:
            if l[j] <= stop:
                xp, xj = (stop if j == e else min(stop, o[j])), j
                break
            if tp is not None and h[j] >= tp:
                xp, xj = (tp if j == e else max(tp, o[j])), j
                break
            if j + 1 >= n:
                xp, xj = c[j], j
                break
            hi = max(hi, h[j])
            if variant == "B1":
                stop = max(stop, hi - 3 * atr[j])
            if variant == "B3" and hi >= px + 2 * a:
                stop = max(stop, px)
            if variant == "B4" and j + 1 - e >= 120:
                xp, xj = o[j + 1], j + 1
                break
            if variant == "B5" and c[j] < e100[j]:
                xp, xj = o[j + 1], j + 1
                break
            j += 1
        pnl = xp - px + R7.swap_cost("GOLD", info, 1, t[e], t[xj], px)
        rows.append((t[e], t[xj], pnl / dist))
        i = xj + 3
    return rows


def run_B(L):
    G = R9.load_h1("GOLD")
    G = G[G.index >= "2015-06-01"]
    res = {v: gold_sim(G, v) for v in ("B0", "B1", "B2", "B3", "B4", "B5")}
    names = {"B1": "B1 chandelier 3 ATR, no target", "B2": "B2 target 8 ATR", "B3": "B3 break-even after +2 ATR",
             "B4": "B4 time exit 120 bars", "B5": "B5 exit on close < EMA100"}
    L.append("B. GOLD TREND BOT TRADE MANAGEMENT (re-simulated, $33 a trade)")
    bot = R9.bot_trades("config")
    for per, (a, b) in PER.items():
        r0 = [r for (e, x, r) in res["B0"] if np.datetime64(a) <= x < np.datetime64(b)]
        bm, bs, bdd = R9.monthly(*bot, a, b)
        m0, s0, d0 = R9.monthly([x for (e, x, r) in res["B0"]], [r * DOLLARS for (e, x, r) in res["B0"]], a, b)
        L.append(f"  sanity {per}: B0 n {len(r0)} avg {np.mean(r0):+.2f}R ${m0:5.1f}/mo | bot backtest ${bm:5.1f}/mo")
    passes = []
    for v, nm in names.items():
        L.append(f"  {nm}")
        ok_all = True
        for per, (a, b) in PER.items():
            if per == "EXAM" and not ok_all:
                L.append("    EXAM : not shown (failed BUILD or CHECK)")
                break
            m0, s0, d0 = R9.monthly([x for (e, x, r) in res["B0"]], [r * DOLLARS for (e, x, r) in res["B0"]], a, b)
            mv, sv, dv = R9.monthly([x for (e, x, r) in res[v]], [r * DOLLARS for (e, x, r) in res[v]], a, b)
            scaled = mv * (d0 / dv) if dv < 0 else np.nan
            ok = mv > m0 if per == "EXAM" else (scaled > m0 and sv > s0)
            ok_all = ok_all and ok
            nv = sum(1 for (e, x, r) in res[v] if np.datetime64(a) <= x < np.datetime64(b))
            L.append(f"    {per:5}: B0 ${m0:6.1f}/mo Sharpe {s0:4.2f} drop ${d0:6.0f} | variant n {nv:3d} ${mv:6.1f}/mo Sharpe "
                     f"{sv:4.2f} drop ${dv:6.0f} (at B0's drop ${scaled:6.1f}/mo) -> {'better' if ok else 'not better'}")
        if ok_all:
            passes.append(nm)
    L.append("")
    return passes


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["ROUND 18 - new-data exits on the crypto bots, gold bot trade management (plan: results/ROUND18_PLAN.md)",
         f"$ = R x ${DOLLARS:.0f}.", ""]
    p = run_A(L) + run_B(L)
    L.append(f"PASSES: {len(p)} -> {', '.join(p) if p else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
