"""Round 88: the yen trend (USDJPY 1-hour Keltner 50 / 2.5 ATR, longs) as an 11th stream.

Plan (written before any result): results/ROUND88_PLAN.md
    python tools/round88.py     -> results/round88/results.txt
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import round84 as R84  # noqa: E402
from tools.adaptive import make_bars  # noqa: E402
from tools.gold_web import load_m1  # noqa: E402
from tools.ttc_rules import roll_w  # noqa: E402

OUT = ROOT / "results/round88"
PER, RISK = R84.PER, R84.RISK
KEY = "1h F3 keltner 50 2.5 long"
NAME = "USDJPY yen trend"
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def per_mask(T, p, col="exit"):
    a, b = pd.Timestamp(PER[p][0]), pd.Timestamp(PER[p][1])
    return (T[col] >= a) & (T[col] < b)


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan


def random_control(T, rng, n=1000):
    m1 = load_m1("USDJPY")
    b = make_bars(m1, "1h")
    e_ = json.loads((ROOT / "data/usdjpy_econ.json").read_text())
    swl = e_["swap_long_points"] * e_["point"]
    rw = roll_w(b.index, "USDJPY")
    o, sp, A = b.o.to_numpy(float), b.sp.to_numpy(float), b.atr.to_numpy(float)
    idx = b.index
    ei = idx.searchsorted(T.entry.to_numpy())
    xi = idx.searchsorted(T.exit.to_numpy())
    hold = np.maximum(xi - ei, 1)
    lo = idx.searchsorted(pd.Timestamp("2016-12-01"))
    ok = np.flatnonzero(np.isfinite(A))
    ok = ok[(ok >= max(lo, 1)) & (ok < len(o) - 400)]
    means = np.empty(n)
    for k in range(n):
        e = rng.choice(ok, len(hold))
        x = np.minimum(e + hold, len(o) - 1)
        px = o[e] + sp[e]
        R = ((o[x] - px) + (rw[x] - rw[e]) * swl) / (2.0 * A[e - 1])
        means[k] = R.mean()
    return means


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(88)
    A = pd.read_pickle(ROOT / "data/adaptive/trades.pkl")
    U = A[(A.sym == "USDJPY") & (A.key == KEY)].copy()
    U = U[U.exit >= pd.Timestamp("2017-01-01")].sort_values("entry").reset_index(drop=True)
    say("Round 88: the yen trend (USDJPY 1-hour Keltner 50 / 2.5 ATR, longs) as an 11th stream (plan: results/ROUND88_PLAN.md)")
    say("")
    say("A. The stream alone ($33 a trade):")
    ok1 = True
    for p in PER:
        g = U[per_mask(U, p)]
        say(f"   {p}: {len(g)} trades, {g.R.mean():+.3f}R (t {tstat(g.R):+.2f}), win {np.mean(g.R > 0):.0%}, double spread {g.R2.mean():+.3f}R, "
            f"${g.R.sum() * RISK / ((pd.Timestamp(PER[p][1]) - pd.Timestamp(PER[p][0])).days / 30.44):+.0f} a month")
        ok1 &= bool(g.R.mean() > 0)
    ok2 = bool(U.R2.mean() > 0)
    say(f"   1. positive in every period: {'yes' if ok1 else 'no'}; 2. double spread 2017-26 {U.R2.mean():+.3f}R: {'yes' if ok2 else 'no'}")
    rm = random_control(U, rng)
    beat = float(np.mean(U.R.mean() > rm))
    ok3 = beat >= 0.90
    say(f"   3. vs random long entries with the same holding times: rule {U.R.mean():+.3f}R, random median {np.median(rm):+.3f}R, "
        f"beats {beat:.0%} -> {'yes' if ok3 else 'no'}")
    V = A[(A.sym == "USDJPY") & (A.key == "1h F3 keltner 50 1.5 long") & (A.exit >= pd.Timestamp("2017-01-01"))]
    say(f"   (info) 50 / 1.5 ATR version: " + " | ".join(f"{p} {V[per_mask(V, p)].R.mean():+.3f}R ({int(per_mask(V, p).sum())} tr)" for p in PER))
    C = pd.read_pickle(ROOT / "data/adaptive/cross_trades.pkl")
    C = C[(C.key == KEY) & C.sym.isin(["EURJPY", "GBPJPY", "AUDJPY", "CADJPY", "CHFJPY", "NZDJPY"]) & (C.exit >= pd.Timestamp("2017-01-01"))]
    say(f"   (info) same rule on the yen crosses: " + " | ".join(
        f"{s} " + "/".join(f"{C[(C.sym == s) & per_mask(C, p)].R.mean():+.2f}" for p in PER) for s in sorted(C.sym.unique())))
    tr = R84.streams()
    new = [(pd.Timestamp(r.entry), pd.Timestamp(r.exit), NAME, float(r.R)) for r in U.itertuples()]
    tr2 = sorted(tr + new, key=lambda x: x[0])
    names = sorted({x[2] for x in tr})
    mo = pd.DataFrame({n: R84.stats([x for x in tr2 if x[2] == n], "2017-01-01", PER["2025-26"][1])["daily"].resample("ME").sum()
                       for n in names + [NAME]})
    say("   (info) monthly correlation with each stream: " + ", ".join(f"{n} {mo[NAME].corr(mo[n]):+.2f}" for n in names))
    say("")
    base = {p: R84.stats(tr, *PER[p]) for p in PER}
    st = {p: R84.stats(tr2, *PER[p]) for p in PER}
    say("B. System: 10 streams || " + " || ".join(f"{p} {R84.fmt(base[p])}" for p in PER))
    say("   with the yen trend || " + " || ".join(f"{p} {R84.fmt(st[p])}" for p in PER))
    ok4 = all(st[p]["lost"] < base[p]["lost"] and st[p]["day"] > base[p]["day"] for p in ("2023-24", "2025-26"))
    say(f"   4. days lost lower and $ a day higher in 2023-24 and 2025-26: {'yes' if ok4 else 'no'}")
    v = ok1 and ok2 and ok3 and ok4
    say(f"   -> {'WORKS (11th stream)' if v else 'does not work'}")
    say("")
    say("C. Back to $1,000:")
    for lab, tt in (("10 streams", tr), ("11 streams", tr2)):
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
