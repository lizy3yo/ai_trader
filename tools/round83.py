"""Round 83: my own risk engine for a $1,000 account at up to 10% a trade (chosen on 2017-22, reported on 2023-26).

Plan (written before any result): results/ROUND83_PLAN.md
    python tools/round83.py     -> results/round83/results.txt
"""
from __future__ import annotations

import itertools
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
import income_system as IS  # noqa: E402
import round80 as R80  # noqa: E402

R79 = R80.R79
R77, R29 = R79.R77, R79.R29
OUT = ROOT / "results/round83"
BASE = 1000.0
GOAL = 30.0
PER = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2026-11-26")}
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------ streams: (entry, exit, name, R, min-lot $ risk)
def income_trades():
    return [(pd.Timestamp(ot), pd.Timestamp(ct), n, float(R), m2 * 0.02) for ot, ct, n, R, m2 in IS.EV]


def crypto_leg():
    out = []
    for s in ("BTCUSD", "ETHUSD"):
        D = pickle.load(open(ROOT / "results/round53/today" / f"sl_{s}.pkl", "rb"))
        out += [(pd.Timestamp(x[1]), pd.Timestamp(x[4]), "Crypto 30-min second leg", float(x[3]), 0.0) for x in D["res"]["SECOND-30M"]]
    return out


def gold_model(m):
    """Round 80 A; 2017-22 trades cross-fitted by 2-year folds, 2023+ from the model trained on all of 2017-22."""
    vol = R29._V.pop("GOLD", None)
    C = R77.contexts(m)
    P = R77.prep_tf(m, 30, C)
    cs = np.r_[0.0, np.cumsum(vol)] if vol is not None else None
    vb = (cs[P["last"] + 1] - cs[np.r_[0, P["last"][:-1] + 1]]) if cs is not None else np.ones(P["nb"])
    df = R79.signal_table(m, P, 30, vb)
    yr = df["T"].dt.year.to_numpy()
    tr0 = (df.per == 0).to_numpy()
    sel = np.zeros(len(df), bool)
    sc = R80.fit_scores(df, tr0, "mfe3")
    sel[~tr0] = sc[~tr0] >= np.quantile(sc[tr0], 0.8)
    for y0 in (2017, 2019, 2021):
        fold = tr0 & ((yr == y0) | (yr == y0 + 1))
        trn = tr0 & ~fold
        s2 = R80.fit_scores(df, trn, "mfe3")
        sel[fold] = s2[fold] >= np.quantile(s2[trn], 0.8)
    rows = R80.picked(df, sel)
    return [(pd.Timestamp(m.t[int(df.j.iloc[i])]), pd.Timestamp(m.t[int(df.x.iloc[i])]), "Gold 30-min model", float(df.R.iloc[i]),
             float(df.risk.iloc[i])) for i in rows]


def round82_streams(m_gold):
    p = ROOT / "results/round82/trades.pkl"
    if not p.exists():
        return [], []
    keep = pickle.load(open(p, "rb"))
    out, notes = [], []
    for name, tr in keep.items():
        for (tj, tx, c, R, ratio) in tr:
            tj, tx = pd.Timestamp(tj), pd.Timestamp(tx)
            if "MODEL" in name and tj < pd.Timestamp("2023-01-01"):
                continue                                # fitted years: left out so the engine is not chosen on them
            ml = 0.0
            if name.startswith("GOLD"):
                ml = ratio * m_gold.c[m_gold.idx_at(np.datetime64(tj))]
            out.append((tj, tx, name, float(R), ml))
        notes.append(name)
    return out, notes


# ------------------------------------------------------------------ the engine
def hot_tables(trades):
    H = {}
    for n in {x[2] for x in trades}:
        e = sorted((x[1], x[3]) for x in trades if x[2] == n)
        ts = np.array([a.value for a, _ in e], np.int64)
        H[n] = (ts, np.r_[0.0, np.cumsum([b for _, b in e])])
    return H


def day_of(ts):
    d = ts.normalize()
    wd = d.weekday()
    return d + pd.Timedelta(days=7 - wd) if wd >= 5 else d


