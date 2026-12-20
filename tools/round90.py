"""Round 90: "my gold playbook" - 30-minute pullback with the 4-hour trend, staircase stop - tested, then built as a bot.

Plan (written before any result): results/ROUND90_PLAN.md
    python tools/round90.py            -> results/round90/results.txt (tests 1-4, info, $1,000 table)
    python tools/round90.py bot        -> appends test 5 (the bot's own backtester vs these trades)
"""
from __future__ import annotations

import copy
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round80 as R80  # noqa: E402

R79 = R80.R79
R77, R31, R30, R29 = R79.R77, R79.R31, R79.R30, R79.R29
R71, R47 = R79.R71, R79.R47
OUT = ROOT / "results/round90"
PN, PLAB, PB = R79.PNAMES, R79.PLAB, R79.PB
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------ rules
def fan(m, P, minutes=240, emas=(8, 13, 21)):
    """Trend of the last FINISHED higher-timeframe bar at each 30-minute close: EMAs stacked up / down."""
    _, _, _, bc4, tc4 = R47.bars_min(m, minutes)
    E = [R71.ema(bc4, n) for n in emas]
    up = np.all([E[i] > E[i + 1] for i in range(len(E) - 1)], axis=0)
    dn = np.all([E[i] < E[i + 1] for i in range(len(E) - 1)], axis=0)
    k4 = np.searchsorted(tc4, P["tc"], side="right") - 1
    k4c = np.maximum(k4, 0)
    return {1: (k4 >= 0) & up[k4c], -1: (k4 >= 0) & dn[k4c]}


def signals(P, d, imp, zone, nturn):
    s = R79.waves2(*R77.lists_for(P, d), imp, zone[0], zone[1], nturn)
    return s if d > 0 else [(k, -pl, w, a, b, c, dp) for k, pl, w, a, b, c, dp in s]


def trades(m, P, F, imp=3.0, zone=(0.236, 0.5), nturn=2):
    """Every trend-filtered signal with the staircase (SWING) exit; overlap is removed later."""
    rows = []
    for d in (1, -1):
        s = signals(P, d, imp, zone, nturn)
        _, res = R77.sim_set(m, P, [(x[0], x[1], x[2]) for x in s], d, exits=("SWING",))
        J, X, R, _ = res["SWING"]
        for i, x in enumerate(s):
            k = x[0]
            if J[i] < 0 or not F[d][k]:
                continue
            j = int(J[i])
            a = P["a"][k]
            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
            stop = x[1] - d * 0.25 * a
            if (px - stop) * d < 0.5 * a:
                stop = px - d * 0.5 * a
            rows.append((k, j, int(X[i]), float(R[i]), d, (px - stop) * d, px))
    df = pd.DataFrame(rows, columns=["k", "j", "x", "R", "d", "risk", "px"]).sort_values(["j", "d"]).reset_index(drop=True)
    df["T"] = m.t[df.j.to_numpy()].astype("datetime64[ns]")
    df["TX"] = m.t[df.x.to_numpy()].astype("datetime64[ns]")
    df["per"] = R79.per_of(df["T"].to_numpy())
    return df[df.per >= 0].reset_index(drop=True)


def one_at_a_time(df):
    keep, busy = [], -1
    for i, j, x in zip(df.index, df.j, df.x):
        if j <= busy:
            continue
        keep.append(i)
        busy = x
    return df.loc[keep].reset_index(drop=True)


def one_per_side(df):
    return df.loc[R80.picked(df, np.ones(len(df), bool))].reset_index(drop=True)


def stats(df):
    T, R = df["T"].to_numpy(), df["R"].to_numpy()
    return {p: R80.mstats(T, R, *PB[p]) for p in PN}


def line(st):
    return " | ".join(f"{PLAB[p]} {R80.fmt(st[p])}" for p in PN)


def bdays(p):
    a, b = PB[p]
    return len(pd.bdate_range(pd.Timestamp(a), pd.Timestamp(b) - pd.Timedelta(days=1)))


def dollars(df, p, size):
    a, b = PB[p]
    g = df[(df["T"] >= a) & (df["T"] < b)].sort_values("TX")
    cum = np.r_[0.0, np.cumsum(g.R.to_numpy() * size)]
    return cum[-1] / bdays(p), float((cum - np.maximum.accumulate(cum)).min())


