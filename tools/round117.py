"""Round 117: GFT 2 Step GOAT replay of the 7-bot income system and the ten-bot set, rules as of 2026-12-22. Plan: results/ROUND117_PLAN.md"""
import copy
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round91 as G  # noqa: E402

OUT = G.ROOT / "results/round117"
PRICE, FEE = 239.0, 0.03
CH = copy.deepcopy(G.C["B GOAT 100K 2-step ($248)"])
CH.update(bw=True, price=PRICE)
G.C["B26 GOAT 100K 2-step (Dec 2026 rules)"] = CH
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def adds():
    t = pd.read_pickle(G.ROOT / "results/round110/trades.pkl")
    t = t[t.stream == "ADD"]
    out = []
    for r in t.itertuples():
        out.append((pd.Timestamp(r.tin).value, pd.Timestamp(r.tout).value,          # research minutes are already on the New York clock
                    f"{r.sym} add-on", r.sym[:3], 1, float(r.R) - 0.0008 / float(r.ratio), 1.0 / float(r.ratio), "crypto"))
    return out


def run(S, opt_sets):
    jobs = [(k, T, "B26 GOAT 100K 2-step (Dec 2026 rules)", o) for k, T in S.items() for o in opt_sets]
    with Pool(max(1, min(len(jobs), (os.cpu_count() or 2) - 2))) as p:
        parts = p.map(G.one_job, jobs)
    return parts, jobs


def table(D, label):
    D = D.copy()
    D["era"] = np.where(D.start < "2023-01-01", "2017-22", "2023-26")
    for (re_, era), g in D.groupby(["re", "era"]):
        st = g.drop_duplicates("start")
        p_pass = (st.res == "pass").mean()
        p_fail = (st.res == "fail").mean()
        mo = st[st.res == "pass"].months.median()
        for rf, f in g[g.rf.notna()].groupby("rf"):
            pay = f.f_paid * 1e5 * (1 - FEE)
            per_mo = (pay / f.f_months).mean()
            ev = p_pass * pay.mean() - PRICE
            say(f"  {label:26} exam {100 * re_:.2f}% funded {100 * rf:.3f}% {era}: pass {100 * p_pass:3.0f}% fail {100 * p_fail:3.0f}% (median {mo:4.1f} mo) | "
                f"paid ${per_mo:6,.0f} a month after split + fee, alive {100 * f.f_alive.mean():3.0f}%, guard hits {f.f_ev.mean():.1f}, best-vs-worst blocks {f.f_bw.mean():.1f} "
                f"| $ per attempt {ev:+,.0f}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s2 = sorted(G.income_system())
    s4 = sorted(s2 + G.gold_bot() + adds())
    S = {"S2 income system (7)": s2, "S4 ten bots": s4}
    say("Round 117 - GFT 2 Step GOAT $100K (Dec 2026 rules: best-vs-worst on, 3% payout fee, price $239 assumed). Plan: results/ROUND117_PLAN.md")
    for k, T in S.items():
        R = np.array([x[5] for x in T])
        say(f"  {k}: {len(T)} trades {pd.Timestamp(T[0][0]):%Y-%m}..{pd.Timestamp(T[-1][0]):%Y-%m}, average {R.mean():+.3f}R after GFT commission")
    base = dict(guard=False, slip=0.0, r_exam=(0.0025, 0.005), r_fund=(0.0008, 0.001, 0.00125))
    stress = dict(base, slip=0.15)
    parts, jobs = run(S, (base, stress))
    for (k, _, _, o), rows in zip(jobs, parts):
        say(f"=== {k}{' - STRESS: every loser 0.15R worse' if o['slip'] else ''}")
        table(pd.DataFrame(rows), k)
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
