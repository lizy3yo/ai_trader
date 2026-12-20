"""Round 106: economic-surprise momentum (news fundamentals) + technical confluence, weekly, FX majors + gold.

Plan (written before any result): results/ROUND106_PLAN.md
    python tools/round106.py   -> results/round106/results.txt
Today's XM costs (round 27 "today") and 1.5 x spread; stops on the minute path. Live bots untouched.
"""
from __future__ import annotations

import re
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round99b as K  # noqa: E402
import round105 as Z  # noqa: E402

OUT = R.ROOT / "results/round106"
OUT.mkdir(parents=True, exist_ok=True)
CCY = ("USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD")
LEGS = {"EURUSD": ("EUR", "USD"), "GBPUSD": ("GBP", "USD"), "USDJPY": ("USD", "JPY"), "USDCHF": ("USD", "CHF"),
        "USDCAD": ("USD", "CAD"), "AUDUSD": ("AUD", "USD"), "NZDUSD": ("NZD", "USD"), "GOLD": (None, "USD")}
GRP = {s: ("GOLD" if s == "GOLD" else "FX") for s in LEGS}
WINS = (30, 60, 90)
DATA_END = np.datetime64("2025-04-07")
PER = {"BUILD": R.PER["BUILD"], "CHECK": R.PER["CHECK"]}
L = []
MULT = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}


def say(s=""):
    print(s, flush=True)
    L.append(s)


def num(s):
    if not isinstance(s, str):
        return np.nan
    s = s.strip().replace(",", "").replace("<", "").replace(">", "").replace("%", "")
    m = re.fullmatch(r"(-?\d*\.?\d+)([KMBT]?)", s)
    return float(m.group(1)) * MULT.get(m.group(2), 1.0) if m else np.nan


def surprises():
    d = pd.read_csv(R.ROOT / "data/forecasts/ff_hf_cache.csv", usecols=["DateTime", "Currency", "Impact", "Event",
                                                                        "Actual", "Forecast", "Detail"])
    d = d[d.Impact.str.startswith(("High", "Medium")) & d.Currency.isin(CCY)].copy()
    eff = d.Detail.str.extract(r"Usual Effect: ([^|;]*)")[0].fillna("")
    d["sgn"] = np.where(eff.str.contains("less than"), -1.0, np.where(eff.str.contains("No consistent"), 0.0, 1.0))
    d["s"] = d.Actual.map(num) - d.Forecast.map(num)
    d = d[np.isfinite(d.s) & (d.sgn != 0)]
    # the date part is the release date; the clock part is unreliable -> known at 17:00 New York that day
    d["t"] = pd.to_datetime(d.DateTime.str[:10]) + pd.Timedelta(hours=17)
    d = d.sort_values("t", kind="stable")
    sd = d.groupby(["Currency", "Event"]).s.transform(lambda x: x.abs().rolling(24, min_periods=6).median().shift(1))
    cnt = d.groupby(["Currency", "Event"]).cumcount()
    d["z"] = np.clip(d.s / sd.where(sd > 0), -3, 3) * d.sgn
    d = d[(cnt >= 6) & np.isfinite(d.z)]
    return {c: (d[d.Currency == c].t.to_numpy("datetime64[ns]"), np.r_[0.0, np.cumsum(d[d.Currency == c].z.to_numpy())])
            for c in CCY}, d


def cscore(S, c, t, n):
    tt, cs = S[c]
    a = np.searchsorted(tt, t - np.timedelta64(n, "D"))
    b = np.searchsorted(tt, t, "right")
    return cs[b] - cs[a]


def task(sym):
    S, _ = surprises()
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, "D")
    C, cut, nb, A = B["C"], B["cut"], B["nb"], B["atr"]
    tclose = np.r_[B["t"][1:], np.datetime64("2100-01-01")].astype("datetime64[ns]")
    day = (tclose.astype("datetime64[ns]") + np.timedelta64(7, "h")).astype("datetime64[D]")
    fri = np.flatnonzero((pd.DatetimeIndex(day).weekday == 4) & (np.arange(nb) >= 250) & (np.arange(nb) < nb - 1))
    e50 = pd.Series(C).ewm(span=50, adjust=False).mean().to_numpy()
    m20 = C - np.r_[np.full(20, np.nan), C[:-20]]
    base, quote = LEGS[sym]
    rows = []
    hist = {n: [] for n in WINS}
    for i, k in enumerate(fri):
        k2 = int(fri[i + 1]) if i + 1 < len(fri) else nb - 1
        if not np.isfinite(A[k]) or A[k] <= 0:
            continue
        j = int(cut[k + 1])
        eod = k2 + 1 >= nb
        end = m.n - 1 if eod else int(cut[k2 + 1])
        cache = {}

        def go(d):
            if d not in cache:
                cache[d] = (R.sim(m, j, end, d, 3 * A[k], None, 1.0, eod)[0], R.sim(m, j, end, d, 3 * A[k], None, 1.5, eod)[0])
            return cache[d]
        for name, d in (("TECH50", np.sign(C[k] - e50[k])), ("TECH20", np.sign(m20[k]))):
            if d != 0 and np.isfinite(d):
                rows.append((sym, name, B["t"][k], k, int(d), *go(int(d)), k2 - k))
        if tclose[k] > DATA_END:
            continue
        for n in WINS:
            sc = (cscore(S, base, tclose[k], n) if base else 0.0) - cscore(S, quote, tclose[k], n)
            strong = len(hist[n]) >= 26 and abs(sc) >= np.median(hist[n])
            hist[n].append(abs(sc))
            if sc == 0:
                continue
            d = int(np.sign(sc))
            for tname, tok in (("T0", True), ("T1", strong)):
                if not tok:
                    continue
                for cname, cok in (("C0", True), ("C1", d * (C[k] - e50[k]) > 0), ("C2", d * m20[k] > 0)):
                    if cok:
                        rows.append((sym, f"N{n} {tname} {cname}", B["t"][k], k, d, *go(d), k2 - k))
    print(f"  {sym}: {len(rows)} rows", flush=True)
    return rows


