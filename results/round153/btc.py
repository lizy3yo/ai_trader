"""Bitcoin 1h, entry on the 50 average: neighbours, other markets, years, sides. python results/round153/btc.py"""
from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; dd = lambda u: (lambda o: (np.maximum.accumulate(np.maximum(o, 0)) - o).max())(np.cumsum(u))
def run(T, line, tf="1h", tp=5, hs="all", tr="4h"):
    q = T[(T.tf == tf) & T["L:" + line] & (T.tr | (tr == "any")) & ((hs == "all") | ((T.hr >= 3) & (T.hr < 10)))]; b, k = -1, []
    for i, j, x in zip(q.index, q.j, q[f"x{tp}"]):
        if j > b: k.append(i); b = x
    return q.loc[k]
def s(g, tp=5):
    if not len(g): return "none"
    u = 750 * g[f"r{tp}"].to_numpy(); y = g.y.to_numpy(); mo = 112 if g.t.min().year > 2016 else 141; yy = pd.Series(u).groupby(y).sum(); return f"{len(g):4d} trades {100 * (u > 0).mean():3.0f}% {u.sum():9,.0f} drop {dd(u):7,.0f} per {100 * u.sum() / mo / max(dd(u), 1):5.1f} [{u[y < 2023].sum():8,.0f} {u[(y >= 2023) & (y < 2025)].sum():8,.0f} {u[y >= 2025].sum():8,.0f}] years up {(yy > 0).sum()}/{len(yy)}"
if __name__ == "__main__":
    P = {f.stem: pd.read_pickle(f) for f in H.glob("BTCUSD*.pkl") if "ver" not in f.stem}
    B = P["BTCUSD"]; print("== 1h SMA 50, 4h trend"); [print(f"  {tp}R {hs:4s} trend {tr:3s}", s(run(B, "SMA 50", tp=tp, hs=hs, tr=tr), tp)) for tp in (2, 3, 5) for hs in ("all", "3-10") for tr in ("4h", "any")]; [print("  ", tf, s(run(B, "SMA 50", tf=tf))) for tf in ("15m", "30m")]
    g = run(B, "SMA 50"); u = 750 * g.r5; print("  by year", u.groupby(g.y).sum().round().astype(int).to_dict()); print("  buys", s(g[g.d == 1])); print("  sells", s(g[g.d == -1])); print("  without its 3 best", round(np.sort(u)[:-3].sum()), "| only the candles, no line:", s(run(B, "NONE")))
    for n in sorted(P):
        if n.endswith("nb"): print("== hold", n); [print(f"   {l[2:]:8s}", s(run(P[n], l[2:]))) for l in P[n].columns if l[:2] == "L:" and l[2:5] in ("SMA", "EMA")]
    print("== other markets, 1h SMA 50"); [print(f"   {f.stem:10s}", s(run(pd.read_pickle(f), "SMA 50"))) for f in sorted(H.glob("*.pkl")) if "_" not in f.stem and f.stem != "BTCUSD"]
