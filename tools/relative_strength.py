"""Relative strength: currency strength (U1) and cross-market ranking (U2) (plan: results/RELATIVE_STRENGTH_PLAN.md).

  python tools/relative_strength.py score   -> results/relstr/configs.csv + score.txt (BUILD + CHECK)
  python tools/relative_strength.py exam    -> results/relstr/exam.txt (once)
"""
from __future__ import annotations

import json
import pickle
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402

OUT = ROOT / "results/relstr"
FX = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
U2 = FX + ["GOLD", "BTCUSD", "US500Cash", "US100Cash"]
CUR = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD"]
# currency -> (pair, sign): long the currency = trade the pair in direction sign
CLEG = {"EUR": ("EURUSD", 1), "GBP": ("GBPUSD", 1), "AUD": ("AUDUSD", 1), "NZD": ("NZDUSD", 1),
        "JPY": ("USDJPY", -1), "CHF": ("USDCHF", -1), "CAD": ("USDCAD", -1)}
TFS = {"15m": "15min", "1h": "1h", "4h": "4h", "D1": "1D"}
LS, HS = (1, 4, 12, 24), (1, 4, 12)


def econ(s):
    return json.loads((ROOT / f"data/{s.lower()}_econ.json").read_text())


def swap(e, side):
    pts = e["swap_long_points"] if side > 0 else e["swap_short_points"]
    return pts * e["point"] if e["swap_mode"] == 1 else pts / e["contract_size"]


def roll_cum(ny_times, sym, e):
    """cumulative rollover weight up to each bar open (17:00 NY rolls)."""
    t0, t1 = ny_times.min().normalize() - pd.Timedelta(days=2), ny_times.max().normalize() + pd.Timedelta(days=2)
    rolls = pd.date_range(t0 + pd.Timedelta(hours=17), t1 + pd.Timedelta(hours=17), freq="D")
    wd = rolls.dayofweek
    if sym == "BTCUSD":
        w = np.ones(len(rolls))
    else:
        trip = 2 if e.get("swap_rollover3days_mt5", 3) == 3 else 4
        w = np.where(wd >= 5, 0, np.where(wd == trip, 3, 1)).astype(float)
    cw = np.r_[0, np.cumsum(w)]
    return cw[np.searchsorted(rolls.values, ny_times.values, side="right")]


def load_tf(rule):
    frames = {}
    for s in U2:
        d = pd.read_csv(ROOT / f"data/m1/{s.lower()}_m1.csv", parse_dates=["time"])
        d = d[d.time >= "2016-10-01"].set_index("time")
        e = econ(s)
        d["sp"] = d.spread.astype(float) * float(e["point"])
        g = d.resample(rule)
        b = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(),
                          "sp": g.sp.first(), "n": g.close.count()}).dropna()
        minn = {"15min": 8, "1h": 30, "4h": 120, "1D": 300}[rule]
        b = b[b.n >= minn]
        pc = b.c.shift(1)
        b["atr"] = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
        frames[s] = b[["o", "c", "sp", "atr"]]
    return frames


def build_universe(frames, members):
    idx = None
    for s in members:
        idx = frames[s].index if idx is None else idx.intersection(frames[s].index)
    A = {k: np.column_stack([frames[s][k].reindex(idx).to_numpy(float) for s in members]) for k in ("o", "c", "sp", "atr")}
    ny = pd.DatetimeIndex(idx).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="shift_forward").tz_convert(
        "America/New_York").tz_localize(None)
    A["roll"] = np.column_stack([roll_cum(pd.Series(ny), s, econ(s)) for s in members])
    A["t"] = np.asarray(idx)
    A["swL"] = np.array([swap(econ(s), 1) for s in members])
    A["swS"] = np.array([swap(econ(s), -1) for s in members])
    return A


def leg_pnl(A, j, side, e, x, sx):
    """profit of one leg in ATR units (ATR at the decision bar e-1)."""
    o, sp, atr = A["o"][:, j], A["sp"][:, j], A["atr"][:, j]
    ent = o[e] + (sp[e] * sx if side > 0 else 0.0)
    ex = o[x] + (sp[x] * sx if side < 0 else 0.0)
    nights = A["roll"][x, j] - A["roll"][e, j]
    sw = nights * (A["swL"][j] if side > 0 else A["swS"][j])
    return ((ex - ent) * side + sw) / atr[e - 1]


def strength(A, uni, L):
    c, atr = A["c"], A["atr"]
    r = (c - np.roll(c, L, axis=0)) / atr
    r[:L] = np.nan
    if uni == "U2":
        return r
    S = np.zeros((len(c), len(CUR)))
    for k, cur in enumerate(CUR):
        if cur == "USD":
            continue
        pair, sg = CLEG[cur]
        S[:, k] = sg * r[:, FX.index(pair)]
    S[np.isnan(r).any(axis=1)] = np.nan
    return S


def legs_for(uni, a, side):
    """legs to be `side` on asset/currency a: list of (column, side)."""
    if uni == "U2":
        return [(a, side)]
    cur = CUR[a]
    if cur == "USD":
        return []
    pair, sg = CLEG[cur]
    return [(FX.index(pair), side * sg)]