# ------------------------------------------------------------------ main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rng = np.random.default_rng(90)
    m = R29.Mkt("GOLD")
    R29._V.pop("GOLD", None)
    m15 = copy.copy(m)
    m15.sp = m.sp * 1.5
    P = R77.prep_tf(m, 30, R77.contexts(m))
    F = fan(m, P)
    assert all((F[d] == P["htf"][d]).all() for d in (1, -1)), "fan differs from round 77's 4-hour context"
    say("Round 90: my gold playbook - 30-minute pullback with the 4-hour trend, staircase stop (plan: results/ROUND90_PLAN.md)")
    say("Today's XM costs; $ = R x $33 a trade unless said otherwise; periods by entry date.")
    say("")
    allx = trades(m, P, F)
    V = one_at_a_time(allx)
    S = one_per_side(allx)
    st = stats(V)
    say("A. The rules")
    say(f"   bot (one trade at a time): {line(st)}")
    say(f"   one buy + one sell allowed (round 80 style): {line(stats(S))}")
    for p in PN:
        g = V[(V["T"] >= PB[p][0]) & (V["T"] < PB[p][1])]
        say(f"   {PLAB[p]}: ${dollars(V, p, 33)[0]:+.2f} a trading day | win {np.mean(g.R > 0):.0%} | buys "
            f"{(g.d > 0).sum()} tr ${g.R[g.d > 0].sum() * 33 / R79.MONTHS[p]:+.0f}/mo, sells "
            f"{(g.d < 0).sum()} tr ${g.R[g.d < 0].sum() * 33 / R79.MONTHS[p]:+.0f}/mo | median hold "
            f"{np.median((g.TX - g['T']).dt.total_seconds() / 3600):.0f} h")
    say("")
    say("B. Tests")
    a1, b1 = PB["BUILD"]
    a2, b2 = PB["CHECK"][0], PB["EXAM"][1]
    tr = [(t, int(d), tx, float(r / px), 0.0) for t, d, tx, r, px in zip(V["T"].to_numpy(), V.d, V["TX"].to_numpy(), V.risk, V.px)]
    ok1 = True
    for lab, a, b in (("2017-22", a1, b1), ("2023-26", a2, b2)):
        RD = R80.rand_copies(m, tr, rng, a, b)
        w = (V["T"] >= a) & (V["T"] < b)
        bt, rnd = R80.beat(RD, float(V.R[w].mean()), rng)
        ok1 &= bt >= 0.90
        say(f"   1. random timing {lab}: rules {V.R[w].mean():+.3f}R vs random {rnd:+.3f}R -> beats {bt:.0%}")
    say(f"      -> {'yes' if ok1 else 'NO'}")
    V15 = one_at_a_time(trades(m15, P, F))
    st15 = stats(V15)
    ok2 = all(st15[p]["usd"] > 0 for p in PN)
    say(f"   2. 1.5 x spread: {line(st15)} -> {'yes' if ok2 else 'NO'}")
    say("   3. nearby settings:")
    near = [("push 2 ATR", dict(imp=2.0)), ("push 4 ATR", dict(imp=4.0)), ("pullback 14.6-38.2%", dict(zone=(0.146, 0.382))),
            ("pullback 38.2-61.8%", dict(zone=(0.382, 0.618))), ("turn 1 bar", dict(nturn=1)), ("turn 3 bars", dict(nturn=3)),
            ("4-hour fan 4 EMAs", dict(F=fan(m, P, 240, (8, 13, 21, 34)))), ("2-hour fan", dict(F=fan(m, P, 120)))]
    good = 0
    for lab, kw in near:
        Fx = kw.pop("F", F)
        s2 = stats(one_at_a_time(trades(m, P, Fx, **kw)))
        ok = all(s2[p]["usd"] > 0 for p in PN)
        good += ok
        say(f"      {lab:20s}: {line(s2)}{'  ok' if ok else ''}")
    ok3 = good >= 6
    say(f"      {good} of 8 positive in all three periods -> {'yes' if ok3 else 'NO'}")
    yr = V.groupby(V["T"].dt.year).R.sum().reindex(range(2017, 2027), fill_value=0.0)
    ok4 = int((yr > 0).sum()) >= 7
    say("   4. years ($ at $33): " + ", ".join(f"{y} {v * 33:+,.0f}" for y, v in yr.items())
        + f" -> {int((yr > 0).sum())} of 10 up -> {'yes' if ok4 else 'NO'}")
    v = ok1 and ok2 and ok3 and ok4
    say(f"   tests 1-4: {'all pass' if v else 'NOT all pass'} (test 5 = the bot, run: python tools/round90.py bot)")
    say("")
    say("   info:")
    o = V.sort_values("TX")
    run, worst = 0, 0
    for r in o.R:
        run = run + 1 if r <= 0 else 0
        worst = max(worst, run)
    late = V[V["T"] >= a2]
    top3 = late.R.nlargest(3).sum() / late.R.sum() if late.R.sum() > 0 else np.nan
    say(f"   longest losing run {worst} trades; best 3 trades = {top3:.0%} of the 2023-26 profit; "
        f"average risk {V.risk.median():.2f} $/oz (median), widest {V.risk.max():.2f}")
    say("")
    say("C. The $1,000 table (fixed $ a trade; $ a trading day | worst drop, per period):")
    for size in (10, 20, 30, 50, 100):
        cells = []
        for p in PN:
            dd_, dr = dollars(V, p, size)
            cells.append(f"{PLAB[p]} ${dd_:+.2f} a day (drop ${dr:+,.0f})")
        late_r = V[V["T"] >= PB["EXAM"][0]].risk
        skip = float(np.mean(late_r > 1.5 * size))
        say(f"   ${size:>3} a trade: " + " | ".join(cells) + f" | 2025-26 trades skipped at 0.01 lot: {skip:.0%}")
    s23 = sum(V.R[(V["T"] >= a2) & (V["T"] < b2)]) / sum(bdays(p) for p in ("CHECK", "EXAM"))
    for want in (30, 100):
        size = want / s23
        cells = [f"{PLAB[p]} drop ${dollars(V, p, size)[1]:+,.0f}" for p in PN]
        say(f"   for ${want} a day (2023-26 average): ${size:.0f} a trade -> " + " | ".join(cells))
    pickle.dump({"bot": V, "all": allx}, open(OUT / "trades.pkl", "wb"))
    say("")
    say(f"Run time {time.time() - t0:.0f}s")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "bot":
        import round90_bot  # noqa: E402
        round90_bot.main()
    else:
        main()
