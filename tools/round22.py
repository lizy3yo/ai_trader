"""Round 22: the proven long trend breakouts mirrored to the short side (crypto Keltner breakdown, gold 360-bar breakdown).

Plan (written before any result): results/ROUND22_PLAN.md
    python tools/round22.py   ->  results/round22/results.txt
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
import round20 as R20  # noqa: E402
import round21 as R21  # noqa: E402

OUT = ROOT / "results/round22"
DOLLARS = 33.0
PER = R20.PER


def wilder_atr(h, l, c, n):
    pc = pd.Series(c).shift(1)
    tr = pd.concat([pd.Series(h) - pd.Series(l), (pd.Series(h) - pc).abs(), (pd.Series(l) - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def bear_yesterday(times, closes):
    """True when the previous calendar day's last close is below its 200-day simple average."""
    s = pd.Series(closes, index=pd.DatetimeIndex(times))
    day = s.groupby(s.index.normalize()).last()
    bear = (day < day.rolling(200).mean()).shift(1)
    return pd.Series(pd.DatetimeIndex(times).normalize()).map(bear).astype("boolean").fillna(False).astype(bool).to_numpy()


def crypto_short(sym, variant):
    d = R20.load_h4(sym)
    info = R7.swap_info(sym)
    o, h, l, c, sp = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))
    t, ny = d.time.to_numpy(), d.ny.to_numpy()
    mid = pd.Series(c).ewm(span=24, adjust=False).mean().to_numpy()
    atr = wilder_atr(h, l, c, 24)
    dn = mid - 2 * atr
    cross = np.r_[False, (c[1:] < dn[1:]) & (c[:-1] >= dn[:-1])]
    cross[:100] = False
    ok = np.ones(len(c), bool)
    if variant == "A2":
        ok = bear_yesterday(t, c)
    elif variant == "A3":
        ok = c < pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy()
    rows, i, n = [], 0, len(c)
    while i < n - 2:
        if not (cross[i] and ok[i]):
            i += 1
            continue
        e, a0 = i + 1, atr[i]
        px = o[e]
        stop = px + 3 * a0
        j = e
        while True:
            if h[j] + sp[j] >= stop:
                xp, xj = (stop if j == e else max(stop, o[j] + sp[j])), j
                break
            if j + 1 >= n:
                xp, xj = c[j] + sp[j], j
                break
            if c[j] > mid[j]:
                xp, xj = o[j + 1] + sp[j + 1], j + 1
                break
            j += 1
        pnl = px - xp + R7.swap_cost(sym, info, -1, ny[e], ny[xj], px)
        rows.append((t[xj], pnl / (3 * a0), sym))
        i = xj
    return rows


def gold_short(G, variant):
    o, h, l, c, sp = (G[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))
    t = G.index.to_numpy()
    info = R7.swap_info("GOLD")
    prev_c = np.r_[np.nan, c[:-1]]
    ll = pd.Series(l).rolling(360).min().shift(1).to_numpy()
    prev_ll = np.r_[np.nan, ll[:-1]]
    e400 = pd.Series(c).ewm(span=400, adjust=False).mean().to_numpy()
    atr = wilder_atr(h, l, c, 14)
    sig = (prev_c >= prev_ll) & (c < ll) & (c < e400)
    sig[:2000] = False
    if variant == "B2":
        sig &= bear_yesterday(t, c)
    rows, i, n = [], 0, len(c)
    while i < n - 2:
        if not sig[i]:
            i += 1
            continue
        e, a0 = i + 1, atr[i]
        px = o[e]
        stop, tp = px + 3 * a0, px - 5 * a0
        j = e
        while True:
            if h[j] + sp[j] >= stop:
                xp, xj = (stop if j == e else max(stop, o[j] + sp[j])), j
                break
            if l[j] + sp[j] <= tp:
                xp, xj = (tp if j == e else min(tp, o[j] + sp[j])), j
                break
            if j + 1 >= n:
                xp, xj = c[j] + sp[j], j
                break
            j += 1
        pnl = px - xp + R7.swap_cost("GOLD", info, -1, t[e], t[xj], px)
        rows.append((t[xj], pnl / (3 * a0), "GOLD"))
        i = xj + 3
    return rows


def in_per(rows, a, b):
    return [r for r in rows if np.datetime64(a) <= r[0] < np.datetime64(b)]


