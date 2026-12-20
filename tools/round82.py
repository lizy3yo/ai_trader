"""Round 82: more day-trading streams for the $30-a-day goal (crypto second leg 15m / shorts, gold second leg 30m,
crypto pullback model 30m).

Plan (written before any result): results/ROUND82_PLAN.md
    python tools/round82.py          -> results/round82/results.txt (+ trades.pkl for round 83)
"""
from __future__ import annotations

import copy
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round52 as R52  # noqa: E402
import round80 as R80  # noqa: E402

R79 = R80.R79
R77 = R79.R77
R47, R32, R30, R29, R28, R71 = R77.R47, R77.R32, R77.R30, R77.R29, R77.R28, R77.R71
OUT = ROOT / "results/round82"
PER = R28.PER
NR = R52.NR
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def leg2(m, minutes, add, d):
    """Round 53's second leg, either direction (d = +1 is identical to round53.leg)."""
    last, bh, bl, bc, tc = R47.bars_min(m, minutes)
    mid = R71.ema(bc, 24)
    a = R32.atr_bars(bh, bl, bc, 24)
    band = mid + d * 2 * a
    cu = np.r_[False, ((bc[1:] - band[1:]) * d > 0) & ((bc[:-1] - band[:-1]) * d <= 0)]
    cu[:100] = False
    out, busy = [], -1
    for i in np.flatnonzero(cu):
        j = last[i] + 1
        if j >= m.n - 1 or j <= busy:
            continue
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        cond = ((bc[i + 1:] - mid[i + 1:]) * d) < 0
        xb = i + 1 + int(np.argmax(cond)) if cond.any() else len(bc) - 1
        end = min(last[xb] + 1, m.n - 1)
        bx, _ = R30.held(m, j, d, px, 3 * a[i], end)
        busy = bx
        for k in range(i + 1, xb):
            if last[k] >= bx:
                break
            if (bc[k] - px) * d >= add * a[i]:
                j2 = last[k] + 1
                if j2 >= end:
                    break
                p2 = m.o[j2] + (m.sp[j2] if d > 0 else 0.0)
                r2 = 3 * a[k]
                x, fill = R30.held(m, j2, d, p2, r2, min(end, bx))
                out.append((tc[k], m.t[j2], d, R30.rvalue(m, j2, x, d, p2, fill, r2), m.t[x], r2 / p2))
                break
    return out


CANDS = {"CRYPTO-SECOND-15M": (("BTCUSD", "ETHUSD"), 15, (1,)),
         "CRYPTO-SECOND-30M-SHORT": (("BTCUSD", "ETHUSD"), 30, (-1,)),
         "CRYPTO-SECOND-1H-SHORT": (("BTCUSD", "ETHUSD"), 60, (-1,)),
         "GOLD-SECOND-30M": (("GOLD",), 30, (1, -1))}


def arrs(tr):
    tr = sorted(tr, key=lambda x: x[0])
    return (np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]"), np.array([x[3] for x in tr], float), tr)


