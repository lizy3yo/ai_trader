"""Round 65: 200-day bull / bear switch for the crypto second leg (long filter, short standalone).

Plan (written before any result): results/ROUND65_PLAN.md
    python tools/round65.py     -> results/round65/results.txt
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
import round28 as R28  # noqa: E402
import round30 as R30  # noqa: E402

OUT = ROOT / "results/round65"
PER = R28.PER
SYMS = ["BTCUSD", "ETHUSD"]
MIN = pd.Timedelta(minutes=1)


def regime():
    out = {}
    for s in SYMS:
        h = pickle.load(open(ROOT / f"results/round31/hourly_{s}.pkl", "rb"))
        tc = pd.DatetimeIndex(np.asarray(h["tc"]))
        d = pd.Series(np.asarray(h["bc"], float), index=tc).groupby((tc - MIN).normalize()).last()
        out[s] = (d.index.to_numpy(), (d > d.rolling(200).mean()).to_numpy(), d.rolling(200).mean().notna().to_numpy())
    return out


def bull_at(reg, s, T):
    days, up, ok = reg[s]
    k = np.searchsorted(days, (pd.DatetimeIndex(T) - MIN).normalize().to_numpy(), side="left") - 1
    good = (k >= 0) & ok[np.maximum(k, 0)]
    return np.where(good, up[np.maximum(k, 0)], np.nan)


def trades(kind, tag):
    rows = []
    for s in SYMS:
        if kind == "LONG-30m":
            tr = pickle.load(open(ROOT / f"results/round53/{tag}/sl_{s}.pkl", "rb"))["res"]["SECOND-30M"]
        elif kind == "LONG-2h":
            tr = pickle.load(open(ROOT / f"results/round51/{tag}/trades.pkl", "rb"))[s]["res"][2]
        elif kind == "SHORT-30m":
            tr = pickle.load(open(ROOT / f"results/round57/{tag}/sl_{s}.pkl", "rb"))["res"][30]
        else:
            tr = pickle.load(open(ROOT / f"results/round52/{tag}/sl_{s}.pkl", "rb"))["res"][(-1, 2)]
        rows += [(s, np.datetime64(x[0], "ns"), x[3]) for x in tr]
    df = pd.DataFrame(rows, columns=["sym", "T", "R"]).sort_values("T").reset_index(drop=True)
    df["per"] = R30.period(df["T"].to_numpy().astype("datetime64[ns]"))
    return df


def tag_regime(df, reg):
    df["bull"] = np.nan
    for s, q in df.groupby("sym"):
        df.loc[q.index, "bull"] = bull_at(reg, s, q["T"].to_numpy())
    return df


def main():
    pst = R28.pst
    rng = np.random.default_rng(65)
    OUT.mkdir(parents=True, exist_ok=True)
    reg = regime()
    L = ["Round 65: 200-day bull / bear switch for the crypto second leg (plan: results/ROUND65_PLAN.md). Today's XM costs; $ = R x $33.", ""]
    npass = 0
    for kind in ("LONG-30m", "LONG-2h"):
        df, dx = tag_regime(trades(kind, "today"), reg), tag_regime(trades(kind, "today_x1.5"), reg)
        ok_all, parts = True, []
        for p in ("BUILD", "CHECK", "EXAM"):
            q = df[(df.per == p) & df.bull.notna()]
            k = (q.bull == 1).to_numpy()
            R = q.R.to_numpy()
            Rk, Rr = R[k], R[~k]
            draws = np.array([R[rng.choice(len(q), k.sum(), replace=False)].mean() for _ in range(1000)])
            beat = float((draws < Rk.mean()).mean())
            a, b = PER[p]
            T = q["T"].to_numpy().astype("datetime64[ns]")
            sa, sk = pst(T, R, a, b), pst(T[k], Rk, a, b)
            scaled = sk["usd_mo"] * (sa["dd"] / sk["dd"]) if sk.get("dd", 0) < 0 else np.inf
            qx = dx[(dx.per == p) & dx.bull.notna()]
            kx = (qx.bull == 1).to_numpy()
            c4 = qx.R.to_numpy()[kx].mean() > qx.R.to_numpy()[~kx].mean() if (~kx).sum() >= 3 else False
            rr = Rr.mean() if len(Rr) else np.nan
            if p == "BUILD":
                ok = len(Rr) == 0 or Rk.mean() >= rr
            else:
                ok = len(Rr) >= 3 and Rk.mean() > rr and beat >= 0.95 and scaled >= sa["usd_mo"] and c4
            ok_all = ok_all and ok
            parts.append(f"{p}: kept (bull) {k.sum()} of {len(q)} avg {Rk.mean():+.3f}R vs removed (bear) {rr:+.3f}R ({len(Rr)} trades), random "
                         f"{draws.mean():+.3f}R (beat {beat:.0%}); $/month all {sa['usd_mo']:+.0f} -> kept {sk['usd_mo']:+.0f} (at equal drop "
                         f"{scaled:+.0f}); drop {sa['dd']:,.0f} -> {sk['dd']:,.0f}; x1.5 ok {c4} -> {'ok' if ok else 'no'}")
        npass += ok_all
        L.append(f"   {kind} with LONG-BULL filter: {'PASS' if ok_all else 'fail'}")
        L += [f"      {x}" for x in parts]
    for kind in ("SHORT-30m", "SHORT-2h"):
        df, dx = tag_regime(trades(kind, "today"), reg), tag_regime(trades(kind, "today_x1.5"), reg)
        q, qx = df[df.bull == 0], dx[dx.bull == 0]
        T, R = q["T"].to_numpy().astype("datetime64[ns]"), q.R.to_numpy()
        Tx, Rx = qx["T"].to_numpy().astype("datetime64[ns]"), qx.R.to_numpy()
        st = {p: pst(T, R, *PER[p]) for p in PER}
        xb, xc = pst(Tx, Rx, *PER["BUILD"]), pst(Tx, Rx, *PER["CHECK"])
        mk_pos = sum(1 for s in SYMS if pst(T[q.sym.to_numpy() == s], R[q.sym.to_numpy() == s], *PER["BUILD"]).get("avg", -1) > 0)
        B, C, E = st["BUILD"], st["CHECK"], st["EXAM"]
        g1 = B.get("n", 0) >= 50 and B["avg"] >= 0.10 and B["td"] >= 2.0 and B["yrs_up"] >= 4 and mk_pos == 2
        g2 = g1 and C.get("n", 0) >= 3 and C["avg"] > 0 and C["td"] >= 1.0 and xb.get("avg", -1) > 0 and xc.get("avg", -1) > 0
        g3 = g2 and E.get("n", 0) >= 3 and E["avg"] > 0
        npass += g3
        L.append(f"   {kind} only in bear phases (standalone): {'PASS' if g3 else ('pass 1-2' if g2 else ('pass 1' if g1 else 'fail'))}; "
                 f"coins up {mk_pos}/2; x1.5 {xb.get('avg', np.nan):+.3f} / {xc.get('avg', np.nan):+.3f}")
        for p in PER:
            s = st[p]
            if s.get("n", 0) >= 3:
                L.append(f"      {p}: {s['n']} trades, win {s['win']:.0%}, avg {s['avg']:+.3f}R, ${s['usd_mo']:+.0f}/month, t {s['td']:.2f}, "
                         f"years up {s['yrs_up']}/{s['yrs']}, worst drop ${s['dd']:,.0f}")
            else:
                L.append(f"      {p}: {s.get('n', 0)} trades")
    L.append("")
    L.append(f"Summary: {npass} of 4 pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
