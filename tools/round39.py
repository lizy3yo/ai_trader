"""Round 39: FOLLOW the ETH vs BTC divergence (round 38 with the side flipped; mirror + fresh settings).

Plan: results/ROUND39_PLAN.md (post-hoc idea, see its honesty note)
    python tools/round39.py trade      -> results/round39/<tag>/trades.pkl   (R28_SPX=1.5 / R27_MODE=net for the checks)
    python tools/round39.py report     -> results/round39/results.txt
"""
from __future__ import annotations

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
import round31 as R31  # noqa: E402

R30, R29, R28 = R31.R30, R31.R29, R31.R28
OUT = ROOT / "results/round39"
PER, TAG = R28.PER, R28.TAG
SETS = [(2.0, "10d"), (2.5, "10d"), (2.0, "30d"), (2.5, "30d"), (1.5, "5d"), (3.0, "5d"), (1.5, "20d"), (3.0, "20d")]
LBS = {"5d": 120, "10d": 240, "20d": 480, "30d": 720}
FRESH = {(1.5, "5d"), (3.0, "5d"), (1.5, "20d"), (3.0, "20d")}
NR = 20
DAY = np.timedelta64(1, "D")
MIN = np.timedelta64(1, "m")
HOUR = np.timedelta64(1, "h")


def entry_px(m, j, d):
    return m.o[j] + (m.sp[j] if d > 0 else 0.0)


def exit_px(m, j, d):
    return m.o[j] + (m.sp[j] if d < 0 else 0.0)


def leg_ret(m, j0, j1, d, w):
    p0, p1 = entry_px(m, j0, d), exit_px(m, j1, d)
    return w * (d * (p1 / p0 - 1) + m.swap(j0, j1, d, p0) / p0)


def trade():
    t0 = time.time()
    E, B = R29.Mkt("ETHUSD"), R29.Mkt("BTCUSD")
    HE, HB = R31.load_h("ETHUSD"), R31.load_h("BTCUSD")
    df = pd.merge(pd.DataFrame({"tc": HE["tc"], "e": HE["bc"]}), pd.DataFrame({"tc": HB["tc"], "b": HB["bc"]}), on="tc")
    tc = df["tc"].to_numpy().astype("datetime64[ns]")
    le, lb = np.log(df["e"].to_numpy()), np.log(df["b"].to_numpy())
    re, rb = np.diff(le, prepend=np.nan), np.diff(lb, prepend=np.nan)
    jE, jB = np.searchsorted(E.t, tc), np.searchsorted(B.t, tc)
    okj = (jE < E.n - 1) & (jB < B.n - 1)
    okj[okj] &= (E.t[jE[okj]] - tc[okj] <= 5 * MIN) & (B.t[jB[okj]] - tc[okj] <= 5 * MIN)
    res, rand = {}, {}
    rng = np.random.default_rng(39)
    b0, b1 = (np.datetime64(x) for x in PER["BUILD"])
    pos_of = {t: i for i, t in enumerate(tc.tolist())}
    for lname, L in LBS.items():
        cov_r = pd.Series(re).rolling(L).cov(pd.Series(rb)).shift(1).to_numpy()
        var_r = pd.Series(rb).rolling(L).var().shift(1).to_numpy()
        beta = cov_r / var_r
        me, mb = pd.Series(le).rolling(L).mean().to_numpy(), pd.Series(lb).rolling(L).mean().to_numpy()
        ve, vb = pd.Series(le).rolling(L).var().to_numpy(), pd.Series(lb).rolling(L).var().to_numpy()
        cv = pd.Series(le).rolling(L).cov(pd.Series(lb)).to_numpy()
        sd = np.sqrt(np.maximum(ve + beta ** 2 * vb - 2 * beta * cv, 0))
        z = ((le - beta * lb) - (me - beta * mb)) / sd
        ok = okj & np.isfinite(z) & (sd > 0) & (tc >= np.datetime64("2017-01-01")) & np.isfinite(beta) & (beta > 0)
        for Z in [z_ for z_, l_ in SETS if l_ == lname]:
            key = (f"Z{Z:g}", lname)
            tr, rd = [], []
            i = 0
            n = len(tc)
            while i < n:
                if not ok[i] or abs(z[i]) < Z:
                    i += 1
                    continue
                d = 1 if z[i] > 0 else -1                           # side of the ETH leg: FOLLOW the divergence
                bt, s0 = beta[i], sd[i]
                k = i + 1
                while k < n:
                    if okj[k] and np.isfinite(z[k]) and ((z[k] * np.sign(z[i]) <= 0) or (abs(z[k]) >= 4 and np.sign(z[k]) == np.sign(z[i]))
                                                         or tc[k] >= tc[i] + 10 * DAY):
                        break
                    k += 1
                if k >= n:
                    break
                r = (leg_ret(E, jE[i], jE[k], d, 1.0) + leg_ret(B, jB[i], jB[k], -d, bt)) / (2 * s0)
                tr.append((tc[i], tc[i], d, r, tc[k], bt))
                if TAG == "today" and b0 <= tc[i] < b1:
                    vals = np.full(NR, np.nan)
                    hold = tc[k] - tc[i]
                    for q in range(NR):
                        for _ in range(6):
                            off = int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1)
                            a = pos_of.get((tc[i] + off * DAY).tolist())
                            if a is None or not ok[a]:
                                continue
                            c = int(np.searchsorted(tc, tc[a] + hold))
                            if c >= n or not okj[c]:
                                continue
                            vals[q] = (leg_ret(E, jE[a], jE[c], d, 1.0) + leg_ret(B, jB[a], jB[c], -d, beta[a])) / (2 * sd[a])
                            break
                    rd.append(vals)
                else:
                    rd.append(None)
                i = k + 1
            res[key], rand[key] = tr, rd
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / "trades.pkl", "wb") as f:
        pickle.dump({"res": res, "rand": rand}, f)
    print(f"[{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k[0]}/{k[1]} {len(v)}" for k, v in res.items()), flush=True)


