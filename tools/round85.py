"""Round 85: size every trade by how trendy all markets are when it opens (market-wide efficiency ratio at entry).

Plan (written before any result): results/ROUND85_PLAN.md
    python tools/round85.py     -> results/round85/results.txt
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round84 as R84  # noqa: E402

OUT = ROOT / "results/round85"
PER, RISK = R84.PER, R84.RISK
VARS = {"V1 skip choppiest": (0, 1, 1, 1, 1), "V2 skip 2 choppiest": (0, 0, 1, 1, 1), "V3 lean": (0.5, 0.5, 1, 1, 1.5),
        "V4 lean hard": (0, 0.5, 1, 1.5, 2)}
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tr = R84.streams()
    E = R84.eff_tables()
    mks = sorted(set(R84.MKT.values()))
    er = pd.DataFrame({mk: E[mk][20] for mk in mks}).sort_index().ffill().mean(1)
    b = (er.index >= "2017-01-01") & (er.index < "2023-01-01")
    qs = np.nanquantile(er[b], [0.2, 0.4, 0.6, 0.8])

    def grp(ts):
        i = er.index.searchsorted(ts.normalize(), side="right") - 1
        v = er.iloc[i] if i >= 0 else np.nan
        return int(np.searchsorted(qs, v, side="right")) if np.isfinite(v) else 2

    G = [grp(x[0]) for x in tr]
    say("Round 85: size by market-wide trendiness at entry (plan: results/ROUND85_PLAN.md). All passed streams, $33 a trade.")
    say("")
    say("A. Average R per trade by entry-time group (choppiest -> most trending):")
    for p, (a, b_) in PER.items():
        a, b_ = pd.Timestamp(a), pd.Timestamp(b_)
        parts = []
        for q in range(5):
            r = [x[3] for x, g in zip(tr, G) if g == q and a <= x[0] < b_]
            parts.append(f"{len(r)} tr {np.mean(r):+.3f}R")
        say(f"   {p}: " + " | ".join(parts))
    base = {p: R84.stats(tr, *PER[p]) for p in PER}
    say("")
    say("B. No change: " + " || ".join(f"{p} {R84.fmt(base[p])}" for p in PER))
    res, best, bs = {}, None, -np.inf
    for lab, mult in VARS.items():
        t = [(x[0], x[1], x[2], x[3] * mult[g]) for x, g in zip(tr, G) if mult[g] > 0]
        st = {p: R84.stats(t, *PER[p]) for p in PER}
        res[lab] = (t, st)
        sc = st["2017-22"]["day"] / abs(st["2017-22"]["dd"])
        say(f"   {lab}: " + " || ".join(f"{p} {R84.fmt(st[p])}" for p in PER))
        if sc > bs:
            best, bs = lab, sc
    t, st = res[best]
    ok = all(st[p]["lost"] < base[p]["lost"] and st[p]["day"] >= 0.8 * base[p]["day"] for p in ("2023-24", "2025-26"))
    say(f"   CHOSEN on 2017-22: {best} -> {'WORKS' if ok else 'does not work'}")
    say("")
    say("C. Back to $1,000:")
    for lab, tt in (("no change", tr), (best, t)):
        s0 = R84.stats(tt, *PER["2017-22"])
        size = RISK * 300 / abs(s0["dd"])
        say(f"   {lab}: ${size:.2f} a trade for a $300 worst drop in 2017-22 -> " + " | ".join(
            f"{p} ${R84.stats(tt, *PER[p], size=size)['day']:+.2f} a day (drop ${R84.stats(tt, *PER[p], size=size)['dd']:+,.0f})" for p in PER))
        s23 = R84.stats(tt, "2023-01-01", PER["2025-26"][1])
        size30 = RISK * 30 / s23["day"]
        say(f"      for $30 a day in 2023-26: ${size30:.0f} a trade -> 2023-26 worst drop "
            f"${R84.stats(tt, '2023-01-01', PER['2025-26'][1], size=size30)['dd']:+,.0f}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
