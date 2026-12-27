"""The gold crossover bot beside Breakout Gold and the 20/50 Gold bot, from the bots' own backtests, $33 a trade. python results/round154/overlap.py"""
import sys; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1] / "tools"), str(H)]; import pandas as pd, cross_check as C, cross as X
D = {"crossover": C.bot(), **{n: pd.read_csv(H.parents[1] / f"data/backtests/{f}.csv") for n, f in (("breakout gold", "config_team_gold"), ("20/50 gold", "config_zone_gold"))}}
for z in D.values(): z["t0"], z["t1"], z["u"] = pd.to_datetime(z.open_time), pd.to_datetime(z.close_time), 33 * z.pnl / z.risk_amount
s = max(z.t0.min() for z in D.values()); D = {k: z[z.t0 >= s] for k, z in D.items()}; P = pd.period_range(s, "2026-11", freq="M"); M = lambda z: z.groupby(z.t1.dt.to_period("M")).u.sum().reindex(P, fill_value=0); a = D["crossover"]; print(f"since {s:%Y-%m}, {len(P)} months")  # noqa: E731
for k, z in [*D.items(), ("all three", pd.concat(D.values())), ("crossover + 20/50", pd.concat([a, D["20/50 gold"]]))]: z = z.sort_values("t1"); print(f"{k:18s} {len(z):4d} trades ${z.u.sum():6,.0f}, ${z.u.sum() / len(P):4.0f} a month, drop ${X.dd(z.u.to_numpy()):4,.0f}")
for k in ("breakout gold", "20/50 gold"):
    z = D[k]; o = [z[(z.t0 < r.t1) & (z.t1 > r.t0)].direction.eq(r.direction).tolist() for r in a.itertuples()]; print(f"open together with {k}: {sum(bool(v) for v in o)} of {len(a)} trades, same side {sum(any(v) for v in o)}, opposite {sum(not all(v) for v in o)} | monthly correlation {M(a).corr(M(z)):.2f}")
print("three open at once:", sum(all(len(D[k][(D[k].t0 < r.t1) & (D[k].t1 > r.t0)]) for k in ("breakout gold", "20/50 gold")) for r in a.itertuples()))
