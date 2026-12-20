"""Round 89: add the shelved crypto second / third legs (2h, 1h, third 2h, 4h) to the system as extra streams.

Plan (written before any result): results/ROUND89_PLAN.md
    python tools/round89.py     -> results/round89/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round84 as R84  # noqa: E402

OUT = ROOT / "results/round89"
PER, RISK = R84.PER, R84.RISK
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def load():
    r51 = pickle.load(open(ROOT / "results/round51/today/trades.pkl", "rb"))
    C = {}
    for s in ("BTCUSD", "ETHUSD"):
        r53 = pickle.load(open(ROOT / "results/round53/today" / f"sl_{s}.pkl", "rb"))["res"]
        for lab, rows in (("V1 second leg 2h", r51[s]["res"][2]), ("V2 second leg 1h", r53["SECOND-1H"]),
                          ("V3 third leg 2h", r53["THIRD-2H"]), ("V4 second leg 4h", r51[s]["res"][4])):
            C.setdefault(lab, []).extend((pd.Timestamp(x[1]), pd.Timestamp(x[4]), f"{lab} {s[:3]}", float(x[3])) for x in rows)
    C["V5 all four"] = [x for k in list(C) for x in C[k]]
    return C


def monthly(tr):
    return R84.stats(tr, "2017-01-01", PER["2025-26"][1])["daily"].resample("ME").sum()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tr = R84.streams()
    C = load()
    say("Round 89: shelved crypto second / third legs as extra streams (plan: results/ROUND89_PLAN.md). $33 a trade.")
    say("")
    leg = monthly([x for x in tr if x[2].startswith("Crypto leg")])
    kel = monthly([x for x in tr if "Keltner" in x[2]])
    say("A. Candidates alone (BTC + ETH together):")
    for lab, t in C.items():
        if lab.startswith("V5"):
            continue
        st = [R84.stats(t, *PER[p]) for p in PER]
        mo = monthly(t)
        say(f"   {lab}: " + " | ".join(f"{p} ${s['day']:+.2f} a day ({s['n']} tr)" for p, s in zip(PER, st))
            + f" | monthly corr with 30-min leg {mo.corr(leg):+.2f}, with Keltner {mo.corr(kel):+.2f}")
    base = {p: R84.stats(tr, *PER[p]) for p in PER}
    say("")
    say("B. System: 10 streams || " + " || ".join(f"{p} {R84.fmt(base[p])}" for p in PER))
    best, bs, res = None, -np.inf, {}
    for lab, t in C.items():
        tt = sorted(tr + t, key=lambda x: x[0])
        st = {p: R84.stats(tt, *PER[p]) for p in PER}
        res[lab] = (tt, st)
        sc = st["2017-22"]["day"] / abs(st["2017-22"]["dd"])
        say(f"   + {lab} || " + " || ".join(f"{p} {R84.fmt(st[p])}" for p in PER))
        if sc > bs:
            best, bs = lab, sc
    tt, st = res[best]
    ok = all(st[p]["lost"] < base[p]["lost"] and st[p]["day"] > base[p]["day"] for p in ("2023-24", "2025-26"))
    say(f"   CHOSEN on 2017-22: {best} -> days lost {st['2023-24']['lost']:.0f} vs {base['2023-24']['lost']:.0f}, "
        f"{st['2025-26']['lost']:.0f} vs {base['2025-26']['lost']:.0f}; $ a day {st['2023-24']['day']:.2f} vs {base['2023-24']['day']:.2f}, "
        f"{st['2025-26']['day']:.2f} vs {base['2025-26']['day']:.2f} -> {'WORKS' if ok else 'does not work'}")
    say("")
    say("C. Back to $1,000:")
    for lab, t3 in (("10 streams", tr), (f"+ {best}", tt)):
        s0 = R84.stats(t3, *PER["2017-22"])
        size = RISK * 300 / abs(s0["dd"])
        say(f"   {lab}: ${size:.2f} a trade for a $300 worst drop in 2017-22 -> " + " | ".join(
            f"{p} ${R84.stats(t3, *PER[p], size=size)['day']:+.2f} a day (drop ${R84.stats(t3, *PER[p], size=size)['dd']:+,.0f})" for p in PER))
        s23 = R84.stats(t3, "2023-01-01", PER["2025-26"][1])
        size30 = RISK * 30 / s23["day"]
        say(f"      for $30 a day in 2023-26: ${size30:.0f} a trade -> 2023-26 worst drop "
            f"${R84.stats(t3, '2023-01-01', PER['2025-26'][1], size=size30)['dd']:+,.0f}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
