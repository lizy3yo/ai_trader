"""Round 21: exam-only follow-up of crypto pyramiding (round 20 P1 / P2) and pyramiding on the gold trend bot.

Plan (written before any result): results/ROUND21_PLAN.md
    python tools/round21.py   ->  results/round21/results.txt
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
EXAM = ("2025-01-01", "2026-12-01")
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}


def run_A(L):
    res = {v: [] for v in ("none", "P1", "P2")}
    for sym in R20.BOTS:
        for v in res:
            res[v] += R20.simulate(sym, v)
    a, b = EXAM
    m0, s0, d0 = R9.monthly([x for x, _, _ in res["none"]], [r * DOLLARS for _, r, _ in res["none"]], a, b)
    L.append("A. EXAM-ONLY FOLLOW-UP: CRYPTO KELTNER PYRAMIDING, 2025-01 to 2026-11 (BTC + ETH)")
    L.append(f"  base: ${m0:6.1f}/mo Sharpe {s0:4.2f} worst drop ${d0:6.0f}")
    passes = []
    for v, nm in (("P1", "P1 one add-on at +2 ATR"), ("P2", "P2 add-ons at +2 and +4 ATR")):
        mv, sv, dv = R9.monthly([x for x, _, _ in res[v]], [r * DOLLARS for _, r, _ in res[v]], a, b)
        scaled = mv * (d0 / dv) if dv < 0 else np.nan
        adds = [r for x, r, k in res[v] if k == "add" and np.datetime64(a) <= x < np.datetime64(b)]
        avg_add = np.mean(adds) if adds else np.nan
        ok = scaled > m0 and avg_add > 0.20 and sv >= s0 - 0.10
        L.append(f"  {nm}: ${mv:6.1f}/mo Sharpe {sv:4.2f} drop ${dv:6.0f} | at the base's drop ${scaled:6.1f}/mo (a {'ok' if scaled > m0 else 'x'}) "
                 f"| add-ons n {len(adds)} avg {avg_add:+.2f}R (b {'ok' if avg_add > 0.20 else 'x'}) | Sharpe vs base "
                 f"{sv - s0:+.2f} (c {'ok' if sv >= s0 - 0.10 else 'x'}) -> {'PASS (follow-up exam)' if ok else 'fail'}")
        if ok:
            passes.append(f"{nm} (follow-up exam)")
    L.append("")
    return passes, res


def gold_sim(G, pyramid):
    o, h, l, c, sp = (G[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))
    t = G.index.to_numpy()
    info = R7.swap_info("GOLD")
    prev_c = np.r_[np.nan, c[:-1]]
    hh = pd.Series(h).rolling(360).max().shift(1).to_numpy()
    prev_hh = np.r_[np.nan, hh[:-1]]
    e400 = pd.Series(c).ewm(span=400, adjust=False).mean().to_numpy()
    pcs = pd.Series(c).shift(1)
    tr = pd.concat([pd.Series(h) - pd.Series(l), (pd.Series(h) - pcs).abs(), (pd.Series(l) - pcs).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    sig = (prev_c <= prev_hh) & (c > hh) & (c > e400)
    sig[:2000] = False
    rows = []

    def close(u, xp, xj):
        rows.append((t[xj], (xp - u["px"] + R7.swap_cost("GOLD", info, 1, t[u["e"]], t[xj], u["px"])) / u["dist"], u["kind"]))

    i, n = 0, len(c)
    while i < n - 2:
        if not sig[i]:
            i += 1
            continue
        e = i + 1
        a0 = atr[i]
        base = {"e": e, "px": o[e] + sp[e], "dist": 3 * a0, "kind": "base"}
        base["stop"] = base["px"] - base["dist"]
        tp = base["px"] + 5 * a0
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
            if h[j] >= tp:
                for u in units:
                    close(u, tp if j == u["e"] else max(tp, o[j]), j)
                end = j
                break
            if j + 1 >= n:
                for u in units:
                    close(u, c[j], j)
                end = j
                break
            if pyramid and not added and c[j] - base["px"] >= 2 * a0:
                k = j + 1
                u = {"e": k, "px": o[k] + sp[k], "dist": 3 * atr[j], "kind": "add"}
                u["stop"] = u["px"] - u["dist"]
                if u["px"] < tp:
                    units.append(u)
                added = True
            j += 1
        i = (end if end is not None else n) + 3
    return rows


def run_B(L):
    G = R9.load_h1("GOLD")
    G = G[G.index >= "2015-06-01"]
    b0, g1 = gold_sim(G, False), gold_sim(G, True)
    L.append("B. PYRAMIDING ON THE GOLD TREND BOT (G1: one add-on at +2 ATR, same target)")
    ok_all = True
    for per, (a, b) in PER.items():
        if per == "EXAM" and not ok_all:
            L.append("    EXAM : not shown (failed BUILD or CHECK)")
            break
        m0, s0, d0 = R9.monthly([x for x, _, _ in b0], [r * DOLLARS for _, r, _ in b0], a, b)
        mv, sv, dv = R9.monthly([x for x, _, _ in g1], [r * DOLLARS for _, r, _ in g1], a, b)
        scaled = mv * (d0 / dv) if dv < 0 else np.nan
        ok = mv > m0 if per == "EXAM" else (scaled > m0 and sv > s0)
        ok_all = ok_all and ok
        adds = [r for x, r, k in g1 if k == "add" and np.datetime64(a) <= x < np.datetime64(b)]
        L.append(f"    {per:5}: B0 ${m0:6.1f}/mo Sharpe {s0:4.2f} drop ${d0:6.0f} | G1 ${mv:6.1f}/mo Sharpe {sv:4.2f} drop ${dv:6.0f} "
                 f"(at B0's drop ${scaled:6.1f}/mo); add-ons n {len(adds)} avg {(np.mean(adds) if adds else 0):+.2f}R "
                 f"-> {'better' if ok else 'not better'}")
    L.append("")
    return ["G1 gold pyramiding"] if ok_all else []


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["ROUND 21 - crypto pyramiding follow-up exam, gold pyramiding (plan: results/ROUND21_PLAN.md)", f"$ = R x ${DOLLARS:.0f} per unit.", ""]
    pa, _ = run_A(L)
    pb = run_B(L)
    allp = pa + pb
    L.append(f"PASSES: {len(allp)} -> {', '.join(allp) if allp else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
