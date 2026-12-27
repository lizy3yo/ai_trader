"""Round 136: the gold 15m 20/50 (close beyond the last candle) at a fixed 0.01 lot (1 oz, $1 per $1) on a small account. python results/round136/small.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round136 as Z
E = Z.E
LEV = 100                                   # careful: margin of 0.01 lot at 1:100 leverage


def run(a0, usd, stop, px, lev=LEV):
    """Balance path; blown = the next trade's stop + margin do not fit any more."""
    b = lo = a0
    for u, s, p in zip(usd, stop, px):
        if b < s + p / lev: return b, lo, True
        b += u; lo = min(lo, b)
    return b, lo, False


if __name__ == "__main__":
    with Pool(2) as p: D = E.gather(p.map(Z.job, [("GOLD", "15m", k, 1) for k in range(2)]))
    t, S = D["GOLD", "15m", 1]; W = E.U.World("GOLD"); m, b = W.m, W.low("15m"); d = E.book(t, S["Z", "CLOSE"], 5, True).sort_values("j")
    i, s, j, r = d.i.to_numpy(), d.d.to_numpy(), d.j.to_numpy(), d.r5.to_numpy(); px = m.o[j] + np.where(s > 0, m.sp[j], 0); at = b["atr"][i]
    dist = np.maximum(np.where(s > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at); tin = pd.DatetimeIndex(d.tin); now = m.c[-1]; L = [f"gold now {now:.0f}"]
    for y, q in pd.Series(dist).groupby(tin.year): L.append(f"{y}: stop at 0.01 lot: middle ${q.median():.1f}, biggest ${q.max():.1f}, trades {len(q)}, result ${(r * dist)[tin.year == y].sum():.0f}")
    real, rec = r * dist, tin >= "2025-11-01"; L.append(f"last 13 months: {rec.sum()} trades, stop middle ${np.median(dist[rec]):.1f}, smallest {dist[rec].min():.1f}, biggest {dist[rec].max():.1f}, result ${real[rec].sum():.0f}; one by one: {' '.join(f'{v:.0f}' for v in real[rec])}")
    k = np.median(dist[rec] / px[rec]) / np.median(dist / px); f = dist / px * now * k; L.append(f"stops as % of price now vs whole test x{k:.2f}; scaled stop middle ${np.median(f):.1f}, biggest ${f.max():.1f}, average trade ${(r * f).mean():.2f}")
    rng = np.random.default_rng(136)
    for a0 in (100, 200, 300, 500, 1000):
        st = [n for n in range(len(r)) if tin[n] < pd.Timestamp("2025-11-01")]; z = [run(a0, (r * f)[n:n + 34], f[n:n + 34], np.full(34, now)) for n in st]
        o = [run(a0, (r * f)[q], f[q], np.full(34, now)) for q in (rng.integers(0, len(r), 34) for _ in range(20000))]
        q5 = [run(a0, (r * f)[q], f[q], np.full(34, now), 500)[2] for q in (rng.integers(0, len(r), 34) for _ in range(10000))]
        L.append(f"${a0}: two years (34 trades) at today's stops: blown {100 * np.mean([v[2] for v in z]):.0f}% of real start points, {100 * np.mean([v[2] for v in o]):.0f}% of shuffled orders (1:500 leverage {100 * np.mean(q5):.0f}%), middle end ${np.median([v[0] for v in o]):.0f}")
    for y0 in range(2017, 2027):
        n = int(np.argmax(tin.year >= y0)); e = run(100, real[n:], dist[n:], px[n:]); L.append(f"$100 started Jan {y0} at the real prices of the time: ends ${e[0]:.0f}, lowest ${e[1]:.0f}, blown {e[2]}")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
