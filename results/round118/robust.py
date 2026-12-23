"""Round 118: tougher checks on the opposite of the chart's setup. Plan: results/ROUND118_PLAN.md (last added section)."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round118 as Q
R = Q.R
FAM = {"CRYPTO D mid low": ("CRYPTO", "D", dict(N=2, ent="mid", ex="low")), "CRYPTO D mid 3R": ("CRYPTO", "D", dict(N=2, ent="mid", ex="3R")), "GOLD 4h edge low": ("GOLD", "4h", dict(N=5, ent="edge", ex="low"))}
CH = [{}, {"live": 30}, {"live": 120}, {"buf": 0.0}, {"buf": 0.3}, {"minrr": 1.0}, {"minrr": 2.0}, {"N": 2}, {"N": 3}, {"N": 5}, {"ent": "edge"}, {"ent": "mid"}, {"ex": "low"}, {"ex": "3R"}, {"delay": 15}, {"delay": 60}]


def run(m, B, S, zs, N, ent, ex, live=60, buf=0.1, minrr=1.5, delay=1):
    cut, nb, cand = B["cut"], B["nb"], []
    for d0, s in S.items():
        sg = -d0
        for k, lo, top, ob in zs[N, d0]:
            a, lv = s.at[k], (lo if ent == "edge" else (lo + top) / 2)
            f = Q.fill_limit(m, d0, sg * lv, int(cut[k + 1]), int(cut[min(k + 1 + live, nb - 1)]))
            if f is None: continue
            j, px0 = f
            b = int(np.searchsorted(cut, j, "right")) - 1
            stop = sg * (top + buf * a)                                   # the chart's stop = our target
            if d0 * (px0 - stop) < 0.3 * a: stop = px0 - d0 * 0.3 * a
            low = sg * s.L[ob:b].min()                                    # the chart's target = our stop
            if ex == "3R": low = px0 + d0 * 3 * abs(px0 - stop)
            elif d0 * (low - px0) / abs(px0 - stop) < minrr: continue
            cand.append((j + delay, k, -d0, low, stop))
    rows, busy = [], -1
    for j, k, d, st, tp in sorted(cand):
        if j <= busy or j >= m.n - 1: continue
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        if d * (px - st) <= 0: continue
        rr = d * (tp - px) / abs(px - st)
        if rr <= 0.02: continue
        r, busy = Q.F.sim(m, j, px, d, st, m.n - 1, rr, 1.0, True)
        rows.append((m.t[j], d, r, Q.F.sim(m, j, px, d, st, m.n - 1, rr, 1.5, True)[0], m.t[busy], rr))
    return rows


def job(a):
    if a[0] == "K": return [("K", 0, None, r) for r in Q.Z.kelt(a[1])]
    if a[0] == "G": return [("G", 0, None, r) for r in Q.Z.goldbot()]
    fam, sym = a
    _, tf, base = FAM[fam]
    m = R.R28.Mkt(sym); B = Q.F.bars(m, tf)
    S = {d: Q.Side(B, m.o[B["cut"]], d) for d in (1, -1)}
    zs = {(N, d): S[d].zones(N) for N in (2, 3, 5) for d in S}
    return [(fam, i, sym, r) for i, c in enumerate(CH) if not c or ({**base, **c} != base and not (base["ex"] == "3R" and "minrr" in c)) for r in run(m, B, S, zs, **{**base, **c})]


if __name__ == "__main__":
    with Pool(8) as p:
        res = sum(p.map(job, [("K", s) for s in Q.K.COINS] + [("G", None)] + [(f, s) for f, v in FAM.items() for s in R.GROUPS[v[0]]], chunksize=1), [])
    bots = {"CRYPTO": Q.K.frame([r[3] for r in res if r[0] == "K"]), "GOLD": Q.K.frame([r[3] for r in res if r[0] == "G"])}
    L = []
    for fam, (grp, tf, base) in FAM.items():
        z = pd.DataFrame([(i, s) + r for f, i, s, r in res if f == fam], columns=["i", "sym", "tin", "d", "R", "R15", "tout", "rr"])
        z["per"] = z.tin.map(R.per_of); z = z[z.per.notna()]
        g = z[z.i == 0]
        ok1, s = Q.F.line("own exits", g)
        L += [f"=== opposite of {fam}", s + f" | median target {g.rr.median():.2f}R, stop hit {100 * (g.R < -0.9).mean():.0f}%"]
        W = Q.K.frame([(r.sym, r.tin, r.d, r.R, r.tin, r.tout) for r in g.itertuples()]); b = bots[grp]
        k, c, t = ({q: Q.K.curve(y, q) for q in R.PER} for y in (b, W, pd.concat([b, W])))
        e = [t[q][0] * k[q][1] / t[q][1] for q in R.PER]
        money = all(v > k[q][0] for v, q in zip(e, R.PER))
        L.append("  $ a week: bot " + " / ".join(f"{k[q][0]:+.1f}" for q in R.PER) + " | together, same worst drop " + " / ".join(f"{v:+.1f}" for v in e) + " | alone at $33 a trade " + " / ".join(f"{c[q][0]:+.2f}" for q in R.PER))
        nb, late = [], []
        for i, ch in enumerate(CH):
            y = z[z.i == i]
            if i == 0 or not len(y): continue
            v = [y[y.per == q].R.mean() * R.DOL for q in R.PER]
            (late if "delay" in ch else nb).append(all(x > 0 for x in v))
            L.append(f"    {str(ch):16} n {len(y):4d} $ " + " / ".join(f"{x:+.2f}" for x in v))
        yr = g.groupby(g.tin.dt.year).R.sum(); side = g.groupby("d").R.mean() * R.DOL; coin = g.groupby("sym").R.mean() * R.DOL
        c4 = bool((side > 0).all() and (coin > 0).all() and (yr > 0).sum() >= 7)
        L.append(f"  buys ${side.get(1, 0):+.2f} sells ${side.get(-1, 0):+.2f} | " + ", ".join(f"{a} ${v:+.2f}" for a, v in coin.items()) + f" | years up {(yr > 0).sum()} of {len(yr)}: " + " ".join(f"{a}:{v * R.DOL:+.0f}" for a, v in yr.items()))
        L.append(f"  1 gate {ok1} money {money} | 2 neighbours {sum(nb)} of {len(nb)} | 3 late {sum(late)} of {len(late)} | 4 sides/coins/years {c4} -> {'SURVIVES' if ok1 and money and np.mean(nb) >= .8 and all(late) and c4 else 'FAILS'}")
    print("\n".join(L)); (Q.OUT / "robust.txt").write_text("\n".join(L), encoding="utf-8")
