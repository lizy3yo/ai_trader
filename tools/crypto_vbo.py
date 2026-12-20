"""Crypto volatility breakout on a 24-hour server day (plan: results/CRYPTO_VBO_PLAN.md, written before any result).

  python tools/crypto_vbo.py   -> results/daytrade/crypto_vbo.txt + crypto_vbo_trades.pkl
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.vbo_multi as V                        # noqa: E402
from tools.scalp_search import PERIODS, stats      # noqa: E402

CORE = ("BTCUSD", "ETHUSD")
GRID = [(k, side) for k in (0.3, 0.5, 0.7) for side in ("both", "long")]


def load(sym):
    key = f"{sym}@server"
    V.SESS[key] = ("Europe/Athens", "00:15", "23:45")
    days, unit, prev, econ = V.load(key)
    allp = np.concatenate([x["sp"] / x["c"] for x in days if x["date"] >= pd.Timestamp("2025-01-01")])
    now_pct = float(np.median(allp)) if len(allp) else np.nan
    rng_pct = float(np.median([(x["h"].max() - x["l"].min()) / x["o"][0] for x in days if x["date"] >= pd.Timestamp("2025-01-01")] or [np.nan]))
    return days, unit, prev, now_pct, rng_pct


def run(days, unit, prev, k, side="both", spread_x=1.0, bot_fill=False, now_pct=None):
    out = []
    for n, x in enumerate(days):
        if not (np.isfinite(unit[n]) and np.isfinite(prev[n])) or unit[n] <= 0:
            continue
        sp = (x["c"] * now_pct if now_pct is not None else x["sp"]) * spread_x
        o0 = x["o"][0]
        bl, sl = o0 + k * prev[n], o0 - k * prev[n]
        hl = np.flatnonzero(x["h"] + sp >= bl)
        hs = np.flatnonzero(x["l"] <= sl)
        jl = hl[0] if len(hl) else 10 ** 9
        js = hs[0] if len(hs) else 10 ** 9
        if jl == js:
            continue
        d, j = (1, jl) if jl < js else (-1, js)
        if side == "long" and d < 0:
            continue
        if bot_fill:
            j += 1
            if j >= len(x["o"]):
                continue
            px = x["o"][j] + (sp[j] if d > 0 else 0.0)
        else:
            px = max(bl, x["o"][j] + sp[j]) if d > 0 else min(sl, x["o"][j])
        stop = max(px - 2 * unit[n], o0) if d > 0 else min(px + 2 * unit[n], o0 + sp[j])
        dist = abs(px - stop)
        if dist <= 0:
            continue
        pnl = None
        for i in range(j + 1, len(x["o"])):
            if d > 0 and x["l"][i] <= stop:
                pnl = min(stop, x["o"][i]) - px
                break
            if d < 0 and x["h"][i] + sp[i] >= stop:
                pnl = px - max(stop, x["o"][i] + sp[i])
                break
        if pnl is None:
            pnl = (x["c"][-1] + (sp[-1] if d < 0 else 0.0) - px) * d
        out.append((x["date"], d, pnl / dist))
    t = pd.DataFrame(out, columns=["date", "dir", "m"])
    return t[t.date >= "2017-01-01"].reset_index(drop=True)


def cut(t, p):
    a, b = PERIODS[p]
    return t[(t.date >= a) & (t.date < b)]


def st(t):
    return stats(t.m.to_numpy(float), t.date.to_numpy()) if len(t) else {"n": 0}


def fmt(s):
    if s.get("n", 0) < 20:
        return f"n {s.get('n', 0)}"
    return f"n {s['n']} avg {s['avg']:+.3f} t {s['td']:+.1f} yrs {s['yrs_pos']}/{s['yrs']} months up {100 * s['mo_pos']:.0f}%"


def main():
    L = []
    data = {}
    for sym in CORE:
        data[sym] = load(sym)
        _, _, _, now_pct, rng_pct = data[sym]
        L.append(f"{sym}: 2025-26 median spread {100 * now_pct:.3f}% of price, median day range {100 * rng_pct:.2f}%")
    # choice on BUILD, pooled BTC + ETH, today's spread
    best, bt = None, -99
    for k, side in GRID:
        pool = pd.concat([cut(run(*data[s][:3], k, side, now_pct=data[s][3]), "build") for s in CORE])
        rec = pd.concat([cut(run(*data[s][:3], k, side), "build") for s in CORE])
        s, r = st(pool), st(rec)
        L.append(f"BUILD k {k} {side}: today's spread {fmt(s)} | recorded old spread avg {r.get('avg', np.nan):+.3f} t {r.get('td', np.nan):+.1f}")
        if s.get("td", -99) > bt:
            best, bt = (k, side), s["td"]
    k, side = best
    L.append(f"CHOSEN k {k} {side}")
    build = pd.concat([cut(run(*data[s][:3], k, side, now_pct=data[s][3]), "build") for s in CORE])
    sb = st(build)
    g1 = sb.get("td", 0) >= 3 and sb.get("yrs_pos", 0) >= 4
    rec = {s: run(*data[s][:3], k, side) for s in CORE}
    allrec = pd.concat(rec.values())
    sc, se = st(cut(allrec, "check")), st(cut(allrec, "exam"))
    g2 = sc.get("avg", -1) > 0 and se.get("avg", -1) > 0 and se.get("td", 0) >= 1.5
    nf = pd.concat([run(*data[s][:3], k, side, bot_fill=True) for s in CORE])
    ds = pd.concat([run(*data[s][:3], k, side, spread_x=2.0) for s in CORE])
    nf2326, ds2326 = cut(nf, "check").m.tolist() + cut(nf, "exam").m.tolist(), cut(ds, "check").m.tolist() + cut(ds, "exam").m.tolist()
    g3 = nf.m.mean() > 0 and ds.m.mean() > 0
    L.append(f"G1 BUILD (today's spread) {fmt(sb)} -> {'pass' if g1 else 'FAIL'}")
    for s in CORE:
        L.append(f"   {s}: check {fmt(st(cut(rec[s], 'check')))} | exam {fmt(st(cut(rec[s], 'exam')))}")
    L.append(f"G2 CHECK {fmt(sc)} | EXAM {fmt(se)} -> {'pass' if g2 else 'FAIL'}")
    L.append(f"G3 next-minute fill 2017-26 {nf.m.mean():+.3f} (2023-26 {np.mean(nf2326):+.3f}) | double spread {ds.m.mean():+.3f} "
             f"(2023-26 {np.mean(ds2326):+.3f}) -> {'pass' if g3 else 'FAIL'}")
    # altcoins: 2023-26 only, recorded spread
    alts, al = [], []
    for f in sorted((ROOT / "data/m1").glob("*usd_m1.csv")):
        sym = f.stem.split("_")[0].upper()
        if sym in CORE or not (ROOT / f"data/{sym.lower()}_econ.json").exists() or len(sym) < 6 or sym[:3] in ("AUD", "NZD", "EUR", "GBP"):
            continue
        try:
            dd = load(sym)
        except Exception as e:                       # noqa: BLE001
            al.append(f"   {sym}: load failed ({e})")
            continue
        if not np.isfinite(dd[3]) or dd[3] >= 0.10 * dd[4]:
            al.append(f"   {sym}: skipped, spread {100 * dd[3]:.3f}% vs day range {100 * dd[4]:.2f}%")
            continue
        t = run(*dd[:3], k, side)
        t = t[t.date >= "2023-01-01"]
        alts.append(t.assign(sym=sym))
        al.append(f"   {sym}: spread {100 * dd[3]:.3f}% range {100 * dd[4]:.2f}% | 2023-26 {fmt(st(t))}")
    if alts:
        A = pd.concat(alts)
        sa = st(A)
        g4 = sa.get("avg", -1) > 0 and sa.get("td", 0) >= 2
        L.append(f"G4 altcoins pooled 2023-26 ({len(alts)} coins): {fmt(sa)} | per day {sa.get('per_day', 0):.2f} trades -> {'pass' if g4 else 'FAIL'}")
        L += al
    else:
        L.append("G4 altcoins: no altcoin 1-minute data")
        L += al
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/daytrade/crypto_vbo.txt").write_text(txt, encoding="utf-8")
    pickle.dump({"choice": best, "core": rec, "alts": alts}, open(ROOT / "results/daytrade/crypto_vbo_trades.pkl", "wb"))


if __name__ == "__main__":
    main()
