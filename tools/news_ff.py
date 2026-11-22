"""News with ForexFactory, all high-impact events (2026-11-22), plan results/DEEP_DIVE_PLAN.md part B.

  python tools/news_ff.py       -> results/news/summary_ff.txt
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402

OUT = ROOT / "results/news"
M15_START, EXAM, END = pd.Timestamp("2022-08-15"), pd.Timestamp("2024-07-01"), pd.Timestamp("2025-04-08")
PAIR = {"EUR": ("EURUSD", 1), "GBP": ("GBPUSD", 1), "AUD": ("AUDUSD", 1), "NZD": ("NZDUSD", 1),
        "CAD": ("USDCAD", -1), "JPY": ("USDJPY", -1), "CHF": ("USDCHF", -1)}
USD_TRADES = {"EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1, "NZDUSD": -1, "USDJPY": 1, "USDCHF": 1, "USDCAD": 1, "GOLD": -1}
LINES: list[str] = []


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


def num(s):
    if pd.isna(s):
        return np.nan
    s = str(s).strip().replace(",", "").replace("%", "")
    mult = 1.0
    if s and s[-1] in "KMBT":
        mult = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}[s[-1]]
        s = s[:-1]
    s = s.replace("<", "").replace(">", "").strip()
    try:
        return float(s) * mult
    except ValueError:
        return np.nan


def load_events():
    d = pd.read_csv(ROOT / "data/forecasts/ff_hf_cache.csv")
    d = d[(d.Impact == "High Impact Expected") & d.Currency.isin(list(PAIR) + ["USD"])]
    d["raw"] = pd.to_datetime(d.DateTime.str[:10])
    d = d[(d.raw >= "2016-01-01") & (d.raw < END)]
    d["act"], d["fc"] = d.Actual.map(num), d.Forecast.map(num)
    d = d.dropna(subset=["act", "fc"])
    det = d.Detail.fillna("").str.lower()
    good_hi = det.str.contains(r"'actual' greater than 'forecast' is good")
    good_lo = det.str.contains(r"'actual' less than 'forecast' is good")
    d["good"] = np.where(good_hi, 1, np.where(good_lo, -1, 0))
    d = d[d.good != 0]
    d["sur"] = d.act - d.fc
    d["key"] = d.Currency + " | " + d.Event
    sc = d[d.raw < EXAM].groupby("key").sur.apply(lambda v: 1.4826 * (v - v.median()).abs().median() or v.std())
    d["z"] = d.sur / d.key.map(sc)
    d["cur_dir"] = np.sign(d.z) * d.good                       # +1 = good for the event's currency
    return d[np.isfinite(d.z)]


def release_slots(D, bars):
    """Release slot per event name: offset (minutes from raw date 00:00 NY) with the largest average M15
    range/ATR across its dates in the M15 era; one fixed slot per event (per Tehran-offset group)."""
    slots = {}
    D = D[(D.raw >= M15_START)]
    for (key, grp_off), g in D.groupby(["key", D.DateTime.str[-6:]]):
        cur = key.split(" | ")[0]
        mk = "EURUSD" if cur == "USD" else PAIR[cur][0]
        B, idx = bars[mk]
        prof = {}
        for day in g.raw.unique():
            day = pd.Timestamp(day)
            lo, hi = idx.searchsorted(day - pd.Timedelta(hours=24)), idx.searchsorted(day + pd.Timedelta(hours=24))
            if hi - lo < 50:
                continue
            seg = slice(lo, hi)
            r = (B["h"][seg] - B["l"][seg]) / B["atr"][seg]
            off = ((idx[seg] - day) / pd.Timedelta(minutes=1)).astype(int)
            for o_, v in zip(off, r):
                if np.isfinite(v):
                    prof.setdefault(o_, []).append(v)
        if not prof:
            continue
        s = pd.Series({k: np.mean(v) for k, v in prof.items() if len(v) >= max(3, 0.6 * g.raw.nunique())})
        if len(s) < 20:
            continue
        best = int(s.idxmax())
        slots[(key, grp_off)] = (best, s.max() / s.median(), g.raw.nunique())
    return slots


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    D = load_events()
    say(f"ForexFactory high-impact events with actual + forecast + direction, 2016 -> 2025-04-07: {len(D)}"
        f" ({D.key.nunique()} event types). By currency: {D.Currency.value_counts().to_dict()}")
    mkts = sorted(set([p for p, _ in PAIR.values()] + list(USD_TRADES)))
    bars = {}
    for m in mkts:
        B = E.load(m, "m15")
        bars[m] = (B, pd.DatetimeIndex(B["t"]))
    slots = release_slots(D, bars)
    good = {k: v for k, v in slots.items() if v[1] >= 2.0}
    say(f"Release time found for {len(good)} of {len(slots)} event groups (clear spike >= 2x the normal bar)")
    ex = sorted(good.items(), key=lambda kv: -kv[1][2])[:8]
    for (k, g), (off, ratio, n) in ex:
        say(f"   {k:45s} {g}: release at {off // 60:+d}h{abs(off) % 60:02d} from the raw date, spike {ratio:.1f}x ({n} dates)")
    D = D[D.raw >= M15_START]
    # per occurrence x market: first bar, entry, trades on the grid
    rows = []
    grid = [(sl, tp) for sl in (1.0, 2.0, 3.0) for tp in (0.5, 1.0, 2.0)]
    for _, x in D.iterrows():
        g = good.get((x.key, x.DateTime[-6:]))
        if g is None:
            continue
        t_rel = x.raw + pd.Timedelta(minutes=g[0])
        cur = x.Currency
        targets = USD_TRADES.items() if cur == "USD" else [PAIR[cur]]
        for mk, s in targets:
            B, idx = bars[mk]
            ir = idx.searchsorted(t_rel)
            if ir >= B["n"] - 10 or idx[ir] != t_rel:
                continue
            a = B["atr"][ir - 1]
            if not (np.isfinite(a) and a > 0):
                continue
            d = int(x.cur_dir * s)                                 # trade side on this market
            if d == 0:
                continue
            first = np.sign(B["c"][ir] - B["o"][ir])
            big_bar = (B["h"][ir] - B["l"][ir]) > 3 * a
            fi = ir + 1
            for side_lab, dd in (("with surprise", d), ("against surprise", -d)):
                ent = B["o"][fi] + (B["sp"][fi] if dd > 0 else 0.0)
                for sl, tp in grid:
                    r, _ = E.trade_R(B, fi, fi + 8, dd, ent, ent - dd * sl * a, ent + dd * tp * sl * a)
                    rows.append(dict(occ=f"{x.key}|{x.raw.date()}", day=x.raw, m=mk, z=x.z, conf=first == d,
                                     against=first == -d, big_bar=big_bar, side=side_lab, sl=sl, tp=tp, R=r,
                                     cost=B["sp"][fi] / (sl * a)))
    T = pd.DataFrame(rows)
    say(f"Trades simulated: {len(T)} rows from {T.occ.nunique()} event occurrences (M15, 2022-08 -> 2025-04)\n")
    rules = {
        "1 FOLLOW when first bar confirms": (T.conf & (T.side == "with surprise")),
        "2 MISREAD: first bar against -> follow surprise": (T.against & (T.side == "with surprise")),
        "3 BIG surprise |z|>=1.5, follow": ((T.z.abs() >= 1.5) & (T.side == "with surprise")),
        "4 FADE: small surprise |z|<0.5 + huge first bar": ((T.z.abs() < 0.5) & T.big_bar & (T.side == "against surprise")),
    }
    out = []
    for rname, msk in rules.items():
        for (sl, tp), g in T[msk].groupby(["sl", "tp"]):
            S, X = g[g.day < EXAM], g[g.day >= EXAM]
            ev = S.groupby("occ").R.mean()
            if len(ev) < 20:
                continue
            t = ev.mean() / (ev.std(ddof=1) / np.sqrt(len(ev)))
            h = S.sort_values("day").R.to_numpy()
            evx = X.groupby("occ").R.mean()
            out.append(dict(rule=rname, stop=f"{sl:.0f} ATR", target=f"{tp:g}x stop", trades=len(S), events=len(ev),
                            win=100 * (S.R > 0).mean(), avgR=S.R.mean(), t_event=t,
                            stress2x=(S.R - S.cost).mean(), h1=h[:len(h) // 2].mean(), h2=h[len(h) // 2:].mean(),
                            exam_trades=len(X), exam_win=100 * (X.R > 0).mean() if len(X) else np.nan,
                            exam_avgR=X.R.mean() if len(X) else np.nan,
                            exam_t=(evx.mean() / (evx.std(ddof=1) / np.sqrt(len(evx)))) if len(evx) > 2 else np.nan))
    P = pd.DataFrame(out)
    P["PASS"] = (P.t_event >= 3) & (P.win >= 60) & (P.avgR > 0) & (P.h1 > 0) & (P.h2 > 0) & (P.exam_avgR > 0)
    P["win>=60 & profit"] = (P.win >= 60) & (P.avgR > 0)
    pd.set_option("display.width", 260)
    say(f"{len(P)} rule x stop/target combinations (search 2022-08 -> 2024-06, exam 2024-07 -> 2025-04).")
    say(f"Win rate >= 60% AND profitable: {int(P['win>=60 & profit'].sum())}. Full PASS: {int(P.PASS.sum())}.\n")
    say(P.sort_values("t_event", ascending=False).round(3).to_string(index=False))
    say("\nPer currency, rule 1 (follow when confirmed), stop 2 ATR, target 1x stop (search years):")
    g = T[rules["1 FOLLOW when first bar confirms"] & (T.sl == 2.0) & (T.tp == 1.0) & (T.day < EXAM)].copy()
    g["cur"] = g.occ.str[:3]
    say(g.groupby("cur").agg(trades=("R", "size"), win=("R", lambda r: 100 * (r > 0).mean()), avgR=("R", "mean")).round(3).to_string())
    P.to_csv(OUT / "variants_ff.csv", index=False)
    (OUT / "summary_ff.txt").write_text("\n".join(LINES), encoding="utf-8")


if __name__ == "__main__":
    main()
