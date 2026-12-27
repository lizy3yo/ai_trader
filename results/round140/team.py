"""Round 140 F: the kept versions, worse costs, luck, and next to the Breakout team. python results/round140/team.py"""
import pickle, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import round140 as Z
LO = "AGAIN WICK 3"; MON = np.array(Z.R.MON); FOUR = ["10m", "15m", "20m", "30m"]
def f200(sym):
    W = Z.U.World(sym); D = pickle.load(open(H / f"{sym}.pkl", "rb")); out = {}
    for tf in FOUR: t = D[tf][0]; b = W.low(tf); i = t.i.to_numpy(); out[tf] = dict(zip(i, t.d.to_numpy() * (b["E"][50] - b["E"][200])[i] > 0))
    return sym, out
per = lambda t: np.searchsorted(Z.R.PD, pd.DatetimeIndex(t).to_numpy(), "right") - 1
drop = lambda r: (lambda o: (np.maximum.accumulate(o) - o).max())(np.r_[0, np.cumsum(r)])
P = pd.period_range("2017-01", "2026-11", freq="M")
def line(name, s):
    """s: results in $ with the exit time as index"""
    s = s.sort_index(kind="stable"); r = s.to_numpy(); p = per(s.index); M = s.groupby(s.index.to_period("M")).sum().reindex(P, fill_value=0); y = s.groupby(s.index.year).sum(); w = r > 0
    run = best = 0
    for v in w: run = 0 if v else run + 1; best = max(best, run)
    return f"{name:44s} {len(r):5d} trades ({len(r) / 119:4.1f} a month) {100 * w.mean():3.0f}% | $ a month {' / '.join(f'{r[p == q].sum() / MON[q]:4.0f}' for q in range(3))} avg {r.sum() / 119:6.1f} | drop {drop(r):6,.0f} | $ per $100 drop {100 * r.sum() / 119 / drop(r):4.1f} | months up {100 * (M > 0).mean():3.0f}% worst {M.min():5.0f} best {M.max():5.0f} | losses in a row {best:2d} | years up {(y > 0).sum()}/10 {' '.join(f'{v:.0f}' for v in y)}"
if __name__ == "__main__":
    S3 = ["GOLD", "BTCUSD", "GER40Cash"]
    with Pool(3) as p: F = dict(p.map(f200, S3))
    D = {(s, x): pickle.load(open(H / f"{s}{x}.pkl", "rb")) for s in S3 for x in ("", " x1.5")}
    def st(sym, k, filt, tf="15m", x="", z=1.0):
        t = D[sym, x][tf][0]; q = t[k] & Z.hours(t, "3-10"); q = q & t.i.map(F[sym][tf]).astype(bool) if filt else q; b = Z.book(t, q, "5R"); return pd.Series(33 * z * b["r 5R"].to_numpy(), pd.DatetimeIndex(b["t 5R"]) + pd.Timedelta(hours=7))
    L = []
    for s in S3:
        for k, n in ((Z.BASE, "BASE"), (LO, "LOOSE")):
            for f in (False, True): L.append(line(f"{s} {n}{' + F200' if f else ''}", st(s, k, f)))
            L.append(line(f"{s} {n} + F200, 1.5x spread", st(s, k, True, x=" x1.5")))
            L.append(line(f"{s} {n} + F200, 10/15/20/30m quarter each", pd.concat([st(s, k, True, tf, z=.25) for tf in FOUR])))
    # luck of the 96-version search on gold 15m
    t = D["GOLD", ""]["15m"][0]; rng = np.random.default_rng(3); pp = per(t.tin); V = []
    for v in Z.VER:
        for e in Z.EXITS:
            for w in Z.WIN: b = Z.book(t, t[" ".join(map(str, v))] & Z.hours(t, w), e); V.append((e, b.index.to_numpy()))
    tv = lambda r: r.mean() / r.std() * len(r) ** .5; real = [tv(t[f"r {e}"].to_numpy()[i]) for e, i in V]; top = []
    for _ in range(500):
        o = np.arange(len(t))
        for q in range(3): g = np.flatnonzero(pp == q); o[g] = rng.permutation(g)
        top.append(max(tv(t[f"r {e}"].to_numpy()[o[i]]) for e, i in V))
    L.append(f"--- luck: best t of the 96 is {max(real):.2f} (base); a shuffled search reaches it in {100 * np.mean(np.array(top) >= max(real)):.1f}% of 500")
    tm = []
    for f in ("gold", "btc", "eth", "us100", "us500", "us500_dip"):
        c = pd.read_csv(ROOT / f"data/backtests/config_team_{f}.csv"); c["t"] = pd.to_datetime(c.close_time); c = c[(c.t >= "2017") & (c.t < "2026-12")]; tm.append(pd.Series(33 * (c.pnl / c.risk_amount).to_numpy(), pd.DatetimeIndex(c.t)))
    T = pd.concat(tm); A, B, C, G = st("GOLD", Z.BASE, True), st("GOLD", LO, True), st("BTCUSD", LO, True), st("GER40Cash", LO, True); mo = lambda s: s.groupby(s.index.to_period("M")).sum().reindex(P, fill_value=0)
    L.append("--- next to the Breakout team ($33 a trade)"); base = drop(T.sort_index().to_numpy())
    for n, x in (("nothing", None), ("gold BASE + F200", A), ("gold LOOSE + F200", B), ("gold LOOSE + F200 at half risk", B / 2), ("BTC LOOSE + F200 at half risk", C / 2), ("GER40 LOOSE + F200 at half risk", G / 2), ("gold + BTC + GER40 LOOSE + F200, half", pd.concat([B, C, G]) / 2), ("gold + GER40 LOOSE + F200, half", pd.concat([B, G]) / 2), ("gold BASE + GER40 LOOSE half", pd.concat([A, G / 2]))):
        q = T if x is None else pd.concat([T, x]); d = drop(q.sort_index(kind="stable").to_numpy()); L.append(line("team + " + n, q) + (f" | at the team's own drop ${q.sum() / 119 * base / d:.0f} a month" + ("" if x is None else f", correlation {np.corrcoef(mo(T), mo(x))[0, 1]:+.2f}")))
    L.append("--- the 20/50 setups alone"); L += [line("gold + GER40 LOOSE + F200, half", pd.concat([B, G]) / 2), line("gold + BTC + GER40 LOOSE + F200, half", pd.concat([B, C, G]) / 2)]
    print("\n".join(L)); (H / "team.txt").write_text("\n".join(L), encoding="utf-8")