def month_t(rows, a, b):
    s = pd.Series([r * DOLLARS for _, r, *_ in rows], index=pd.DatetimeIndex([x for x, *_ in rows]), dtype=float)
    idx = pd.period_range(pd.Timestamp(a).to_period("M"), min(pd.Timestamp(b) - pd.Timedelta(days=1),
                          pd.Timestamp("2026-11-30")).to_period("M"), freq="M")
    m = s.groupby(s.index.to_period("M")).sum().reindex(idx, fill_value=0.0) if len(s) else pd.Series(0.0, index=idx)
    return m.mean() / m.std() * np.sqrt(len(m)) if m.std() > 0 else 0.0


def judge(L, name, rows, longs, markets):
    L.append(f"  {name}")
    ok_all = True
    for per, (a, b) in PER.items():
        if per == "EXAM" and not ok_all:
            L.append("    EXAM : not shown (failed BUILD / CHECK)")
            break
        r = in_per(rows, a, b)
        R = np.array([x[1] for x in r]) if r else np.array([])
        avg = R.mean() if len(R) else 0.0
        mt = month_t(r, a, b)
        m0, s0, d0 = R9.monthly([x for x, *_ in longs], [x[1] * DOLLARS for x in longs], a, b)
        both = longs + rows
        mc, sc, dc = R9.monthly([x for x, *_ in both], [x[1] * DOLLARS for x in both], a, b)
        scaled = mc * d0 / dc if dc < 0 else mc
        per_mkt = {mk: np.mean([x[1] for x in r if x[2] == mk]) if any(x[2] == mk for x in r) else np.nan for mk in markets}
        yrs = pd.Series(R * DOLLARS, index=pd.DatetimeIndex([x[0] for x in r]).year if r else []).groupby(level=0).sum()
        if per == "BUILD":
            ok = len(R) >= 40 and avg >= 0.20 and mt >= 2.0 and all(v > 0 for v in per_mkt.values()) and scaled > m0
        elif per == "CHECK":
            ok = avg >= -0.10 and scaled > m0
        else:
            ok = avg > 0 and scaled > m0
        ok_all = ok_all and ok
        L.append(f"    {per:5}: {len(R):3d} trades avg {avg:+.2f}R (${avg * DOLLARS:+.1f}) monthly t {mt:+.2f} | "
                 + " ".join(f"{mk} {v:+.2f}R" for mk, v in per_mkt.items())
                 + f" | longs ${m0:6.1f}/mo drop ${d0:5.0f} Sharpe {s0:.2f} -> with shorts at equal drop ${scaled:6.1f}/mo "
                 f"(raw ${mc:6.1f}, drop ${dc:5.0f}, Sharpe {sc:.2f}) -> {'ok' if ok else 'x'}")
        L.append("           $ by year: " + ", ".join(f"{y} {v:+.0f}" for y, v in yrs.items()))
    L.append(f"    -> {'PASS' if ok_all else 'fail'}")
    return ok_all


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["ROUND 22 - long trend breakouts mirrored to the short side (plan: results/ROUND22_PLAN.md)",
         f"$ = R x ${DOLLARS:.0f} per trade. XM spread floor, shorts sell the bid / buy the ask, XM short swaps.", ""]
    passes = []
    longs_c = [(x, r, s) for s in R20.BOTS for (x, r, k) in R20.simulate(s, "none")]
    L.append("A. CRYPTO KELTNER BREAKDOWN (BTCUSD + ETHUSD 4h)")
    for v, nm in (("A1", "A1 no filter"), ("A2", "A2 daily close < 200-day average"), ("A3", "A3 4h close < EMA200")):
        rows = crypto_short("BTCUSD", v) + crypto_short("ETHUSD", v)
        if judge(L, nm, rows, longs_c, ("BTCUSD", "ETHUSD")):
            passes.append(nm)
    L.append("")
    G = R9.load_h1("GOLD")
    longs_g = [(x, r, "GOLD") for (x, r, k) in R21.gold_sim(G, False)]
    L.append("B. GOLD 360-BAR BREAKDOWN (GOLD 1h)")
    for v, nm in (("B1", "B1 no filter"), ("B2", "B2 daily close < 200-day average")):
        if judge(L, nm, gold_short(G, v), longs_g, ("GOLD",)):
            passes.append(nm)
    L.append("")
    L.append(f"PASSES: {len(passes)} -> {', '.join(passes) if passes else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