def report():
    pst = R28.pst
    rng = np.random.default_rng(390)
    D = {t: pickle.load(open(OUT / t / "trades.pkl", "rb")) for t in ("today", "today_x1.5", "net") if (OUT / t / "trades.pkl").exists()}
    L = ["Round 39: FOLLOW the ETH vs BTC divergence (plan: results/ROUND39_PLAN.md; post-hoc idea). Today's XM costs; 1R = a 2-standard-deviation "
         "move of the spread against the trade; $ = R x $33.", ""]

    def f(st, k, fmt):
        return format(st[k], fmt) if st.get("n", 0) >= 3 and k in st else "-"

    def arr(tag, key):
        tr = D[tag]["res"][key]
        return np.array([x[0] for x in tr], "datetime64[ns]"), np.array([x[3] for x in tr], float)

    npass = 0
    for key in D["today"]["res"]:
        T, R = arr("today", key)
        RD = D["today"]["rand"][key]
        st = {p: pst(T, R, *PER[p]) for p in PER}
        Tx, Rx = arr("today_x1.5", key)
        Tn, Rn = arr("net", key) if "net" in D else (T, R * np.nan)
        xb, xc, old = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"]), pst(Tn, Rn, *PER["BUILD"])
        idx = [i for i in range(len(RD)) if RD[i] is not None]
        beat = ravg = np.nan
        if len(idx) >= 3:
            Aa = np.array([RD[i] for i in idx])
            draws = np.array([np.nanmean(Aa[np.arange(len(Aa)), rng.integers(0, NR, len(Aa))]) for _ in range(200)])
            beat, ravg = float((draws < R[idx].mean()).mean()), float(np.nanmean(draws))
        Bs, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = (Bs["n"] >= 100 and Bs["avg"] >= 0.10 and Bs["td"] >= 2.0 and Bs["yrs_up"] >= 4 and beat >= 0.95) if Bs["n"] >= 3 else False
        g2 = g1 and C["n"] >= 3 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E["n"] >= 3 and E["avg"] > 0 and E["usd_mo"] > 0
        npass += g3
        fresh = (float(key[0][1:]), key[1]) in FRESH
        L.append(f"   {'FRESH ' if fresh else 'mirror'} {key[0]:5s} lookback {key[1]:4s}: {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; "
                 f"random copies {ravg:+.3f}R (beat {beat:.0%}); x1.5 2017-22 {f(xb, 'avg', '+.3f')} / 2023-24 {f(xc, 'avg', '+.3f')}; "
                 f"old spreads 2017-22 {f(old, 'avg', '+.3f')}")
        for p in PER:
            s = st[p]
            L.append(f"        {p}: {f(s, 'n', 'd')} trades, win {f(s, 'win', '.0%')}, avg {f(s, 'avg', '+.3f')}R, "
                     f"${f(s, 'usd_mo', '+.0f')}/month, t {f(s, 'td', '.2f')}, years up {s.get('yrs_up', 0)}/{s.get('yrs', 0)}, "
                     f"worst drop ${s.get('dd', 0):,.0f}")
    L.append("")
    L.append(f"Summary: {npass} of {len(D['today']['res'])} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    trade() if sys.argv[1] == "trade" else report()