def per_of(t):
    t = pd.Timestamp(t)
    for k, (a, b) in PER.items():
        if pd.Timestamp(a) <= t < pd.Timestamp(b):
            return k
    return None


def main():
    _, ev = surprises()
    say("Round 106: news fundamentals (economic-surprise momentum) + technicals, weekly hold, FX majors + gold")
    say(f"Surprise events used: {len(ev):,} ({ev.t.min():%Y-%m-%d} -> {ev.t.max():%Y-%m-%d}); by currency: "
        + ", ".join(f"{c} {n}" for c, n in ev.Currency.value_counts().items()))
    nfp = ev[ev.Event == "Non-Farm Employment Change"].t
    say(f"Date check: NFP release weekday counts: {nfp.dt.day_name().value_counts().head(3).to_dict()}")
    say("$ = R x $33 a trade; B = 2017-22, C = 2023-24 (no forecast data after 2025-04-07, EXAM later)")
    say()
    with Pool(4) as p:
        rows = [r for part in p.map(task, list(LEGS)) for r in part]
    df = pd.DataFrame(rows, columns=["sym", "cfg", "t", "k", "d", "R1", "R15", "hb"])
    df["per"] = df.t.map(per_of)
    df = df[df.per.notna()].reset_index(drop=True)
    df["grp"] = df.sym.map(GRP)
    df.to_pickle(OUT / "trades.pkl")
    surv = []
    for grp in ("FX", "GOLD"):
        G = df[df.grp == grp]
        ctrl = {c: G[(G.cfg == c) & (G.per == "BUILD")].R1.mean() for c in ("TECH50", "TECH20")}
        say(f"=================== {grp}")
        for cfg, g in sorted(G.groupby("cfg"), key=lambda z: (z[0].startswith("TECH"), z[0])):
            r = {p: R.st_(g[g.per == p].R1) for p in PER}
            r15 = {p: R.st_(g[g.per == p].R15)[1] for p in PER}
            ok = (not cfg.startswith("TECH") and r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2
                  and r["CHECK"][1] > 0 and all(r15[p] > 0 for p in PER) and r["BUILD"][1] > max(ctrl.values()))
            say(f"  {cfg:12} | " + " | ".join(
                f"{p[:1]} n {r[p][0]:4d} win {r[p][3]:3.0f}% {r[p][1]:+.3f}R t{r[p][2]:+5.1f} ${r[p][1] * R.DOL:+6.2f}/tr "
                f"${g[g.per == p].R1.sum() * R.DOL / R.WEEKS[p]:+6.1f}/wk" for p in PER)
                + f" | 1.5x {r15['BUILD']:+.3f} {r15['CHECK']:+.3f} {'GATE' if ok else ''}")
            if ok:
                surv.append((grp, cfg, g))
        say()
    say("=================== per pair, news versions pooled ($ a trade B / C)")
    N = df[~df.cfg.str.startswith("TECH")]
    for sym in LEGS:
        S = N[N.sym == sym]
        say(f"  {sym:7} " + "  ".join(f"{p[:1]} ${S[S.per == p].R1.mean() * R.DOL:+6.2f} (n {(S.per == p).sum()})" for p in PER))
    say()
    say(f"=================== random control for the {len(surv)} gate passes")
    for grp, cfg, g in surv:
        args = [(sym, "D", "-", "P", "-", list(zip(gs.k, gs.d, gs.hb)), 200, 106 + i)
                for i, sym in enumerate(LEGS) if GRP[sym] == grp and len(gs := g[g.sym == sym])]
        with Pool(4) as pool:
            parts = dict(pool.map(R.rand_task, args))
        beats = []
        for pset in (("BUILD",), ("CHECK",)):
            act, rnd = [], []
            for sym, res in parts.items():
                gs = g[g.sym == sym]
                msk = gs.per.isin(pset).to_numpy()
                act.append(gs.R1.to_numpy()[msk])
                rnd.append(res[:, msk])
            act, rnd = np.concatenate(act), np.concatenate(rnd, axis=1)
            beats.append((np.nanmean(act) > np.nanmean(rnd, axis=1)).mean() * 100)
        verdict = "PASS -> needs the 2025-26 exam" if min(beats) >= 90 else "fail"
        if verdict.startswith("PASS") and grp == "GOLD":
            m = R.R28.Mkt("GOLD")
            B = R.make_bars(m, "D")
            rws = [("GOLD", t, d, r, t, B["t"][min(k + hb + 1, B["nb"] - 1)]) for t, d, r, k, hb in zip(g.t, g.d, g.R1, g.k, g.hb)]
            base = K.frame(Z.goldbot())
            kw, res, adds = Z.adds_money(base, rws)
            verdict += f"; with gold bot B ${res[0]:+.1f} C ${res[1]:+.1f} vs ${kw['BUILD'][0]:+.1f} ${kw['CHECK'][0]:+.1f}" \
                       f" a week -> {'adds money' if res[0] > kw['BUILD'][0] and res[1] > kw['CHECK'][0] else 'does not add'}"
        say(f"  {grp} {cfg}: beats random {beats[0]:.0f}% (B) / {beats[1]:.0f}% (C) -> {verdict}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