def run(A, uni, L, H, direction, k, sx=1.0):
    S = strength(A, uni, L)
    N = len(S)
    out = []
    t = A["t"]
    i = max(L, 15)
    while i + 1 + H < N:
        s = S[i]
        if not np.all(np.isfinite(s)):
            i += 1
            continue
        order = np.argsort(s)
        top, bot = order[::-1][:k], order[:k]
        longs, shorts = (top, bot) if direction == "follow" else (bot, top)
        legs = [lg for a in longs for lg in legs_for(uni, a, 1)] + [lg for a in shorts for lg in legs_for(uni, a, -1)]
        net = {}
        for j, sd in legs:
            net[j] = net.get(j, 0) + sd
        legs = [(j, sd) for j, sd in net.items() if sd != 0]
        e, x = i + 1, i + 1 + H
        if legs and np.all(np.isfinite(A["atr"][i])):
            p = sum(leg_pnl(A, j, np.sign(sd), e, x, sx) * abs(sd) for j, sd in legs)
            nlegs = sum(abs(sd) for _, sd in legs)
            out.append((pd.Timestamp(t[e]).normalize(), p / (nlegs * 1.5)))
        i += H
    return pd.DataFrame(out, columns=["date", "m"])


def per(t, p):
    a, b = PERIODS[p]
    x = t[(t.date >= a) & (t.date < b)]
    return stats(x.m.to_numpy(float), x.date.to_numpy()) if len(x) else {"n": 0}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    cache = OUT / "universes.pkl"
    if cache.exists():
        UNI = pickle.load(open(cache, "rb"))
    else:
        UNI = {}
        for lab, rule in TFS.items():
            fr = load_tf(rule)
            UNI[(lab, "U1")] = build_universe(fr, FX)
            UNI[(lab, "U2")] = build_universe(fr, U2)
            print(f"{lab}: U1 {len(UNI[(lab, 'U1')]['t']):,} bars, U2 {len(UNI[(lab, 'U2')]['t']):,} bars", flush=True)
        pickle.dump(UNI, open(cache, "wb"))
    grid = list(product(("U1", "U2"), TFS, LS, HS, ("follow", "fade"), (1, 2)))
    if cmd == "score":
        rows = []
        for uni, tf, L, H, dr, k in grid:
            t = run(UNI[(tf, uni)], uni, L, H, dr, k)
            t = t[t.date >= "2017-01-01"]
            row = {"uni": uni, "tf": tf, "L": L, "H": H, "dir": dr, "k": k}
            for p in ("build", "check"):
                for kk, v in per(t, p).items():
                    row[f"{p}_{kk}"] = v
            rows.append(row)
        df = pd.DataFrame(rows)
        df.to_csv(OUT / "configs.csv", index=False)
        g1 = df[(df.build_n >= 250) & (df.build_avg >= 0.05) & (df.build_td >= 3) & (df.build_yrs_pos >= 4)]
        g2 = g1[(g1.check_avg >= 0.03) & (g1.check_td >= 1.5)]
        cols = ["uni", "tf", "L", "H", "dir", "k", "build_n", "build_avg", "build_td", "build_yrs_pos", "check_n", "check_avg", "check_td"]
        L_ = [f"configs {len(df)} | G1 {len(g1)} | G1+G2 {len(g2)}",
              "best 20 by BUILD t:", df.sort_values("build_td", ascending=False)[cols].head(20).round(3).to_string(),
              "by universe x timeframe, best BUILD avg:", df.groupby(["uni", "tf"]).build_avg.max().unstack().round(3).to_string()]
        if len(g2):
            L_ += ["G1+G2:", g2.sort_values("check_td", ascending=False)[cols].to_string()]
        g2.sort_values("check_td", ascending=False).head(5).to_csv(OUT / "finalists.csv", index=False)
        txt = "\n".join(L_)
        print(txt)
        (OUT / "score.txt").write_text(txt, encoding="utf-8")
    elif cmd == "exam":
        fin = pd.read_csv(OUT / "finalists.csv")
        L_ = [] if len(fin) else ["no G1 + G2 finalists: no exam"]
        for _, r in fin.iterrows():
            A = UNI[(r.tf, r.uni)]
            t = run(A, r.uni, int(r.L), int(r.H), r["dir"], int(r.k))
            t2 = run(A, r.uni, int(r.L), int(r.H), r["dir"], int(r.k), sx=2.0)
            s, s2 = per(t, "exam"), per(t2, "exam")
            ok = s.get("n", 0) >= 20 and s["avg"] > 0.03 and s["td"] >= 2 and s["mo_pos"] >= 0.5 and s2.get("avg", -1) > 0
            L_.append(f"{r.uni} {r.tf} L{r.L} H{r.H} {r['dir']} k{r.k}: exam n {s.get('n')} avg {s.get('avg', np.nan):+.3f} "
                      f"t {s.get('td', np.nan):+.1f} months up {100 * s.get('mo_pos', 0):.0f}% | double spread {s2.get('avg', np.nan):+.3f} -> "
                      f"{'PASS' if ok else 'FAIL'}")
        txt = "\n".join(L_)
        print(txt)
        (OUT / "exam.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
