"""Round 146: second calculation, random entries, next to the 20/50, month tables. python results/round146/read.py"""
import json, pickle, sys
from pathlib import Path
sys.argv = ["x"]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round146 as V
import numpy as np, pandas as pd
W = V.U.World("GOLD"); m, B4 = W.m, W.B4; G = {t: pickle.load(open(H / f"{t}.pkl", "rb"))[0] for t in ("15m", "30m", "1h")}; page = json.loads((H.parent / "round142/page.json").read_text()); rng = np.random.default_rng(11)
side = np.sign(B4["C"] - B4["E"][200])
def slow(b, O, i, d, door, wall, ln):
    """the rule read candle by candle, backwards from the entry candle"""
    E = b["E"]; up = lambda k: all(d * E[a][k] > d * E[c][k] for a, c in zip(ln, ln[1:])); low = lambda k: min(d * O[k], d * b["C"][k])
    if not (d * b["C"][i] > d * O[i] and d * b["C"][i - 1] < d * O[i - 1] and low(i - 1) <= d * E[door][i - 1] and d * b["C"][i] > (b["H"][i - 1] if d > 0 else -b["L"][i - 1])): return False
    k, away = i, False
    while up(k):
        if low(k) < d * E[wall][k] and up(k - 1): return False
        away |= k <= i - 2 and low(k) > d * E[door][k]; k -= 1
    return away and k + 1 < i - 1
for tf, sets in (("15m", ("20/50", "13/21", "8/13/21 door 13")), ("1h", ("8/13",))):
    b = W.low(tf); O = m.o[b["cut"]]; hr = pd.DatetimeIndex(m.t[np.minimum(b["end"], m.n - 1)]).hour.to_numpy(); red = np.flatnonzero(b["ok"] & (hr >= 3) & (hr < 10) & (np.arange(b["nb"]) < b["nb"] - 1))
    for s in sets:
        door, wall, ln = V.SETS[s]; got = {(int(q.i), int(q.d)) for q in G[tf][s].itertuples() if q._asdict() is not None and G[tf][s].loc[q.Index, "4h 20/50"]}; mine = set()
        for d in (1, -1):
            on = red[(side[b["k4"][red]] == d) & (d * (B4["E"][20] - B4["E"][50])[b["k4"][red]] > 0)]
            mine |= {(int(i), d) for i in on if slow(b, O, i, d, door, wall, ln)}
        print("second calculation", tf, s, "signals", len(got), "| only in one of the two:", len(got ^ mine))
b = W.low("15m")
for s in ("20/50", "13/21", "8/13", "8/21"):
    a, w, _ = V.SETS[s]; T = G["15m"][s]; T = T[T["4h 20/50"]]; i = T.i.to_numpy() - 1; hr = pd.DatetimeIndex(m.t[np.minimum(b["end"], m.n - 1)]).hour.to_numpy()
    gap = np.abs(b["E"][a] - b["E"][w]) / b["atr"]; x = V.R.Z.T.S.X.crosses(b["E"][a] > b["E"][w]); print(f"15m {s}: crossovers up a month {x.sum() / 141:.0f}, middle gap between the lines at the pullback {np.median(gap[i]):.2f} ATR, normally {np.nanmedian(gap[300:]):.2f}")
def rand(tf, s, h4, tp):
    T = G[tf][s]; T = T[T[h4]]; b = W.low(tf); hr = pd.DatetimeIndex(m.t[np.minimum(b["end"], m.n - 1)]).hour.to_numpy(); out = []
    for d in (1, -1):
        nx = np.r_[V.F.next_true(side != d), B4["nb"]]; pool = np.flatnonzero(b["ok"] & (np.arange(b["nb"]) < b["nb"] - 1) & (hr >= 3) & (hr < 10) & (side == d)[b["k4"]] & (d * (B4["E"][20] - B4["E"][50])[b["k4"]] > 0)); q = pd.DataFrame(V.trades(W, b, rng.choice(pool, 1500, replace=False), d, nx)); out.append((int((T.d == d).sum()), q[f"r{tp}"].to_numpy()))
    z = np.array([np.r_[tuple(rng.choice(v, k) for k, v in out)].mean() for _ in range(4000)]); av = T[f"r{tp}"].mean(); print(f"{tf} {s} {h4} {tp}R: {len(T)} signals avg {av:,.0f}, random entries avg {z.mean():,.0f}, beats {100 * np.mean(z < av):.0f}%")
for a in (("15m", "20/50", "4h 20/50", 5), ("15m", "13/21", "4h 20/50", 5), ("15m", "8/13/21 door 13", "4h own", 5), ("30m", "13/21", "4h 20/50", 5), ("30m", "8/21", "4h 20/50", 5), ("1h", "8/13", "4h 20/50", 5)): rand(*a)
base = V.book(V.pick(G["15m"]["20/50"], "4h 20/50", 5))
def dd(u): o = np.r_[0, u.sort_values("x").usd.cumsum()]; return (np.maximum.accumulate(o) - o).max()
for tf, s, h in (("15m", "13/21", "4h 20/50"), ("15m", "8/13/21 door 13", "4h own"), ("30m", "13/21", "4h 20/50"), ("1h", "8/13", "4h 20/50"), ("30m", "8/21", "4h own")):
    u = pd.concat([base, V.book(V.pick(G[tf][s], h, 5))]); print(f"20/50 + {tf} {s}: ${u.usd.sum():,.0f}, drop {dd(u):,.0f}, per $100 {100 * u.usd.sum() / 141 / dd(u):.1f} (20/50 alone {100 * base.usd.sum() / 141 / dd(base):.1f})")
for tf, s, h in (("15m", "20/50", "4h 20/50"), ("15m", "13/21", "4h 20/50"), ("15m", "8/13/21 door 13", "4h own"), ("1h", "8/13", "4h 20/50")):
    u = V.book(V.pick(G[tf][s], h, 5)); st = V.stat(u); tx = pd.DatetimeIndex(m.t[u.x]) + pd.Timedelta(hours=7); pv = lambda f: u.assign(y=tx.year, mo=tx.month).pivot_table(index="y", columns="mo", values="usd", aggfunc=f).reindex(index=range(2015, 2027), columns=range(1, 13)).to_numpy()
    M = [[0 if np.isnan(x) else int(round(x)) for x in r] + [int(round(np.nansum(r)))] for r in pv("sum")]; C = [[0 if np.isnan(x) else int(x) for x in r] + [int(np.nansum(r))] for r in pv("count")]
    if s == "20/50": assert M == [[x or 0 for x in r] for r in page["months"]]
    c = [(x, 2015 + a, k + 1) for a, r in enumerate(M) for k, x in enumerate(r[:12]) if C[a][k]]; Y = [(r[12], 2015 + a) for a, r in enumerate(M)]
    print("MONTHS", tf, s, len(u), round(st["win"]), round(st["total"]), "drop", round(st["drop"]), "best", max(c), "worst", min(c), "best yr", max(Y), "worst yr", min(Y), "neg", sum(y[0] < 0 for y in Y))
    if s != "20/50": print(json.dumps([M, C], separators=(",", ":")))
