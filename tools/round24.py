"""Round 24: basket / ratio trend - US-dollar basket over the 7 majors, gold/silver ratio.

Plan (written before any result): results/ROUND24_PLAN.md
    python tools/round24.py   ->  results/round24/results.txt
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
import round22 as R22  # noqa: E402

OUT = ROOT / "results/round24"
DOLLARS = 33.0
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
USD = {"USDJPY": 1, "USDCHF": 1, "USDCAD": 1, "EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1, "NZDUSD": -1}
RATIO = {"GOLD": 1, "SILVER": -1}


def legs_load(weights):
    legs = {}
    for sym in weights:
        d = R9.load_h1(sym)
        key = (d.index + pd.Timedelta(hours=7)).normalize()          # session = 17:00 NY to 17:00 NY
        g = pd.DataFrame({"key": key, "i": np.arange(len(d))}).groupby("key").i
        S = pd.DataFrame({"first": g.min(), "last": g.max()})
        legs[sym] = dict(o=d.open.to_numpy(float), c=d.close.to_numpy(float), sp=d.sp.to_numpy(float),
                         t=d.index.to_numpy(), S=S, info=R7.swap_info(sym))
    common = None
    for L_ in legs.values():
        common = L_["S"].index if common is None else common.intersection(L_["S"].index)
    common = common[common >= "2016-01-01"]
    for L_ in legs.values():
        L_["S"] = L_["S"].loc[common]
    idx = sum(w * np.log(legs[s]["c"][legs[s]["S"]["last"].to_numpy()]) for s, w in weights.items()) / len(weights)
    return legs, pd.Series(idx, index=common)


def leg_ret(L_, d, k_in, k_out):
    """Net log return of one leg: enter at the first bar of session k_in, leave at the first bar of session k_out."""
    a, b = L_["S"]["first"].iat[k_in], L_["S"]["first"].iat[k_out]
    o, sp = L_["o"], L_["sp"]
    if d > 0:
        px_in, px_out = o[a] + sp[a], o[b]
    else:
        px_in, px_out = o[a], o[b] + sp[b]
    r = np.log(px_out / px_in) * d
    sw = R7.swap_cost(L_["sym"], L_["info"], d, L_["t"][a], L_["t"][b], px_in) / px_in
    return r + sw


def run(weights, n, k, legs, idx):
    v = idx.to_numpy()
    mid = pd.Series(v).ewm(span=n, adjust=False).mean().to_numpy()
    atr = pd.Series(np.abs(np.diff(v, prepend=np.nan))).ewm(alpha=1 / 24, adjust=False).mean().to_numpy()
    up, dn = mid + k * atr, mid - k * atr
    K = len(v)
    rows, i = [], max(n, 30)
    while i < K - 2:
        d = 0
        if v[i] > up[i] and v[i - 1] <= up[i - 1]:
            d = 1
        elif v[i] < dn[i] and v[i - 1] >= dn[i - 1]:
            d = -1
        if d == 0:
            i += 1
            continue
        k_in, a0 = i + 1, atr[i]
        lvl = v[i]
        j = k_in
        while j < K - 1:
            if d * (v[j] - mid[j]) < 0 or d * (v[j] - lvl) <= -3 * a0:
                break
            j += 1
        k_out = min(j + 1, K - 1)
        net = np.mean([leg_ret(legs[s], d * w, k_in, k_out) for s, w in weights.items()])
        t_exit = legs[next(iter(weights))]["t"][legs[next(iter(weights))]["S"]["first"].iat[k_out]]
        rows.append((t_exit, net / (3 * a0), "long" if d > 0 else "short"))
        i = k_out
    return rows


def judge(L, name, rows):
    L.append(f"  {name}")
    ok_all = True
    for per, (a, b) in PER.items():
        if per == "EXAM" and not ok_all:
            L.append("    EXAM : not shown (failed BUILD / CHECK)")
            break
        r = R22.in_per(rows, a, b)
        R = np.array([x[1] for x in r]) if r else np.array([])
        avg = R.mean() if len(R) else 0.0
        mt = R22.month_t(r, a, b)
        musd, sh, dd = R9.monthly([x[0] for x in r], R * DOLLARS, a, b) if r else (0.0, 0.0, 0.0)
        side = {s: (np.mean([x[1] for x in r if x[2] == s]) if any(x[2] == s for x in r) else np.nan) for s in ("long", "short")}
        yrs = pd.Series(R * DOLLARS, index=pd.DatetimeIndex([x[0] for x in r]).year if r else []).groupby(level=0).sum()
        if per == "BUILD":
            ok = len(R) >= 30 and avg >= 0.20 and mt >= 2.0 and all(np.isfinite(x) and x > 0 for x in side.values())
        elif per == "CHECK":
            ok = avg > 0
        else:
            ok = avg > 0 and musd > 0
        ok_all = ok_all and ok
        L.append(f"    {per:5}: {len(R):3d} trades avg {avg:+.2f}R monthly t {mt:+.2f} ${musd:+6.1f}/mo Sharpe {sh:.2f} "
                 f"drop ${dd:5.0f} | long {side['long']:+.2f}R short {side['short']:+.2f}R -> {'ok' if ok else 'x'}")
        L.append("           $ by year: " + ", ".join(f"{y} {v:+.0f}" for y, v in yrs.items()))
    L.append(f"    -> {'PASS' if ok_all else 'fail'}")
    return ok_all


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["ROUND 24 - US-dollar basket trend and gold/silver ratio trend (plan: results/ROUND24_PLAN.md)",
         f"$ = R x ${DOLLARS:.0f}. XM fills per leg (ask / bid, spread floor) and XM swaps per leg.", ""]
    passes = []
    for title, weights, tag in (("A. US-DOLLAR BASKET (7 majors)", USD, "A"), ("B. GOLD / SILVER RATIO", RATIO, "B")):
        legs, idx = legs_load(weights)
        for s in legs:
            legs[s]["sym"] = s
        L.append(f"{title}: {len(idx)} sessions {idx.index[0].date()} .. {idx.index[-1].date()}")
        for v, (n, k) in ((f"{tag}1 Keltner 24 / 2", (24, 2.0)), (f"{tag}2 Keltner 50 / 2.5", (50, 2.5))):
            if judge(L, v, run(weights, n, k, legs, idx)):
                passes.append(v)
        L.append("")
    L.append(f"PASSES: {len(passes)} -> {', '.join(passes) if passes else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
