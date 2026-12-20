"""Round 21 post-hoc robustness checks of crypto Keltner pyramiding (not part of any verdict).

    python tools/round21_check.py   ->  results/round21/check.txt
- neighbouring add-on triggers (+1.5 / +2 / +2.5 / +3 ATR), each coin alone
- control: the add-on at a RANDOM bar of the trade (no profit condition), 200 draws
- worst drawdown in dollars and as a share of $1,650 at $33 a unit, and the unit size that keeps the base's drawdown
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

OUT = ROOT / "results/round21"
DOLLARS = 33.0
PER = R20.PER


def prep(sym):
    d = R20.load_h4(sym)
    o, h, l, c, sp = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))
    mid = pd.Series(c).ewm(span=24, adjust=False).mean().to_numpy()
    pc = pd.Series(c).shift(1)
    tr = pd.concat([pd.Series(h) - pd.Series(l), (pd.Series(h) - pc).abs(), (pd.Series(l) - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 24, adjust=False).mean().to_numpy()
    up = mid + 2 * atr
    cross = np.r_[False, (c[1:] > up[1:]) & (c[:-1] <= up[:-1])]
    cross[:100] = False
    return dict(sym=sym, o=o, h=h, l=l, c=c, sp=sp, mid=mid, atr=atr, cross=cross, t=d.time.to_numpy(), ny=d.ny.to_numpy(),
                info=R7.swap_info(sym))


def sim(P, trig=None, rng=None):
    o, h, l, c, sp, mid, atr, cross, t, ny = (P[k] for k in ("o", "h", "l", "c", "sp", "mid", "atr", "cross", "t", "ny"))
    rows = []

    def close(u, xp, xj):
        pnl = xp - u["px"] + R7.swap_cost(P["sym"], P["info"], 1, ny[u["e"]], ny[xj], u["px"])
        rows.append((t[xj], pnl / u["dist"], u["kind"]))

    i, n = 0, len(c)
    while i < n - 2:
        if not cross[i]:
            i += 1
            continue
        e = i + 1
        a0 = atr[i]
        # trade length without add-ons (for the random control)
        j2 = e
        while j2 < n - 1 and not (l[j2] <= o[e] + sp[e] - 3 * a0) and not (c[j2] < mid[j2]):
            j2 += 1
        rand_bar = int(rng.integers(e, max(e + 1, j2))) if rng is not None else None
        base = {"e": e, "px": o[e] + sp[e], "dist": 3 * a0, "kind": "base"}
        base["stop"] = base["px"] - base["dist"]
        units, added, j, end = [base], False, e, None
        while j < n:
            for u in list(units):
                if j >= u["e"] and l[j] <= u["stop"]:
                    close(u, u["stop"] if j == u["e"] else min(u["stop"], o[j]), j)
                    units.remove(u)
            if base not in units:
                for u in list(units):
                    close(u, o[j], j)
                    units.remove(u)
                end = j
                break
            if j + 1 >= n:
                for u in units:
                    close(u, c[j], j)
                end = j
                break
            if c[j] < mid[j]:
                for u in units:
                    close(u, o[j + 1], j + 1)
                end = j + 1
                break
            want = False
            if not added:
                if trig is not None and c[j] - base["px"] >= trig * a0:
                    want = True
                if rng is not None and j == rand_bar:
                    want = True
            if want:
                k = j + 1
                u = {"e": k, "px": o[k] + sp[k], "dist": 3 * atr[j], "kind": "add"}
                u["stop"] = u["px"] - u["dist"]
                units.append(u)
                added = True
            j += 1
        i = end if end is not None else n
    return rows


def money(rows, a, b, scale=1.0):
    return R9.monthly([x for x, _, _ in rows], [r * DOLLARS * scale for _, r, _ in rows], a, b)


def main():
    P = {s: prep(s) for s in R20.BOTS}
    L = ["ROUND 21 - post-hoc robustness of crypto Keltner pyramiding ($33 a unit). Not part of any verdict.", ""]
    base = {s: sim(P[s]) for s in P}
    base_all = base["BTCUSD"] + base["ETHUSD"]
    L.append("Neighbouring add-on triggers (portfolio BTC + ETH): $/mo at the base's worst drop, add-on average R")
    for trig in (1.5, 2.0, 2.5, 3.0):
        v = {s: sim(P[s], trig=trig) for s in P}
        allv = v["BTCUSD"] + v["ETHUSD"]
        parts = []
        for per, (a, b) in PER.items():
            m0, s0, d0 = money(base_all, a, b)
            mv, sv, dv = money(allv, a, b)
            adds = [r for x, r, k in allv if k == "add" and np.datetime64(a) <= x < np.datetime64(b)]
            parts.append(f"{per} ${mv * d0 / dv:5.1f} vs ${m0:5.1f} (Sharpe {sv:.2f} vs {s0:.2f}, add-ons {len(adds)} avg {np.mean(adds):+.2f}R)")
        L.append(f"  +{trig} ATR: " + " | ".join(parts))
        if trig == 2.0:
            p1 = v
    L.append("")
    L.append("Each coin alone, +2 ATR (P1): $/mo raw and at the coin's own base drop")
    for s in P:
        parts = []
        for per, (a, b) in PER.items():
            m0, s0, d0 = money(base[s], a, b)
            mv, sv, dv = money(p1[s], a, b)
            adds = [r for x, r, k in p1[s] if k == "add" and np.datetime64(a) <= x < np.datetime64(b)]
            parts.append(f"{per} base ${m0:5.1f} -> P1 ${mv:5.1f} (at equal drop ${mv * d0 / dv:5.1f}; add-ons {np.mean(adds):+.2f}R)")
        L.append(f"  {s}: " + " | ".join(parts))
    L.append("")
    L.append("Control: one add-on at a RANDOM bar of each trade (no profit condition), 200 draws, add-on average R")
    rng = np.random.default_rng(21)
    draws = {per: [] for per in PER}
    for _ in range(200):
        allv = sim(P["BTCUSD"], rng=rng) + sim(P["ETHUSD"], rng=rng)
        for per, (a, b) in PER.items():
            adds = [r for x, r, k in allv if k == "add" and np.datetime64(a) <= x < np.datetime64(b)]
            draws[per].append(np.mean(adds))
    p1_all = p1["BTCUSD"] + p1["ETHUSD"]
    for per, (a, b) in PER.items():
        real = np.mean([r for x, r, k in p1_all if k == "add" and np.datetime64(a) <= x < np.datetime64(b)])
        dd = np.array(draws[per])
        L.append(f"  {per}: random add-ons avg {dd.mean():+.2f}R (5-95%: {np.percentile(dd, 5):+.2f} to {np.percentile(dd, 95):+.2f}); "
                 f"+2 ATR add-ons {real:+.2f}R; random beats it {np.mean(dd >= real):.0%} of the time")
    L.append("")
    L.append("Drawdown at $33 a unit on the $1,650 demo, and the unit size that keeps the current bots' worst drop")
    for per, (a, b) in PER.items():
        m0, s0, d0 = money(base_all, a, b)
        mv, sv, dv = money(p1_all, a, b)
        unit = DOLLARS * d0 / dv
        L.append(f"  {per}: base drop ${d0:6.0f} ({-d0 / 1650:.0%} of $1,650) | P1 drop ${dv:6.0f} ({-dv / 1650:.0%}) | "
                 f"same drop as today at ${unit:4.1f} a unit -> ${mv * d0 / dv:5.1f}/mo vs ${m0:5.1f}/mo")
    txt = "\n".join(L)
    (OUT / "check.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
