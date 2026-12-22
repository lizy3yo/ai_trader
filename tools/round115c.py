"""Round 115 check F: bot-style fill (touch seen on a 1-minute bar -> market order at the next minute's open)."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import round115 as F  # noqa: E402
R = F.R
CANDS = [("1h", "T0 edge S1 2R"), ("1h", "T0 mid S1 2R"), ("1h", "T0 mid S2 TR"), ("1h", "T2 edge S1 TR"), ("1h", "T2 edge S2 TR"), ("4h", "T0 mid S1 2R")]


def trade(m, B, k, d, level, s1, stop, ex):
    cut, nb, a = B["cut"], B["nb"], B["atr"][k]
    lo, hi = int(cut[k + 1]), int(cut[min(k + 1 + F.LIVE, nb - 1)])
    if hi <= lo:
        return None
    hit = (m.l[lo:hi] <= level) if d > 0 else (m.h[lo:hi] >= level)          # the bid touches the level
    if not hit.any():
        return None
    j = lo + int(np.argmax(hit)) + 1
    if j >= m.n - 1:
        return None
    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
    st = (s1 if d * (px - s1) >= 0.3 * a else px - d * 0.3 * a) if stop == "S1" else px - d * 3 * a
    if d * (px - st) <= 0:
        return None
    if ex == "TR":
        bk = int(np.searchsorted(cut, j, "right")) - 1
        eb = min(int((B["xup"] if d > 0 else B["xdn"])[bk]) + 1, nb)
        eod = eb >= nb
        end, tg = (m.n - 1 if eod else int(cut[eb])), None
    else:
        end, tg, eod = m.n - 1, 2.0, True
    r, x = F.sim(m, j, px, d, st, end, tg, 1.0, eod)
    r15, _ = F.sim(m, j, px, d, st, end, tg, 1.5, eod)
    return r, r15, j, x


def job(a):
    tf, s = a
    flt, ent, stop, ex = s.split()
    m = F.A.R.R28.Mkt("GOLD")
    B = F.bars(m, tf)
    cand = []
    for k, d, edge, mid, s1, gs in F.signals(B):
        if flt != "T0" and B["dir"][flt][k] != d:
            continue
        r = trade(m, B, k, d, edge if ent == "edge" else mid, s1, stop, ex)
        if r is not None:
            cand.append((r[2], k, d, r))
    rows, busy = [], -1
    for j, k, d, r in sorted(cand, key=lambda z: (z[0], z[1])):              # in the order they fill
        if j <= busy:
            continue
        busy = r[3]
        rows.append((tf, s, d, r[0], r[1], m.t[r[2]], m.t[r[3]]))
    return rows


if __name__ == "__main__":
    with Pool(6) as p:
        df = pd.DataFrame(sum(p.map(job, CANDS), []), columns=["tf", "s", "d", "R", "R15", "tin", "tout"])
    df.to_pickle(F.OUT / "botfill.pkl")
    df["per"] = df.tin.map(R.per_of)
    L = ["Check F, bot-style fill on GOLD ($ a $33 trade 2017-22 / 2023-24 / 2025-26; 1.5x spread; trades a week)"]
    for (tf, s), g in df.groupby(["tf", "s"], sort=False):
        v = [g[g.per == p].R.mean() for p in R.PER]
        v15 = [g[g.per == p].R15.mean() for p in R.PER]
        t = [R.st_(g[g.per == p].R)[2] for p in R.PER]
        L.append(f"  {tf} {s:14}: $" + " / ".join(f"{u * R.DOL:+.2f} (t{x:+.1f})" for u, x in zip(v, t)) + " | 1.5x $" + " / ".join(f"{u * R.DOL:+.2f}" for u in v15)
                 + f" | {len(g[g.per.notna()]) / 516:.1f} a week | {'ok' if all(u > 0 for u in v + v15) else 'FAIL'}")
    print("\n".join(L)); (F.OUT / "botfill.txt").write_text("\n".join(L), encoding="utf-8")
