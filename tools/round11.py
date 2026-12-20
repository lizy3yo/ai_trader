"""Round 11: entry / exit variants for the crypto Keltner bots. Plan: results/ROUND11_PLAN.md
    python tools/round11.py -> results/round11/results.txt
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
import round9 as R9  # noqa: E402

OUT = ROOT / "results/round11"
VARS = ["BASE", "E1_pullback", "E2_spread_wait", "X1_chandelier", "X2_exit_ema12", "X3_exit_ema48"]
PERS = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2026-12-01")}


def task(sym):
    M = R6.load_min(sym)
    pt = float(json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())["point"])
    info = R7.swap_info(sym)
    b = R8.make_bars(M, 240)
    o, h, l, c, sp = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "sp"))
    t = b.index.to_numpy()
    cs = pd.Series(c)
    ema = {n: cs.ewm(span=n, adjust=False).mean().to_numpy() for n in (12, 24, 48)}
    atr = R9.atr_arr(h, l, c, 24)
    spmed = pd.Series(sp).rolling(180).median().shift(1).to_numpy()
    res = {}
    for var in VARS:
        rows = []
        i = 30
        while i < len(c) - 4:
            if not (np.isfinite(atr[i]) and atr[i] > 0 and c[i] > ema[24][i] + 2 * atr[i]):
                i += 1
                continue
            band, dist = ema[24][i] + 2 * atr[i], 3 * atr[i]
            e = i + 1
            if var == "E1_pullback":
                hit = [k for k in range(i + 1, min(i + 4, len(c))) if l[k] + sp[k] <= band - pt]
                if not hit:
                    i += 1
                    continue
                e = hit[0]
                px = min(band, o[e] + sp[e])
            else:
                if var == "E2_spread_wait":
                    while e < i + 3 and np.isfinite(spmed[e]) and sp[e] > 2 * spmed[e] and e + 1 < len(c):
                        e += 1
                px = o[e] + sp[e]
            stop = px - dist
            hi = px
            j, xp, xj = e, None, None
            while j < len(c):
                if l[j] <= stop:
                    xp, xj = (stop if j == e else min(stop, o[j])), j
                    break
                if j + 1 >= len(c):
                    xp, xj = c[j], j
                    break
                hi = max(hi, h[j])
                if var == "X1_chandelier":
                    out = c[j] < hi - 3 * atr[j]
                elif var == "X2_exit_ema12":
                    out = c[j] < ema[12][j]
                elif var == "X3_exit_ema48":
                    out = c[j] < ema[48][j]
                else:
                    out = c[j] < ema[24][j]
                if out:
                    xp, xj = o[j + 1], j + 1
                    break
                j += 1
            pnl = xp - px + R7.swap_cost(sym, info, 1, t[e], t[xj], px)
            rows.append((t[xj], pnl / dist))
            i = xj
        res[var] = rows
    return sym, res


def per(rows, a, b):
    d = [x for x, _ in rows]
    u = [r * 33 for _, r in rows]
    return R9.monthly(d, u, a, b)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(2) as pool:
        R = dict(pool.map(task, ["BTCUSD", "ETHUSD"]))
    L = ["ROUND 11 - crypto Keltner entry / exit variants ($33 a trade; $/month, monthly Sharpe, worst drop)", f"Run {time.strftime('%Y-%m-%d %H:%M')}", ""]
    verdict = {}
    for var in VARS:
        ok_bc, ok_ex = True, True
        lines = []
        for sym in ("BTCUSD", "ETHUSD"):
            for p, (a, b) in PERS.items():
                m, s, d = per(R[sym][var], a, b)
                bm, bs, _ = per(R[sym]["BASE"], a, b)
                good = var == "BASE" or (m > bm and s >= bs)
                if p == "2025-26":
                    ok_ex &= good
                else:
                    ok_bc &= good
                n = sum(1 for x, _ in R[sym][var] if np.datetime64(a) <= x < np.datetime64(b))
                lines.append((sym, p, n, m, s, d, good))
        verdict[var] = ok_bc and ok_ex
        for (sym, p, n, m, s, d, good) in lines:
            if p == "2025-26" and not ok_bc and var != "BASE":
                continue
            L.append(f"{var:15} {sym:7} {p}: n {n:3d}  ${m:6.1f}/month  Sharpe {s:5.2f}  worst drop ${d:6.0f}" + ("" if var == "BASE" else f"  {'better' if good else 'not better'}"))
        if var != "BASE":
            L.append(f"{var:15} verdict: {'PASS' if verdict[var] else 'FAIL'}" + ("" if ok_bc else " (2025-26 not shown)"))
        L.append("")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