def run(trades, H, prm, start, end):
    r, cap, dstop, shrink, hot = prm
    a, b = pd.Timestamp(start), pd.Timestamp(end)
    eq, peak, op = BASE, BASE, []
    closed = []                                         # (exit time, $)
    dayp = {}
    taken = 0
    for (ot, ct, n, R, ml) in trades:
        if ot < a or ot >= b:
            continue
        for x in sorted([o for o in op if o[0] <= ot]):
            eq += x[1]
            peak = max(peak, eq)
            closed.append((x[0], x[1]))
            dk = x[0].normalize()
            dayp[dk] = dayp.get(dk, 0.0) + x[1]
            op.remove(x)
        if dstop and dayp.get(ot.normalize(), 0.0) <= -0.10 * BASE:
            continue
        if hot:
            ts, cs = H[n]
            k = int(np.searchsorted(ts, ot.value, side="right"))
            if k >= 10 and cs[k] - cs[k - 10] < 0:
                continue
        risk = r * BASE * (0.5 if shrink and eq < 0.9 * peak else 1.0)
        if ml > 1.5 * risk:
            continue
        if sum(o[2] for o in op) + risk > cap * BASE + 1e-9:
            continue
        op.append((ct, R * risk, risk))
        taken += 1
    for x in sorted(op):
        closed.append((x[0], x[1]))
    return closed, taken


def metrics(closed, taken, start, end):
    a, b = pd.Timestamp(start), pd.Timestamp(end)
    bd = pd.bdate_range(a, b - pd.Timedelta(days=1))
    if not closed:
        return {"day": 0.0, "mo": 0.0, "d30": 0.0, "wk": 0.0, "wm": 0.0, "dd": 0.0, "tpd": 0.0, "daily": pd.Series(0.0, index=bd)}
    s = pd.Series([v for _, v in closed], index=[day_of(t) for t, _ in closed]).groupby(level=0).sum()
    daily = s.reindex(bd, fill_value=0.0)
    mo = daily.resample("ME").sum()
    wk = daily.resample("W").sum()
    eq = daily.cumsum()
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq.to_numpy()])[1:]).min())
    return {"day": float(daily.mean()), "mo": float(mo.mean()), "d30": float((daily >= GOAL).mean()), "wk": float((wk > 0).mean()),
            "wm": float(mo.min()), "dd": dd, "tpd": taken / len(bd), "daily": daily}


def pname(p):
    r, cap, dstop, shrink, hot = p
    return (f"risk {r:.1%} (${r * BASE:.0f}), open cap {cap:.0%}, day stop {'on' if dstop else 'off'}, shrink {'on' if shrink else 'off'}, "
            f"hot hand {'on' if hot else 'off'}")


def line(m_):
    return (f"${m_['day']:+.2f} a day (${m_['mo']:+,.0f}/mo), {m_['tpd']:.2f} trades a day, days >= $30 {m_['d30']:.0%}, weeks up "
            f"{m_['wk']:.0%}, worst month ${m_['wm']:+,.0f}, worst drop ${m_['dd']:+,.0f}")


