"""Round 25: crypto volume ignition (BTC / ETH 4-hour), judged alone and added to the live Keltner bots.

Plan (written before any result): results/ROUND25_PLAN.md
    python tools/round25.py   ->  results/round25/results.txt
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
import round22 as R22  # noqa: E402

OUT = ROOT / "results/round25"
DOLLARS = 33.0
PER = R20.PER


def prep(sym):
    d = R20.load_h4(sym)
    o, h, l, c, sp, v = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp", "tick_volume"))
    mid = pd.Series(c).ewm(span=24, adjust=False).mean().to_numpy()
    atr = R22.wilder_atr(h, l, c, 24)
    vavg = pd.Series(v).rolling(50).mean().shift(1).to_numpy()
    rng = h - l
    top = np.where(rng > 0, (c - l) / np.where(rng > 0, rng, 1), 0)
    s1 = (v > 2 * vavg) & (c > o) & (top >= 0.75) & (rng > atr) & (c > mid)
    s2 = (v > 3 * vavg) & (c > o) & (c > mid)
    s1[:100] = s2[:100] = False
    return dict(sym=sym, o=o, h=h, l=l, c=c, sp=sp, mid=mid, atr=atr, t=d.time.to_numpy(), ny=d.ny.to_numpy(),
                info=R7.swap_info(sym), A1=s1, A2=s2, above=c > mid)


def trade(P, i):
    o, l, c, sp, mid, atr, ny = (P[k] for k in ("o", "l", "c", "sp", "mid", "atr", "ny"))
    n = len(c)
    e = i + 1
    px, dist = o[e] + sp[e], 3 * atr[i]
    stop = px - dist
    j = e
    while True:
        if l[j] <= stop:
            xp, xj = (stop if j == e else min(stop, o[j])), j
            break
        if j + 1 >= n:
            xp, xj = c[j], j
            break
        if c[j] < mid[j]:
            xp, xj = o[j + 1], j + 1
            break
        j += 1
    pnl = xp - px + R7.swap_cost(P["sym"], P["info"], 1, ny[e], ny[xj], px)
    return (P["t"][xj], pnl / dist, P["sym"]), xj


def sim(P, key):
    sig, rows, i, n = P[key], [], 100, len(P["c"])
    while i < n - 2:
        if not sig[i]:
            i += 1
            continue
        r, xj = trade(P, i)
        rows.append(r)
        i = xj
    return rows


def random_avg(P, cnt, a, b, rng):
    t = P["t"]
    ok = np.flatnonzero(P["above"] & (t >= np.datetime64(a)) & (t < np.datetime64(b)) & (np.arange(len(t)) < len(t) - 2)
                        & (np.arange(len(t)) >= 100))
    return [trade(P, int(k))[0][1] for k in rng.choice(ok, size=cnt, replace=False)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    P = {s: prep(s) for s in R20.BOTS}
    kel = [(x, r, s) for s in R20.BOTS for (x, r, k) in R20.simulate(s, "none")]
    L = ["ROUND 25 - crypto volume ignition (plan: results/ROUND25_PLAN.md)", f"$ = R x ${DOLLARS:.0f}. XM costs + swaps.", ""]
    passes = []
    rng = np.random.default_rng(25)
    for key, nm in (("A1", "A1 volume > 2x, strong close, wide bar"), ("A2", "A2 volume > 3x, up bar")):
        rows = sim(P["BTCUSD"], key) + sim(P["ETHUSD"], key)
        L.append(f"  {nm}")
        ok_all = True
        for per, (a, b) in PER.items():
            if per == "EXAM" and not ok_all:
                L.append("    EXAM : not shown (failed BUILD / CHECK)")
                break
            r = R22.in_per(rows, a, b)
            R = np.array([x[1] for x in r])
            avg = R.mean() if len(R) else 0.0
            mt = R22.month_t(r, a, b)
            coins = {s: np.mean([x[1] for x in r if x[2] == s]) if any(x[2] == s for x in r) else np.nan for s in P}
            m_alone, s_alone, d_alone = R9.monthly([x[0] for x in r], R * DOLLARS, a, b)
            m0, s0, d0 = R9.monthly([x[0] for x in kel], [x[1] * DOLLARS for x in kel], a, b)
            both = kel + rows
            mc, sc, dc = R9.monthly([x[0] for x in both], [x[1] * DOLLARS for x in both], a, b)
            scaled = mc * d0 / dc if dc < 0 else mc
            # overlap: share of this rule's trades whose exit falls inside a Keltner trade window is not tracked; use monthly corr
            ma = pd.Series(R * DOLLARS, index=pd.DatetimeIndex([x[0] for x in r])).groupby(lambda z: z.to_period("M")).sum()
            mk = pd.Series([x[1] * DOLLARS for x in kel], index=pd.DatetimeIndex([x[0] for x in kel])).groupby(
                lambda z: z.to_period("M")).sum()
            j = ma.index.union(mk.index)
            corr = ma.reindex(j, fill_value=0).corr(mk.reindex(j, fill_value=0))
            extra = ""
            if per == "BUILD":
                draws = []
                for _ in range(200):
                    vals = []
                    for s in P:
                        cnt = sum(1 for x in r if x[2] == s)
                        vals += random_avg(P[s], cnt, a, b, rng) if cnt else []
                    draws.append(np.mean(vals))
                draws = np.array(draws)
                beat = float(np.mean(avg > draws))
                extra = f" | random avg {draws.mean():+.2f}R, beats {beat:.0%}"
                ok = (len(R) >= 60 and avg >= 0.20 and mt >= 2.0 and all(v > 0 for v in coins.values()) and beat >= 0.95
                      and scaled > m0)
            elif per == "CHECK":
                ok = avg > 0 and scaled > m0
            else:
                ok = avg > 0 and scaled > m0
            ok_all = ok_all and ok
            L.append(f"    {per:5}: {len(R):3d} trades avg {avg:+.2f}R monthly t {mt:+.2f} alone ${m_alone:6.1f}/mo drop "
                     f"${d_alone:5.0f} Sharpe {s_alone:.2f} [" + " ".join(f"{s} {v:+.2f}R" for s, v in coins.items())
                     + f"]{extra}")
            L.append(f"           with Keltner bots: ${scaled:6.1f}/mo at their drop vs ${m0:6.1f} alone (raw ${mc:6.1f}, "
                     f"drop ${dc:5.0f}); monthly corr with Keltner {corr:+.2f} -> {'ok' if ok else 'x'}")
        L.append(f"    -> {'PASS' if ok_all else 'fail'}")
        if ok_all:
            passes.append(nm)
    L.append("")
    L.append(f"PASSES: {len(passes)} -> {', '.join(passes) if passes else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
