"""Round 87: risk budgeting - each passed stream gets its own size from its 2017-22 record.

Plan (written before any result): results/ROUND87_PLAN.md
    python tools/round87.py     -> results/round87/results.txt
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

OUT = ROOT / "results/round87"
PER, RISK = R84.PER, R84.RISK
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def norm(w, cap=3.0):
    w = np.clip(np.asarray(w, float), 0, None)
    if w.sum() <= 0:
        return np.ones_like(w)
    for _ in range(50):
        w = w / w.mean()
        if w.max() <= cap + 1e-9:
            break
        w = np.minimum(w, cap)
    return w


def weighted(tr, names, w):
    wm = dict(zip(names, w))
    return [(x[0], x[1], x[2], x[3] * wm[x[2]]) for x in tr if wm[x[2]] > 0]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(87)
    tr = R84.streams()
    names = sorted({x[2] for x in tr})
    a, b = PER["2017-22"]
    D = pd.DataFrame({n: R84.stats([x for x in tr if x[2] == n], a, b)["daily"] for n in names})
    mu, sd = D.mean().to_numpy(), D.std().to_numpy()
    t = mu / (sd / np.sqrt(len(D)))
    shr = mu * np.maximum(0, 1 - 1 / np.maximum(t ** 2, 1e-9))
    shr[mu <= 0] = 0
    cov = D.cov().to_numpy()
    S = 0.5 * cov + 0.5 * np.diag(np.diag(cov))
    W = {
        "W1 edge / variance": norm(shr / sd ** 2),
        "W2 mean-variance": norm(np.linalg.solve(S, shr)),
        "W3 equal swing": norm(1 / sd),
    }
    order = np.argsort(t)
    w4 = np.ones(len(names))
    k = len(names) // 3
    w4[order[:k]] = 0.5
    w4[order[len(names) - k:]] = 1.5
    W["W4 t-stat thirds"] = norm(w4)
    say("Round 87: risk budgeting across the passed streams (plan: results/ROUND87_PLAN.md). Base = $33 a trade each.")
    say("")
    say("A. Streams ($ a day at $33 a trade; 2017-22 t-stat) and weights:")
    say("   " + f"{'stream':20s} {'2017-22':>8s} {'2023-24':>8s} {'2025-26':>8s} {'t':>6s} " + " ".join(f"{k[:2]:>5s}" for k in W))
    for i, n in enumerate(names):
        dd = [R84.stats([x for x in tr if x[2] == n], *PER[p])["day"] for p in PER]
        say(f"   {n:20s} " + " ".join(f"{v:+8.2f}" for v in dd) + f" {t[i]:+6.2f} " + " ".join(f"{W[k][i]:5.2f}" for k in W))
    base = {p: R84.stats(tr, *PER[p]) for p in PER}
    say("")
    say("B. Equal weights: " + " || ".join(f"{p} {R84.fmt(base[p])}" for p in PER))
    best, bs, res = None, -np.inf, {}
    for lab, w in W.items():
        tt = weighted(tr, names, w)
        st = {p: R84.stats(tt, *PER[p]) for p in PER}
        res[lab] = (tt, st, w)
        sc = st["2017-22"]["day"] / abs(st["2017-22"]["dd"])
        say(f"   {lab}: " + " || ".join(f"{p} {R84.fmt(st[p])}" for p in PER))
        if sc > bs:
            best, bs = lab, sc
    tt, st, w = res[best]
    ok1 = all(st[p]["lost"] < base[p]["lost"] for p in ("2023-24", "2025-26"))
    ok2 = all(st[p]["day"] >= 0.8 * base[p]["day"] for p in ("2023-24", "2025-26"))
    rl = {p: [] for p in ("2023-24", "2025-26")}
    for _ in range(1000):
        wr = norm(rng.dirichlet(np.ones(len(names))) * len(names))
        t2 = weighted(tr, names, wr)
        for p in rl:
            rl[p].append(R84.stats(t2, *PER[p])["lost"])
    beat = {p: float(np.mean(np.array(rl[p]) > st[p]["lost"])) for p in rl}
    ok3 = all(v >= 0.90 for v in beat.values())
    say(f"   CHOSEN on 2017-22: {best}")
    say(f"      1. days lost lower in both: {'yes' if ok1 else 'no'} ({st['2023-24']['lost']:.0f} vs {base['2023-24']['lost']:.0f}; "
        f"{st['2025-26']['lost']:.0f} vs {base['2025-26']['lost']:.0f})")
    say(f"      2. $ a day >= 80% in both: {'yes' if ok2 else 'no'} (${st['2023-24']['day']:.2f} vs ${base['2023-24']['day']:.2f}; "
        f"${st['2025-26']['day']:.2f} vs ${base['2025-26']['day']:.2f})")
    say(f"      3. beats random splits: " + "; ".join(f"{p} {v:.0%}" for p, v in beat.items()) + f" -> {'yes' if ok3 else 'no'}")
    say(f"      (random splits, median days lost: " + "; ".join(f"{p} {np.median(rl[p]):.0f}" for p in rl) + ")")
    say(f"   -> {'WORKS' if ok1 and ok2 and ok3 else 'does not work'}")
    say("")
    say("C. Back to $1,000:")
    for lab, t3 in (("equal weights", tr), (best, tt)):
        s0 = R84.stats(t3, *PER["2017-22"])
        size = RISK * 300 / abs(s0["dd"])
        say(f"   {lab}: x{size / RISK:.2f} of the $33 sizes for a $300 worst drop in 2017-22 -> " + " | ".join(
            f"{p} ${R84.stats(t3, *PER[p], size=size)['day']:+.2f} a day (drop ${R84.stats(t3, *PER[p], size=size)['dd']:+,.0f})" for p in PER))
        s23 = R84.stats(t3, "2023-01-01", PER["2025-26"][1])
        size30 = RISK * 30 / s23["day"]
        say(f"      for $30 a day in 2023-26: x{size30 / RISK:.2f} -> 2023-26 worst drop "
            f"${R84.stats(t3, '2023-01-01', PER['2025-26'][1], size=size30)['dd']:+,.0f}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