def ruin(daily, rng, n=5000, days=252, block=20):
    v = daily.to_numpy()
    nb = len(v) - block
    res = np.zeros((n, 4))
    for i in range(n):
        idx = np.concatenate([np.arange(s, s + block) for s in rng.integers(0, nb, days // block + 1)])[:days]
        path = BASE + np.cumsum(v[idx])
        res[i] = (path.min() <= 0.5 * BASE, path[-1] > BASE, path[-1] - BASE, v[idx].mean() >= GOAL)
    return {"p50": res[:, 0].mean(), "up": res[:, 1].mean(), "med": np.median(res[:, 2]), "p10": np.quantile(res[:, 2], 0.1),
            "goal": res[:, 3].mean()}


def frontier(trades, H, rows):
    """Information only, after the verdict: the best 2017-22 $ a day for each worst-drop limit, then 2023-26 and ruin."""
    say("")
    say("After the verdict (information only - not a pass): what each size of worst drop buys")
    rng = np.random.default_rng(830)
    end = PER["2025-26"][1]
    for lim in (-300, -500, -750, -1000, -1500):
        ok = [(p, mm) for p, mm in rows if mm["dd"] >= lim]
        if not ok:
            say(f"   worst drop >= ${lim:,} in 2017-22: no setting")
            continue
        p, mm = max(ok, key=lambda x: x[1]["day"])
        cl, tk = run(trades, H, p, "2023-01-01", end)
        m2 = metrics(cl, tk, "2023-01-01", end)
        cl2, tk2 = run(trades, H, p, "2017-01-01", end)
        rr = ruin(metrics(cl2, tk2, "2017-01-01", end)["daily"], rng, n=3000)
        say(f"   worst drop >= ${lim:,} in 2017-22 -> {pname(p)}")
        say(f"      2017-22 {line(mm)}")
        say(f"      2023-26 {line(m2)}")
        say(f"      one year: falls to $500 at some point {rr['p50']:.0%}, ends up {rr['up']:.0%}, median ${rr['med']:+,.0f}, "
            f"bad year (1 in 10) ${rr['p10']:+,.0f}, averages >= $30 a day {rr['goal']:.0%}")
    lo = [(p, mm) for p, mm in rows if p[0] == 0.025]
    p, mm = max(lo, key=lambda x: x[1]["dd"])
    say(f"   Smallest worst drop of all 96 (2017-22): {pname(p)}: {line(mm)}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    m = R29.Mkt("GOLD")
    inc, cry = income_trades(), crypto_leg()
    gm = gold_model(m)
    r82, notes = round82_streams(m)
    trades = sorted(inc + cry + gm + r82, key=lambda x: x[0])
    H = hot_tables(trades)
    say("Round 83: my risk engine for $1,000 at up to 10% a trade (plan: results/ROUND83_PLAN.md). Fixed $1,000 base, $ = R x risk.")
    say(f"Streams: income system 7 bots, crypto 30-min second leg, gold 30-min model (2017-22 cross-fitted)"
        + (f", round 82: {', '.join(notes)}" if notes else ", no round 82 stream") + f". {len(trades)} trades.")
    say("")
    grid = list(itertools.product((0.025, 0.05, 0.075, 0.10), (0.10, 0.20, 0.30), (False, True), (False, True), (False, True)))
    rows = []
    for p in grid:
        cl, tk = run(trades, H, p, *PER["2017-22"])
        rows.append((p, metrics(cl, tk, *PER["2017-22"])))
    allowed = [(p, mm) for p, mm in rows if mm["wm"] >= -200 and mm["dd"] >= -300]
    say(f"A. 2017-22: {len(allowed)} of {len(grid)} engine settings keep the worst month >= -$200 and the worst drop >= -$300.")
    top = sorted(allowed, key=lambda x: -x[1]["day"])[:5]
    for p, mm in top:
        say(f"   {pname(p)}: {line(mm)}")
    best_any = max(rows, key=lambda x: x[1]["day"])
    say(f"   Highest $ a day with no loss limit: {pname(best_any[0])}: {line(best_any[1])}")
    pure = [mm for p, mm in rows if p == (0.10, 0.30, False, False, False)][0]
    say(f"   Plain 10% a trade, 30% cap, no other rules: {line(pure)}")
    if not allowed:
        say("No engine setting is allowed - stop (verdict: FAILED).")
        frontier(trades, H, rows)
        (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
        return
    ch = top[0][0]
    say("")
    say(f"B. CHOSEN: {pname(ch)}")
    res = {}
    for k, (a, b) in PER.items():
        cl, tk = run(trades, H, ch, a, b)
        res[k] = metrics(cl, tk, a, b)
        say(f"   {k}: {line(res[k])}")
    cl, tk = run(trades, H, ch, "2023-01-01", PER["2025-26"][1])
    m2326 = metrics(cl, tk, "2023-01-01", PER["2025-26"][1])
    holds = m2326["day"] > 0 and m2326["wm"] >= -250 and m2326["dd"] >= -400
    say(f"   2023-26 together: {line(m2326)} -> {'HOLDS' if holds else 'does NOT hold'}")
    cl, tk = run(trades, H, ch, "2017-01-01", PER["2025-26"][1])
    full = metrics(cl, tk, "2017-01-01", PER["2025-26"][1])
    yrs = full["daily"].groupby(full["daily"].index.year).sum()
    say("   $ a year: " + ", ".join(f"{y} {v:+,.0f}" for y, v in yrs.items()))
    by = {}
    for (ot, ct, n, R, ml) in trades:
        by.setdefault(n, 0)
    say("")
    rng = np.random.default_rng(83)
    rr = ruin(full["daily"], rng)
    say(f"C. Ruin check (5,000 one-year paths from 2017-26 daily results, 20-day blocks): falls to $500 or less at some point "
        f"{rr['p50']:.1%}; year ends up {rr['up']:.0%}; median year ${rr['med']:+,.0f}; bad year (1 in 10) ${rr['p10']:+,.0f}; "
        f"averages >= $30 a day {rr['goal']:.1%}")
    say("")
    say("D. Same engine rules at each risk level (2023-26 together):")
    for r in (0.025, 0.05, 0.075, 0.10):
        p = (r,) + ch[1:]
        cl, tk = run(trades, H, p, "2023-01-01", PER["2025-26"][1])
        mm = metrics(cl, tk, "2023-01-01", PER["2025-26"][1])
        cl2, tk2 = run(trades, H, p, "2017-01-01", PER["2025-26"][1])
        rr2 = ruin(metrics(cl2, tk2, "2017-01-01", PER["2025-26"][1])["daily"], rng, n=2000)
        say(f"   risk {r:.1%}: {line(mm)}; one-year chance of falling to $500: {rr2['p50']:.1%}")
    say("")
    say(f"Run time {time.time() - t0:.0f}s")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
