"""Round 122 tougher checks on the 1h 50/200 crossover for BTC + ETH, rebuilt with plain code (bars + one trade at a time through the minute engine)."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round122 as T
R, F, U = T.R, T.F, T.U
P0 = dict(e=(50, 200), stop=2.0, cap=30, wait=5, candle=True, mins=60, shift=0, mult=1.0, late=0)
V = {"base": {}, **{f"EMA {a}/{b}": dict(e=(a, b)) for a, b in ((40, 160), (45, 180), (55, 220), (60, 240), (50, 150), (50, 250), (40, 200), (60, 200))}, **{f"stop {x} ATR": dict(stop=x) for x in (1.5, 2.5, 3.0)},
     **{f"hold {x} days": dict(cap=x) for x in (15, 20, 45, 60)}, "wait 3": dict(wait=3), "wait 8": dict(wait=8), "no candle": dict(candle=False), "30m bars": dict(mins=30), "2h bars": dict(mins=120), "bars shifted 30m": dict(shift=30),
     "2x spread": dict(mult=2.0), "one bar late": dict(late=1)}


def bars(m, mins, shift):
    k = (m.t + np.timedelta64(7 * 60 + shift, "m")).astype("datetime64[m]").astype("int64") // mins
    cut = np.flatnonzero(np.r_[True, k[1:] != k[:-1]]); end = np.r_[cut[1:], m.n]; q = end - cut >= mins // 3
    H, L, C = np.maximum.reduceat(m.h, cut)[q], np.minimum.reduceat(m.l, cut)[q], m.c[end - 1][q]; pc = np.r_[np.nan, C[:-1]]
    return end[q], H, L, C, pd.Series(np.fmax(H, pc) - np.fmin(L, pc)).rolling(14).mean().to_numpy()


def run(m, p, first):
    end, H, L, C, A = bars(m, p["mins"], p["shift"]); f, s = (pd.Series(C).ewm(span=x, adjust=False).mean().to_numpy() for x in p["e"])
    out, free, x, side = [], -1, None, 0
    for i in range(1, len(C) - 2):
        d = 1 if f[i] > s[i] else -1 if f[i] < s[i] else 0
        if d != side: side, x = d, i
        if x is None or d == 0 or i - x > p["wait"] or end[i] < first: continue
        if p["candle"] and not (C[i] > H[i - 1] if d > 0 else C[i] < L[i - 1]): continue
        x = None; j = int(end[i + p["late"]])
        if j <= free: continue
        px = m.o[j] + (m.sp[j] * p["mult"] if d > 0 else 0.0); e = min(int(np.searchsorted(m.t, m.t[j] + np.timedelta64(p["cap"], "D"))), m.n - 1)
        r, z = F.sim(m, j, px, d, px - d * p["stop"] * A[i], e, None, p["mult"], False); free = z
        out.append((m.t[j], m.t[z], d, r))
    return out


def job(sym):
    m = R.R28.Mkt(sym); W = U.World(sym); b = W.low("1h"); first = int(b["end"][np.flatnonzero(b["ok"])[0]])
    res = {k: run(m, {**P0, **v}, first) for k, v in V.items()}
    P, pool = T.Path5(m, 1.0), {}
    i = np.flatnonzero(b["ok"]); j = b["end"][i]; cap = np.minimum(np.searchsorted(m.t, m.t[j] + U.CAP), m.n - 1)
    for d in (1, -1):
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0); dist = 2 * b["atr"][i]; sm, tm = T.T.race(P, d, j, px, dist, cap); r = T.T.value(P, d, j, px, dist, sm, sm, cap, None)[0]
        for n, (lo, hi) in R.PER.items(): pool[d, n] = r[(m.t[j] >= np.datetime64(lo)) & (m.t[j] < np.datetime64(hi))]
    return sym, res, pool


def kelt(s):
    import round105 as Q5
    return Q5.kelt(s)


if __name__ == "__main__":
    import round105 as Q5, round99b as K
    with Pool(4) as p:
        a = p.map_async(job, ["BTCUSD", "ETHUSD"], chunksize=1); k = p.map_async(kelt, list(K.COINS), chunksize=1); a, k = a.get(), k.get()
        old = p.apply(T.task, (("BTCUSD", {int(np.ravel_multi_index((13, 2, 3, 0, 0, 4), T.DIM))}),))[1]
    base = K.frame([r for q in k for r in q]); L = []; say = lambda s: (print(s), L.append(s))
    fr = {v: pd.concat([pd.DataFrame(res[v], columns=["tin", "tout", "d", "R"]).assign(sym=s) for s, res, _ in a]) for v in V}
    for f in fr.values(): f["per"] = f.tin.map(R.per_of)
    fr = {v: f[f.per.notna()] for v, f in fr.items()}; pn = list(R.PER); mu = lambda g: [g[g.per == p].R.mean() * 33 for p in pn]
    g = fr["base"]; o = next(iter(old.values())); b = g[g.sym == "BTCUSD"].sort_values("tin")
    say(f"A. separate code: {len(b)} BTC trades, the tool has {len(o[0])}, same entries {np.isin(b.tin.to_numpy(), o[0]).sum()}, largest difference in R {np.abs(b.R.to_numpy() - o[2]).max() if len(b) == len(o[0]) else np.nan:.4f}")
    n_ok = n_add = 0
    for v, f in fr.items():
        x = mu(f); kw, res, add = Q5.adds_money(base, [(q.sym, q.tin, q.d, q.R, q.tin, q.tout) for q in f.sort_values("tin").itertuples()]); good = min(x) > 0
        if v not in ("base", "2x spread", "one bar late"): n_ok += good; n_add += add
        say(f"  {v:18} n {len(f):4d} $ a trade {T.st(x)} {'ok' if good else 'NO'} | bots $ a week {T.st([kw[p][0] for p in pn])} -> together {T.st(res)} {'adds' if add else 'no'}")
    say(f"B. variants positive in all periods {n_ok} of 21 ({100 * n_ok / 21:.0f}%, needs 80%), add money {n_add} of 21 ({100 * n_add / 21:.0f}%, needs 60%)")
    say(f"C. 2x spread {'pass' if min(mu(fr['2x spread'])) > 0 else 'FAIL'}, one bar late {'pass' if min(mu(fr['one bar late'])) > 0 else 'FAIL'}")
    c = {s: mu(g[g.sym == s]) for s in ("BTCUSD", "ETHUSD")}; say(f"D. Bitcoin {T.st(c['BTCUSD'])} | Ethereum {T.st(c['ETHUSD'])} -> {'pass' if min(map(min, c.values())) > 0 else 'FAIL'}")
    w = [(g[g.per == p].R.sum() - g[g.per == p].R.nlargest(2).sum()) * 33 for p in pn]; w5 = [(g[g.per == p].R.sum() - g[g.per == p].R.nlargest(5).sum()) * 33 for p in pn]
    say(f"E. total without the two best trades of each period {T.st(w)} -> {'pass' if min(w) > 0 else 'FAIL'} (without the best five {T.st(w5)})")
    rng = np.random.default_rng(1); beat = []
    for p in pn:
        t = np.zeros(1000); cnt = 0
        for s, _, pool in a:
            for d in (1, -1):
                k = int(((g.sym == s) & (g.d == d) & (g.per == p)).sum()); t += rng.choice(pool[d, p], (1000, k)).sum(1); cnt += k
        beat.append((100 * (t / cnt < g[g.per == p].R.mean()).mean(), (t / cnt).mean() * 33))
    say("F. beats random " + " / ".join(f"{x:.1f}%" for x, _ in beat) + " | random $ " + T.st([y for _, y in beat]) + f" -> {'pass' if min(x for x, _ in beat) >= 90 else 'FAIL'}")
    say(f"buys {T.st(mu(g[g.d > 0]))} | sells {T.st(mu(g[g.d < 0]))}"); y = (g.R * 33).groupby(pd.DatetimeIndex(g.tin).year).sum(); say("years " + " ".join(f"{i}:{v:+.0f}" for i, v in y.items()))
    say(T.Q.hand(g)[1]); z = g[g.tin >= "2024-01-01"]; say("since 2024 " + T.Q.hand(z)[1].split(", $ a month")[0] + f", total ${z.R.sum() * 33:,.0f}")
    Path(__file__).with_name("robust.txt").write_text("\n".join(L), encoding="utf-8")
