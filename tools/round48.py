"""Round 48: scale-out versions of round 28's crypto C1 pass (half the risk on each of two exits).

Plan (written before any result): results/ROUND48_PLAN.md. Uses round 28's stored trades.
    python tools/round48.py   -> results/round48/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round28 as R28  # noqa: E402

OUT = ROOT / "results/round48"
EX = R28.EXITS          # ("3R", "5R", "10R", "20R", "30R", "runner")
COMBOS = [("30R",), ("3R", "30R"), ("5R", "30R"), ("10R", "30R"), ("5R", "runner"), ("10R", "runner")]
SYMS = ("BTCUSD", "ETHUSD")


def series(tag, combo):
    T, R, S, RD = [], [], [], []
    for s in SYMS:
        r = pickle.load(open(R28.OUT / tag / f"trades_{s}.pkl", "rb"))["res"]["C1"]
        q = [EX.index(e) for e in combo]
        T.append(r["T"])
        R.append(r["R"][:, q].mean(axis=1))
        S += [s] * len(r["T"])
        RD += [x[:, q].mean(axis=1) if x is not None else None for x in r["rand"]]
    T, R = np.concatenate(T), np.concatenate(R)
    o = np.argsort(T, kind="stable")
    return T[o], R[o], np.array(S)[o], [RD[i] for i in o]


def main():
    pst = R28.pst
    rng = np.random.default_rng(48)
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["Round 48: scale-out versions of the crypto 1:30 breakout (plan: results/ROUND48_PLAN.md). Today's XM costs; "
         "$ = R x $33 for the whole position.", ""]
    base = {}
    npass = 0
    for combo in COMBOS:
        name = " + ".join(combo) if len(combo) > 1 else "30R (original)"
        T, R, S, RD = series("today", combo)
        Tx, Rx, _, _ = series("today_x1.5", combo)
        Tn, Rn, _, _ = series("net", combo)
        st = {p: R28.pst(T, R, *R28.PER[p]) for p in R28.PER}
        xb, xc, old = pst(Tx, Rx, *R28.PER["BUILD"]), pst(Tx, Rx, *R28.PER["CHECK"]), pst(Tn, Rn, *R28.PER["BUILD"])
        mk_pos = sum(1 for s in SYMS if pst(T[S == s], R[S == s], *R28.PER["BUILD"]).get("avg", -1) > 0)
        beat, ravg = R28.rand_beat(T, R, RD, *R28.PER["BUILD"], rng)
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = B["n"] >= 100 and B["avg"] >= 0.20 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos == 2 and beat >= 0.95
        g2 = g1 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["avg"] > 0 and E["usd_mo"] > 0
        if len(combo) == 1:
            base = st
            gate = "reference (round 28 pass)"
        else:
            g4 = all(st[p]["streak"] < base[p]["streak"] and st[p]["dd"] > base[p]["dd"] for p in ("CHECK", "EXAM"))
            ok = g3 and g4
            npass += ok
            gate = "PASS" if ok else ("pass 1-3, more pain" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail")))
        L.append(f"   {name:16s}: {gate}; random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 {xb.get('avg', np.nan):+.3f} / "
                 f"{xc.get('avg', np.nan):+.3f}; old spreads 2017-22 {old.get('avg', np.nan):+.3f}")
        for p in R28.PER:
            s = st[p]
            size = 400 / -s["dd"] * 33 if s["dd"] < 0 else np.nan
            L.append(f"        {p}: {s['n']} trades, win {s['win']:.0%}, avg {s['avg']:+.3f}R, ${s['usd_mo']:+.0f}/month, "
                     f"t {s['td']:.2f}, longest losing streak {s['streak']}, worst drop ${s['dd']:,.0f} -> for a ~$400 drop risk "
                     f"${size:.0f} a trade = ${s['usd_mo'] * size / 33:+.0f}/month")
    L.append("")
    L.append(f"Summary: {npass} of 5 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
