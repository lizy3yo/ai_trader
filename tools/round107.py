"""Round 107: call the news direction BEFORE the release (persistence, data flow, forecast vs previous, price lean).

Plan (written before any result): results/ROUND107_PLAN.md
    python tools/round107.py   -> results/round107/results.txt
Today's XM costs (round 27 "today") and 1.5 x spread; stops on the minute path. Live bots untouched.
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round106 as N  # noqa: E402

OUT = R.ROOT / "results/round107"
OUT.mkdir(parents=True, exist_ok=True)
PREDS = ("P1", "P2", "P3", "P4", "P5", "P6")
PNAME = {"P1": "last surprise repeats", "P2": "7-day data flow", "P3": "forecast vs previous", "P4": "price lean, follow",
         "P5": "price lean, fade", "P6": "vote P1+P2+P3"}
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def events():
    d = pd.read_csv(R.ROOT / "data/forecasts/ff_hf_cache.csv", usecols=["DateTime", "Currency", "Impact", "Event", "Actual",
                                                                        "Forecast", "Previous", "Detail"])
    d = d[(d.Impact == "High Impact Expected") & d.Currency.isin(N.CCY)].copy()
    eff = d.Detail.str.extract(r"Usual Effect: ([^|;]*)")[0].fillna("")
    d["sgn"] = np.where(eff.str.contains("less than"), -1.0, np.where(eff.str.contains("No consistent"), 0.0, 1.0))
    d["date"] = pd.to_datetime(d.DateTime.str[:10])
    d = d[["date", "Currency", "Event", "sgn", "Actual", "Forecast", "Previous"]]
    for c in ("Actual", "Forecast", "Previous"):
        d[c] = d[c].map(N.num)
    u = pd.read_csv(R.ROOT / "data/forecasts/usd_surprises.csv", parse_dates=["date"])
    u = u[u.date > pd.Timestamp("2025-04-07")]
    u = pd.DataFrame({"date": u.date, "Currency": "USD", "Event": u.series, "sgn": 1.0, "Actual": u.actual,
                      "Forecast": u.forecast, "Previous": u.previous})
    d = pd.concat([d, u], ignore_index=True)
    d = d[(d.sgn != 0) & np.isfinite(d.Actual) & np.isfinite(d.Forecast)].sort_values("date", kind="stable")
    d["s"] = d.Actual - d.Forecast
    g = d.groupby(["Currency", "Event"])
    sd = g.s.transform(lambda x: x.abs().rolling(24, min_periods=6).median().shift(1))
    d["z"] = np.clip(d.s / sd.where(sd > 0), -3, 3) * d.sgn
    d = d[(g.cumcount() >= 6) & np.isfinite(d.z)].copy()
    g = d.groupby(["Currency", "Event"])
    d["P1"] = np.sign(g.z.shift(1).fillna(0))
    d["P3"] = np.sign((d.Previous - d.Forecast).fillna(0)) * d.sgn
    S, _ = N.surprises()
    known = (d.date - pd.Timedelta(days=1) + pd.Timedelta(hours=17)).to_numpy("datetime64[ns]")
    d["P2"] = [np.sign(N.cscore(S, c, t, 7)) for c, t in zip(d.Currency, known)]
    return d.reset_index(drop=True)


def task(args):
    sym, days = args
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, "D")
    C, cut, nb, A = B["C"], B["cut"], B["nb"], B["atr"]
    lab = (B["t"] + np.timedelta64(7, "h")).astype("datetime64[D]")
    pos = {np.datetime64(x, "D"): i for i, x in enumerate(lab)}
    rows = []
    for date, sc in days.items():
        k = pos.get(np.datetime64(date, "D"))
        if k is None or k < 260 or k + 1 >= nb or not np.isfinite(A[k - 1]):
            continue
        kk = k - 1
        lean = np.sign(C[kk] - C[kk - 5])
        sc = dict(sc, P4=lean, P5=-lean)
        j, end = int(cut[k]), int(cut[k + 1])
        cache = {}
        for p in PREDS:
            d = int(np.sign(sc.get(p, 0)))
            if d == 0:
                continue
            if d not in cache:
                cache[d] = (R.sim(m, j, end, d, 3 * A[kk], None, 1.0, False)[0],
                            R.sim(m, j, end, d, 3 * A[kk], None, 1.5, False)[0],
                            (m.c[end - 1] - m.o[j]) * d / A[kk])
            rows.append((sym, p, B["t"][kk], kk, d, *cache[d], 1))
    print(f"  {sym}: {len(rows)} rows", flush=True)
    return rows


def main():
    ev = events()
    say("Round 107: call the news direction BEFORE the release - today's XM costs, $ = R x $33 a trade")
    say(f"High-impact releases used: {len(ev):,} ({ev.date.min():%Y-%m-%d} -> {ev.date.max():%Y-%m-%d}); "
        "trade = in at 17:00 NY the evening before, out at 17:00 NY on release day")
    say()
    say("=================== can we guess the surprise sign beforehand? (hit rate when the guess is not zero)")
    ev["per"] = ev.date.map(R.per_of)
    for p in ("P1", "P2", "P3"):
        line = []
        for per in R.PER:
            x = ev[(ev.per == per) & (ev[p] != 0) & (ev.z != 0)]
            hit = (np.sign(x.z) == x[p]).mean()
            n = len(x)
            line.append(f"{per[:1]} {100 * hit:4.1f}% of {n:5d} (t {(hit - 0.5) / np.sqrt(0.25 / max(n, 1)):+4.1f})")
        say(f"  {p} {PNAME[p]:22} " + " | ".join(line))
    say()
    day = {}
    for (date, c), g in ev.groupby(["date", "Currency"]):
        v = {p: g[p].sum() for p in ("P1", "P2", "P3")}
        v["P6"] = np.sign(v["P1"]) + np.sign(v["P2"]) + np.sign(v["P3"])
        day.setdefault(date, {})[c] = v
    jobs = []
    for sym, (base, quote) in N.LEGS.items():
        days = {}
        for date, cc in day.items():
            if (base not in cc) and (quote not in cc):
                continue
            sc = {p: (cc.get(base, {}).get(p, 0) if base else 0) - cc.get(quote, {}).get(p, 0) for p in ("P1", "P2", "P3", "P6")}
            days[date] = sc
        jobs.append((sym, days))
    with Pool(4) as pool:
        rows = [r for part in pool.map(task, jobs) for r in part]
    df = pd.DataFrame(rows, columns=["sym", "cfg", "t", "k", "d", "R1", "R15", "mv", "hb"])
    df["per"] = df.t.map(R.per_of)
    df = df[df.per.notna()].reset_index(drop=True)
    df["grp"] = df.sym.map(N.GRP)
    df.to_pickle(OUT / "trades.pkl")
    surv = []
    for grp in ("FX", "GOLD"):
        say(f"=================== {grp} (release-day move in the predicted direction, in daily-ATR units, before costs: mv)")
        G = df[df.grp == grp]
        for p in PREDS:
            g = G[G.cfg == p]
            r = {q: R.st_(g[g.per == q].R1) for q in R.PER}
            r15 = {q: R.st_(g[g.per == q].R15)[1] for q in R.PER}
            ok = (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0
                  and r15["BUILD"] > 0 and r15["CHECK"] > 0)
            say(f"  {p} {PNAME[p]:22} | " + " | ".join(
                f"{q[:1]} n {r[q][0]:4d} win {r[q][3]:3.0f}% ${r[q][1] * R.DOL:+5.2f}/tr t{r[q][2]:+5.1f} "
                f"mv {g[g.per == q].mv.mean():+.3f}" for q in R.PER) + f" {'GATE' if ok else ''}")
            if ok:
                surv.append((grp, p, g))
        say()
    say(f"=================== random control for the {len(surv)} gate passes")
    for grp, p, g in surv:
        args = [(sym, "D", "-", "P", "-", list(zip(gs.k, gs.d, gs.hb)), 200, 107 + i)
                for i, sym in enumerate(N.LEGS) if N.GRP[sym] == grp and len(gs := g[g.sym == sym])]
        with Pool(4) as pool:
            parts = dict(pool.map(R.rand_task, args))
        beats = []
        for pset in (("BUILD",), ("CHECK", "EXAM")):
            act, rnd = [], []
            for sym, res in parts.items():
                gs = g[g.sym == sym]
                msk = gs.per.isin(pset).to_numpy()
                act.append(gs.R1.to_numpy()[msk])
                rnd.append(res[:, msk])
            act, rnd = np.concatenate(act), np.concatenate(rnd, axis=1)
            beats.append((np.nanmean(act) > np.nanmean(rnd, axis=1)).mean() * 100)
        say(f"  {grp} {p}: beats random {beats[0]:.0f}% (B) / {beats[1]:.0f}% (C+E) -> "
            f"{'PASS' if min(beats) >= 90 and (g[g.per == 'EXAM'].R1.mean() > 0) else 'fail'}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
