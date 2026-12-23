"""Round 118 extra: random baseline and the opposite trade. Plan: results/ROUND118_PLAN.md (added section)."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round118 as Q
R = Q.R


def load():
    df = pd.read_pickle(Q.OUT / "trades.pkl")
    df["per"] = df.tin.map(R.per_of)
    return df[df.per.notna()]


def fade(sym):
    df = load(); df = df[df.sym == sym]
    m = R.R28.Mkt(sym)
    memo, rows = {}, []
    J = np.searchsorted(m.t, df.tin.to_numpy().astype(m.t.dtype))
    for (tf, g), ix in df.groupby(["tf", "g"]).indices.items():
        busy = -1
        x = df.iloc[ix]
        for j0, d0, st0, tp0, per in zip(J[ix], x.d, x.stop, x.xpx, x.per):
            j, d = int(j0) + 1, -d0
            if j <= busy or j >= m.n - 1:
                continue
            key = (j, d, st0, tp0)
            if key not in memo:
                px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                rr = d * (st0 - px) / abs(px - tp0) if d * (px - tp0) > 0 else 0
                memo[key] = None if rr <= 0.02 else Q.F.sim(m, j, px, d, tp0, m.n - 1, rr, 1.0, True) + (Q.F.sim(m, j, px, d, tp0, m.n - 1, rr, 1.5, True)[0],)
            r = memo[key]
            if r is None:
                continue
            busy = r[1]
            rows.append((sym, tf, g, per, r[0], r[2]))
    return rows


def rnd(a):
    sym, tf = a
    df = load(); out = []
    rng = np.random.default_rng(5)
    for g, gr in enumerate(Q.GRID):
        if gr[0] == "OB" and gr[1] == 2 and gr[2] == "any" and gr[4] == "3R" and gr[5] == "T0":
            x = df[(df.sym == sym) & (df.tf == tf) & (df.g == g)]
            y = x.iloc[np.sort(rng.choice(len(x), min(300, len(x)), replace=False))]
            z = Q.rand_task((sym, tf, "T0", list(zip(y.d, y.ratio, y.tgt, y.off, y.per)), 7))
            z = [q[2] for q in z]
            out.append((sym, tf, gr[3], len(x), x.R.sum(), (x.R > 0).sum(), len(z), sum(z), sum(v > 0 for v in z)))
    return out


if __name__ == "__main__":
    grp = {s: g for g, ss in R.GROUPS.items() for s in ss}
    with Pool(8) as p:
        a = p.map_async(fade, R.MARKETS, chunksize=1)
        b = p.map_async(rnd, [(s, tf) for tf in ("1h", "4h", "D") for s in R.MARKETS], chunksize=1)
        fd, rn = sum(a.get(), []), sum(b.get(), [])
    L = ["Random baseline (block trades, N2, no filters, 3R): $ a trade and win rate"]
    r = pd.DataFrame(rn, columns=["sym", "tf", "ent", "n", "s", "w", "rn", "rs", "rw"]); r["grp"] = r.sym.map(grp)
    for (g, tf, e), z in r.groupby(["grp", "tf", "ent"]):
        z = z[["n", "s", "w", "rn", "rs", "rw"]].sum()
        L.append(f"  {g:6} {tf:2} {e:4}: chart setup ${z.s / z.n * R.DOL:+6.2f} win {100 * z.w / z.n:.0f}% (n{int(z.n)}) | random ${z.rs / z.rn * R.DOL:+6.2f} win {100 * z.rw / z.rn:.0f}%")
    f = pd.DataFrame(fd, columns=["sym", "tf", "g", "per", "R", "R15"]); f["grp"] = f.sym.map(grp)
    L.append("The opposite trade")
    n = ps = 0
    for (g, tf), y in f.groupby(["grp", "tf"]):
        pos = 0
        for gi, x in y.groupby("g"):
            if x.per.nunique() < 3: continue
            n += 1
            ok, s = Q.F.line(Q.name(Q.GRID[gi]), x)
            pos += all(x[x.per == q].R.mean() > 0 for q in R.PER)
            if ok: ps += 1; L.append(f"  GATE {g} {tf} {s}")
        L.append(f"  {g} {tf}: all trades avg $" + " / ".join(f"{y[y.per == q].R.mean() * R.DOL:+.2f}" for q in R.PER) + f", win {100 * (y.R > 0).mean():.0f}%, settings positive in all periods {pos}")
    L.append(f"  tries {n}, gate passes {ps}")
    print("\n".join(L)); (Q.OUT / "extra.txt").write_text("\n".join(L), encoding="utf-8")