def fmt_p(s):
    if s.get("n", 0) < 3:
        return f"{s.get('n', 0)} trades"
    return (f"{s['n']} tr, win {s['win']:.0%}, {s['avg']:+.3f}R, ${s['usd_mo']:+.0f}/mo, t {s['td']:.2f}, yrs up {s['yrs_up']}/{s['yrs']}, "
            f"drop ${s['dd']:,.0f}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rng = np.random.default_rng(82)
    pst = R28.pst
    say("Round 82: more day-trading streams (plan: results/ROUND82_PLAN.md). Today's XM costs; 1R = the trade's stop; $ = R x $33.")
    say("")
    mk = {}
    res, res15, rd, grp = {c: [] for c in CANDS}, {c: [] for c in CANDS}, {c: [] for c in CANDS}, {c: [] for c in CANDS}
    for sym in ("BTCUSD", "ETHUSD", "GOLD"):
        m = R29.Mkt(sym)
        vol = R29._V.pop(sym, None)
        m15 = copy.copy(m)
        m15.sp = m.sp * 1.5
        if sym == "BTCUSD":                               # engine check: identical to round 53's 30-minute second leg
            ref = pickle.load(open(ROOT / "results/round53/today/sl_BTCUSD.pkl", "rb"))["res"]["SECOND-30M"]
            mine = leg2(m, 30, 2.0, 1)
            ok = len(ref) == len(mine) and all(abs(a[3] - b[3]) < 1e-9 for a, b in zip(ref, mine))
            say(f"Engine check (BTC 30-min second leg vs round 53): {len(mine)} vs {len(ref)} trades, identical: {ok}")
            assert ok
        for c, (syms, mins, sides) in CANDS.items():
            if sym not in syms:
                continue
            for d in sides:
                tr = leg2(m, mins, 2.0, d)
                tr15 = leg2(m15, mins, 2.0, d)
                res[c] += tr
                res15[c] += tr15
                rd[c] += R52.rand_copies(m, tr, rng)
                grp[c] += [f"{sym}{'+' if d > 0 else '-'}"] * len(tr)
        mk[sym] = (m, m15, vol)
        print(f"{sym} streams done ({time.time() - t0:.0f}s)", flush=True)

    keep = {}
    for c in CANDS:
        o = np.argsort(np.array([np.datetime64(x[0], "ns") for x in res[c]], "datetime64[ns]"), kind="stable")
        tr = [res[c][i] for i in o]
        RD = [rd[c][i] for i in o]
        G = np.array(grp[c])[o]
        T = np.array([np.datetime64(x[0], "ns") for x in tr], "datetime64[ns]")
        R = np.array([x[3] for x in tr], float)
        Tx, Rx, _ = arrs(res15[c])
        st = {p: pst(T, R, *PER[p]) for p in PER}
        xb, xc = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"])
        parts = sorted(set(G))
        pos = sum(1 for g in parts if pst(T[G == g], R[G == g], *PER["BUILD"]).get("avg", -1) > 0)
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        Aa = np.array([RD[i] for i in idx])
        draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
        beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = B.get("n", 0) >= 50 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and pos == len(parts) and beat >= 0.95
        g2 = g1 and C.get("avg", -1) > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E.get("avg", -1) > 0 and E["usd_mo"] > 0
        gate = "PASS" if g3 else ("pass 1-2" if g2 else ("pass 1" if g1 else "fail"))
        say(f"{c}: {gate}; parts positive in 2017-22 {pos}/{len(parts)}; random {ravg:+.3f}R (beat {beat:.0%}); x1.5 spread "
            f"{xb.get('avg', np.nan):+.3f} / {xc.get('avg', np.nan):+.3f}R")
        for p in PER:
            say(f"     {p}: {fmt_p(st[p])}")
        for g in parts:
            say(f"       {g}: " + " | ".join(f"{p} {fmt_p(pst(T[G == g], R[G == g], *PER[p]))}" for p in PER))
        if g3:
            keep[c] = [(x[1], x[4], c, x[3], x[5]) for x in tr]

    # candidate 5: crypto pullback model on 30-minute bars
    say("")
    say("CRYPTO-PULLBACK-MODEL-30M (model trained on 2017-22 BTC + ETH signals; test = 2023-26):")
    import pandas as pd
    dfs = {}
    for sym in ("BTCUSD", "ETHUSD"):
        m, m15, vol = mk[sym]
        C = R77.contexts(m)
        P = R77.prep_tf(m, 30, C)
        cs = np.r_[0.0, np.cumsum(vol)] if vol is not None else None
        vb = (cs[P["last"] + 1] - cs[np.r_[0, P["last"][:-1] + 1]]) if cs is not None else np.ones(P["nb"])
        df = R79.signal_table(m, P, 30, vb)
        df15 = R79.signal_table(m15, P, 30, vb)
        assert (df.j.to_numpy() == df15.j.to_numpy()).all()
        df["R15"] = df15["R"].to_numpy()
        df["sym"] = sym
        dfs[sym] = df
    allf = pd.concat(dfs.values(), ignore_index=True)
    tr0 = (allf.per == 0).to_numpy()
    sc = R80.fit_scores(allf, tr0, "mfe3")
    thr = np.quantile(sc[tr0], 0.8)
    allf["sc"] = sc
    T5, R5, R15, tr5, rdr = [], [], [], [], []
    for sym, df in dfs.items():
        sub = allf[allf.sym == sym].reset_index(drop=True)
        rows = R80.picked(sub, (sub.sc >= thr).to_numpy())
        m = mk[sym][0]
        for i in rows:
            T5.append(sub["T"].iloc[i].to_datetime64().astype("datetime64[ns]"))
            R5.append(float(sub.R.iloc[i]))
            R15.append(float(sub.R15.iloc[i]))
            tr5.append((pd.Timestamp(m.t[int(sub.j.iloc[i])]), pd.Timestamp(m.t[int(sub.x.iloc[i])]), "CRYPTO-PULLBACK-MODEL-30M",
                        float(sub.R.iloc[i]), float(sub.risk.iloc[i] / sub.px.iloc[i])))
        a, b = np.datetime64(PER["CHECK"][0]), np.datetime64(PER["EXAM"][1])
        trr = [(m.t[int(sub.j.iloc[i])], int(sub.d.iloc[i]), m.t[int(sub.x.iloc[i])], float(sub.risk.iloc[i] / sub.px.iloc[i]), 0.0)
               for i in rows]
        rdr.append(R80.rand_copies(m, trr, rng, a, b))
        say(f"   {sym}: {len(rows)} trades picked")
    T5, R5, R15 = np.array(T5, "datetime64[ns]"), np.array(R5), np.array(R15)
    o = np.argsort(T5, kind="stable")
    T5, R5, R15 = T5[o], R5[o], R15[o]
    tr5 = [tr5[i] for i in o]
    st = {p: pst(T5, R5, *PER[p]) for p in PER}
    for p in PER:
        say(f"     {p}: {fmt_p(st[p])}" + ("  (fitted - not a test)" if p == "BUILD" else ""))
    RDc = np.vstack([r for r in rdr if len(r)])
    a, b = np.datetime64(PER["CHECK"][0]), np.datetime64(PER["EXAM"][1])
    oo = (T5 >= a) & (T5 < b)
    bt, rnd = R80.beat(RDc, float(R5[oo].mean()), rng)
    x15 = {p: pst(T5, R15, *PER[p]) for p in ("CHECK", "EXAM")}
    C, E = st["CHECK"], st["EXAM"]
    g = (C.get("avg", -1) > 0 and C["td"] >= 1.0 and E.get("avg", -1) > 0 and E["usd_mo"] > 0 and bt >= 0.90
         and x15["CHECK"].get("avg", -1) > 0 and x15["EXAM"].get("avg", -1) > 0)
    say(f"   2023-26 random timing: real {R5[oo].mean():+.3f}R vs random {rnd:+.3f}R -> beat {bt:.0%}; x1.5 spread "
        f"{x15['CHECK'].get('avg', np.nan):+.3f} / {x15['EXAM'].get('avg', np.nan):+.3f}R -> {'PASS' if g else 'FAIL'}")
    if g:
        keep["CRYPTO-PULLBACK-MODEL-30M"] = tr5
    say("")
    say(f"Passed: {', '.join(keep) if keep else 'none'}. Run time {time.time() - t0:.0f}s")
    with open(OUT / "trades.pkl", "wb") as f:
        pickle.dump(keep, f)
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
