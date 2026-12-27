"""Round 119: a closer look at the user's own setup (4h 20/50 + LH/LL, 15m 20/50 cross, ride until the 4h trend flips) and the 8/13/21 twin. Information only."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round119 as U
R = U.R; e = U.ENT.index((20, 50)); s = U.ENT.index((8, 13, 21))
KEYS = [("15m", e, "E1", "LS", "RIDE"), ("30m", e, "E1", "LS", "RIDE"), ("30m", s, "E2", "LS", "RIDE")]
G = {"GOLD": ["GOLD"], "CRYPTO": ["BTCUSD", "ETHUSD"]}


def bot(k):
    import round105 as Q, round91 as V
    if k == "G": return k, Q.goldbot()
    if k == "P": return k, [("GOLD", pd.Timestamp(t[0]), t[4], t[5], pd.Timestamp(t[0]), pd.Timestamp(t[1])) for t in V.gold_bot()]
    return "K", Q.kelt(k)


def job(a):
    return ("R", a, U.rand_task((a, KEYS))) if a in ("GOLD", "BTCUSD", "ETHUSD") and True else None


if __name__ == "__main__":
    import round99b as K
    with Pool(7) as p:
        rr = p.map_async(job, ["GOLD", "BTCUSD", "ETHUSD"], chunksize=1); bb = p.map_async(bot, ["G", "P"] + list(K.COINS), chunksize=1)
        rr, bb = rr.get(), bb.get()
    base = {"GOLD": K.frame([r for k, v in bb if k in "GP" for r in v]), "CRYPTO": K.frame([r for k, v in bb if k == "K" for r in v])}
    L = []; say = lambda x: (print(x), L.append(x))
    for grp, syms in G.items():
        T = pd.concat([U.trades(q, KEYS) for q in syms])
        Z = pd.concat([pd.DataFrame(v, columns=["set", "run", "per", "s", "n"]) for _, q, v in rr if q in syms])
        for k in KEYS:
            g = T[T.set == k].sort_values("tout"); usd = g.R * 33
            z = Z[Z.set == k].groupby(["run", "per"])[["s", "n"]].sum(); z = (z.s / z.n).unstack()
            mu = g.groupby("per").R.mean(); beat = [100 * (z[p] < mu[p]).mean() for p in range(3)]
            say(f"=== {grp} | 4h {'20/50' if k[2] == 'E1' else '8/13/21'} + structure | {k[0]} {U.nm(U.ENT[k[1]])} cross | ride")
            say("  $ a trade " + " / ".join(f"{mu[p] * 33:+.2f}" for p in range(3)) + " | random entries in the same trend " + " / ".join(f"{z[p].mean() * 33:+.2f}" for p in range(3)) + " | beats " + " / ".join(f"{b:.0f}%" for b in beat))
            m = usd.groupby(pd.DatetimeIndex(g.tout).to_period("M")).sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0)
            say("  $ a month at $33 a trade " + " / ".join(f"{m[a:b].mean():+.0f}" for a, b in (("2017-01", "2022-12"), ("2023-01", "2024-12"), ("2025-01", "2026-11"))) + f" | months up {100 * (m > 0).mean():.0f}% | worst month {m.min():+.0f}")
            c = usd.cumsum().to_numpy(); l = (g.R <= 0).astype(int).reset_index(drop=True)
            say(f"  worst drop ${(c - np.maximum.accumulate(np.r_[0, c])[1:]).min():,.0f} | win {100 * (g.R > 0).mean():.0f}% | longest losing run {l.groupby((l == 0).cumsum()).sum().max()} trades | average win ${usd[usd > 0].mean():.0f}, loss ${usd[usd <= 0].mean():.0f} | "
                f"total ${usd.sum():,.0f}, without the best 5 trades ${usd.sum() - usd.nlargest(5).sum():,.0f}")
            y = usd.groupby(pd.DatetimeIndex(g.tin).year).sum(); d = usd.groupby(g.d).agg(["mean", "size"])
            say("  years: " + " ".join(f"{a}:{v:+.0f}" for a, v in y.items()) + " | buys " + f"${d['mean'].get(1, 0):+.2f} (n{d['size'].get(1, 0)}) sells ${d['mean'].get(-1, 0):+.2f} (n{d['size'].get(-1, 0)})")
            w = K.frame([(q.sym, q.tin, q.d, q.R, q.tin, q.tout) for q in g.itertuples()]); b = base[grp]
            a, t = ({p: K.curve(v, p) for p in R.PER} for v in (b, pd.concat([b, w])))
            say("  $ a week at our bots' own worst drop: bots " + " / ".join(f"{a[p][0]:+.1f}" for p in R.PER) + " | with this added " + " / ".join(f"{t[p][0] * a[p][1] / t[p][1]:+.1f}" for p in R.PER))
    Path(__file__).with_name("user_setup.txt").write_text("\n".join(L), encoding="utf-8")
