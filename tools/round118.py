"""Round 118: the ICT / SMC chart (order block + inducement + BOS, and the liquidity sweep) on 1h / 4h / daily bars. Plan: results/ROUND118_PLAN.md
    python tools/round118.py [fresh]   -> results/round118/results.txt (+ trades.pkl, not for git)
"""
from __future__ import annotations

import itertools
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round115 as F  # noqa: E402
R, K, Z, A = F.R, F.K, F.Z, F.A

OUT = R.ROOT / "results/round118"
TFS, WARM, LIVE, MINRR = ("1h", "4h", "D"), 260, 60, 1.5
OBG = [("OB", *g) for g in itertools.product((2, 5), ("any", "idm"), ("edge", "mid", "conf"), ("low", "3R"), ("T0", "T2"))]
SWG = [("SW", n, "-", "mkt", t, f) for n, t, f in itertools.product((2, 5), ("low", "3R"), ("T0", "T2"))]
GRID = OBG + SWG
COLS = ["sym", "tf", "g", "k", "d", "R", "R15", "tin", "tout", "ratio", "tgt", "off", "px", "stop", "xpx"]
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def pivots(H, N):
    """True where H[i] is the highest of N bars each side (first one on ties). Only known at i + N."""
    n, out = len(H), np.zeros(len(H), bool)
    for i in range(N, n - N):
        out[i] = H[i] > H[i - N:i].max() and H[i] >= H[i + 1:i + N + 1].max()
    return out


class Side:
    """One side of a market seen as a SELL setup: for buys the prices are flipped (x -> -x), so there is one set of rules."""

    def __init__(self, B, O, d):
        self.d = d
        self.H, self.L = (B["H"], B["L"]) if d < 0 else (-B["L"], -B["H"])
        self.C, self.O = -d * B["C"], -d * O
        self.at, self.nb = B["atr"], B["nb"]
        self.idm = np.flatnonzero(pivots(self.H, 2))

    def zones(self, N):
        """-> (k, zone near edge, zone top, order block bar): close of bar k breaks the last known swing low."""
        lows = pivots(-self.L, N)
        out, pl, used, seen = [], None, True, set()
        for k in range(N, self.nb - 1):
            if lows[k - N]:
                pl, used = k - N, False
            if used or self.C[k] >= self.L[pl]:
                continue
            used = True
            hi = pl + int(np.argmax(self.H[pl:k + 1]))
            ob = next((i for i in range(hi, max(hi - 6, -1), -1) if self.C[i] > self.O[i]), hi)
            lo, top = self.L[ob], max(self.H[ob], self.H[hi])
            if ob in seen or lo <= self.C[k] or k < WARM or not self.at[k] > 0:
                continue
            seen.add(ob)
            out.append((k, lo, top, ob))
        return out

    def sweeps(self, N):
        """-> (k, stop level before the buffer, target): bar k pokes above the last known swing high and closes back below."""
        highs = pivots(self.H, N)
        out, ph, used = [], None, True
        for k in range(N + 1, self.nb - 1):
            if highs[k - 1 - N]:
                ph, used = k - 1 - N, False
            if used or self.H[k] <= self.H[ph]:
                continue
            used = True
            if self.C[k] < self.H[ph] and k >= WARM and self.at[k] > 0:
                out.append((k, self.H[k], self.L[ph:k + 1].min()))
        return out

    def induced(self, ob, b, edge):
        """A small swing high, confirmed before bar b, after the move's lowest bar and below the zone."""
        ext = ob + int(np.argmin(self.L[ob:b]))
        p = self.idm[np.searchsorted(self.idm, ext, "right"):np.searchsorted(self.idm, b - 3, "right")]
        return bool(len(p) and (self.H[p] < edge).any())


def fill_limit(m, d, level, lo, hi):
    """Real prices. -> (minute, price) of the first touch in minutes lo..hi, or None."""
    a, w = lo, 1440
    while a < hi:
        b = min(hi, a + w)
        hit = (m.l[a:b] + m.sp[a:b] <= level) if d > 0 else (m.h[a:b] >= level)
        if hit.any():
            j = a + int(np.argmax(hit))
            return j, (min(level, m.o[j] + m.sp[j]) if d > 0 else max(level, m.o[j]))
        a, w = b, w * 2
    return None


def finish(m, d, j, px, stop, target, a, exit_rule):
    """-> (R, R at 1.5x spread, j, x, stop in ATR, target in R, px, stop, target price) or None if the drawn target is too close."""
    if d * (px - stop) < 0.3 * a:
        stop = px - d * 0.3 * a
    dist = abs(px - stop)
    rr = 3.0 if exit_rule == "3R" else d * (target - px) / dist
    if rr < MINRR:
        return None
    r1, x = F.sim(m, j, px, d, stop, m.n - 1, rr, 1.0, True)
    r15, _ = F.sim(m, j, px, d, stop, m.n - 1, rr, 1.5, True)
    return r1, r15, j, x, dist / a, rr, px, stop, px + d * rr * dist


def ob_trades(m, B, S, zs):
    """Every zone on its own -> {(entry, target): [(k, induced, trade, offset)]}."""
    cut, nb, d = B["cut"], B["nb"], S.d
    sg = -d                                                                      # flipped price -> real price
    out = {}
    for k, lo, top, ob in zs:
        a = S.at[k]
        t0, t1 = int(cut[k + 1]), int(cut[min(k + 1 + LIVE, nb - 1)])
        for ent in ("edge", "mid"):
            lv = lo if ent == "edge" else (lo + top) / 2
            f = fill_limit(m, d, sg * lv, t0, t1)
            if f is None:
                continue
            j, px = f
            b = int(np.searchsorted(cut, j, "right")) - 1                        # the bar of the touch; only bars before it are used
            tgt, idm = S.L[ob:b].min(), S.induced(ob, b, lo)
            for ex in ("low", "3R"):
                r = finish(m, d, j, px, sg * (top + 0.1 * a), sg * tgt, a, ex)
                if r:
                    out.setdefault((ent, ex), []).append((k, idm, r, (lv - S.C[k]) / a))
        near = np.flatnonzero(S.H[k + 1:k + 1 + LIVE] >= lo)
        if len(near):
            b = k + 1 + int(near[0])
            for i in range(b, min(b + 4, nb - 1)):
                if S.C[i] > top:
                    break
                if S.C[i] < lo and S.C[i] < S.O[i]:
                    j = int(cut[i + 1])
                    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                    stop = max(top, S.H[b:i + 1].max()) + 0.1 * a
                    if d * (px - sg * stop) > 0:
                        for ex in ("low", "3R"):
                            r = finish(m, d, j, px, sg * stop, sg * S.L[ob:b].min(), a, ex)
                            if r:
                                out.setdefault(("conf", ex), []).append((k, S.induced(ob, b, lo), r, np.nan))
                    break
    return out


def sw_trades(m, B, S, sw):
    cut, d = B["cut"], S.d
    sg, out = -d, {}
    for k, hi, tgt in sw:
        a, j = S.at[k], int(cut[k + 1])
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        if d * (px - sg * (hi + 0.1 * a)) <= 0:
            continue
        for ex in ("low", "3R"):
            r = finish(m, d, j, px, sg * (hi + 0.1 * a), sg * tgt, a, ex)
            if r:
                out.setdefault(("mkt", ex), []).append((k, True, r, np.nan))
    return out


def task(sym):
    m = R.R28.Mkt(sym)
    rows = []
    for tf in TFS:
        B = F.bars(m, tf)
        sides = [Side(B, m.o[B["cut"]], d) for d in (1, -1)]
        T = {}
        for N in (2, 5):
            for S in sides:
                T["OB", N, S.d] = ob_trades(m, B, S, S.zones(N))
                T["SW", N, S.d] = sw_trades(m, B, S, S.sweeps(N))
        for g, (kind, N, idm, ent, ex, flt) in enumerate(GRID):
            cand = [(r[2], k, d, r, off) for d in (1, -1) for k, ind, r, off in T[kind, N, d].get((ent, ex), [])
                    if (idm != "idm" or ind) and (flt == "T0" or B["dir"]["T2"][k] == d)]
            busy = -1
            for j, k, d, r, off in sorted(cand, key=lambda z: (z[0], z[1])):     # in the order they FILL, one at a time
                if j <= busy:
                    continue
                busy = r[3]
                rows.append((sym, tf, g, k, d, r[0], r[1], m.t[j], m.t[r[3]], r[4], r[5], off, r[6], r[7], r[8]))
    print(f"  {sym}: {len(rows):,} trades", flush=True)
    return rows


def rand_task(a):
    """Each trade moved to a random bar: same side, trend filter, stop in ATR, target in R; limit trades = a limit order as far from that bar's close. 20 runs."""
    sym, tf, flt, TR, seed = a
    m = R.R28.Mkt(sym)
    B = F.bars(m, tf)
    cut, nb = B["cut"], B["nb"]
    rng = np.random.default_rng(seed)
    base = (np.arange(nb) >= WARM) & np.isfinite(B["atr"]) & (np.arange(nb) < nb - 2)
    ok = {d: np.flatnonzero(base & ((B["dir"]["T2"] == d) if flt == "T2" else True)) for d in (1, -1)}
    out = []
    for run in range(20):
        for d, ratio, tgt, off, per in TR:
            for _ in range(30):
                k = int(rng.choice(ok[d]))
                at = B["atr"][k]
                if np.isfinite(off):
                    f = fill_limit(m, d, B["C"][k] - d * off * at, int(cut[k + 1]), int(cut[min(k + 1 + LIVE, nb - 1)]))
                    if f is None:
                        continue
                    j, px = f
                else:
                    j = int(cut[k + 1])
                    px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
                out.append((run, per, F.sim(m, j, px, d, px - d * ratio * at, m.n - 1, tgt, 1.0, True)[0]))
                break
    return out


def name(g):
    kind, N, idm, ent, ex, flt = g
    return f"{'block' if kind == 'OB' else 'sweep'} N{N} {idm} {ent} {ex} {flt}"


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(5) as p:
            df = pd.DataFrame([r for part in p.map(task, R.MARKETS, chunksize=1) for r in part], columns=COLS)
        df.to_pickle(f)
    df["per"] = df.tin.map(R.per_of)
    df = df[df.per.notna()]
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    say("Round 118: order block + inducement + BOS, and the liquidity sweep. $ = R x $33 a trade, today's XM costs. Periods 2017-22 / 2023-24 / 2025-26")
    say("Setting = type, swing size, inducement filter, entry, target (low = the drawn BOS level), trend filter")
    surv, best = [], []
    for grp in R.GROUPS:
        for tf in TFS:
            say(f"=================== {grp} {tf}")
            for gi, gr in enumerate(GRID):
                x = df[(df.grp == grp) & (df.tf == tf) & (df.g == gi)]
                if x.per.nunique() < 3 or len(x) < 10:
                    continue
                ok, s = F.line(name(gr), x)
                best.append((x[x.per == "BUILD"].R.mean(), s, grp, tf))
                say(s + ("  GATE" if ok else ""))
                if ok:
                    surv.append((grp, tf, gi, gr, x))
    say(f"\nTries {len(best)}, gate passes {len(surv)}")
    for grp in R.GROUPS:
        for tf in TFS:
            x = df[(df.grp == grp) & (df.tf == tf)]
            pos = sum(all(x[(x.g == g) & (x.per == p)].R.mean() > 0 for p in R.PER) for g in range(len(GRID)))
            for kind in ("OB", "SW"):
                y = x[x.g.map(lambda g: GRID[g][0]) == kind]
                say(f"  {grp} {tf} {'blocks' if kind == 'OB' else 'sweeps'}: all trades avg $" + " / ".join(f"{y[y.per == p].R.mean() * R.DOL:+.2f}" for p in R.PER) + f", win {100 * (y.R > 0).mean():.0f}%")
            say(f"  {grp} {tf}: settings positive in all 3 periods {pos} of {len(GRID)}")
    say("=================== does each piece help? (all order block trades, $ a trade)")
    G = pd.DataFrame(GRID, columns=["kind", "N", "idm", "ent", "ex", "flt"])
    y = df.join(G, on="g")
    y = y[y.kind == "OB"]
    for grp in R.GROUPS:
        for col in ("idm", "ent", "ex", "flt", "N"):
            say(f"  {grp:6} {col}: " + " | ".join(f"{v}: " + " / ".join(f"{z[z.per == p].R.mean() * R.DOL:+.2f}" for p in R.PER) for v, z in y[y.grp == grp].groupby(col)))
    say("=================== NZDUSD 4h alone (the chart's market)")
    for gi, gr in enumerate(GRID):
        x = df[(df.sym == "NZDUSD") & (df.tf == "4h") & (df.g == gi)]
        if x.per.nunique() == 3:
            say(F.line(name(gr), x)[1])
    say("=================== beats random entries? (20 runs)")
    passed = []
    for grp, tf, gi, gr, x in surv:
        jobs = [(s, tf, gr[5], list(zip(z.d, z.ratio, z.tgt, z.off, z.per)), 118 + i) for i, (s, z) in enumerate(x.groupby("sym"))]
        with Pool(5) as p:
            rr = pd.DataFrame(sum(p.map(rand_task, jobs), []), columns=["run", "per", "R"])
        mu = rr.groupby(["run", "per"]).R.mean().unstack()
        a = [x[x.per == p].R.mean() for p in R.PER]
        beat = [100 * (mu[p] < a[i]).mean() for i, p in enumerate(R.PER)]
        ok = min(beat) >= 90
        say(f"  {grp} {tf} {name(gr)}: $ {' / '.join(f'{v * R.DOL:+.2f}' for v in a)} | random $ {' / '.join(f'{mu[p].mean() * R.DOL:+.2f}' for p in R.PER)} | beats "
            f"{' / '.join(f'{v:.0f}%' for v in beat)} -> {'yes' if ok else 'no'}")
        if ok:
            passed.append((f"{grp} {tf} {name(gr)}", grp, x))
    if not surv:
        say("  none reached this step")
    say("=================== against the bots we have ($ a week, at that bot's own worst drop)")
    if passed:
        with Pool(2) as p:
            kel = K.frame([r for part in p.map(Z.kelt, K.COINS) for r in part])
        gold = K.frame(Z.goldbot())
        base = {"CRYPTO": kel, "GOLD": gold, "FX": pd.concat([kel, gold])}
        for nm, grp, g in passed:
            b = base[grp]
            W = K.frame([(r.sym, r.tin, r.d, r.R, r.tin, r.tout) for r in g.itertuples()])
            k, c, t = ({p: K.curve(q, p) for p in R.PER} for q in (b, W, pd.concat([b, W])))
            eq = lambda q: [q[p][0] * k[p][1] / q[p][1] if q[p][1] < 0 else np.nan for p in R.PER]  # noqa: E731
            say(f"  {nm}: bot " + " / ".join(f"${k[p][0]:+.1f}" for p in R.PER) + " | alone " + " / ".join(f"${v:+.1f}" for v in eq(c)) + " | together "
                + " / ".join(f"${v:+.1f}" for v in eq(t)) + f" | adds money: {all(v > k[p][0] for v, p in zip(eq(t), R.PER))}")
    else:
        say("  none reached this step")
    say("=================== NZDUSD 4h trades in November 2026 (the chart's dates; our data ends before its December trade)")
    x = df[(df.sym == "NZDUSD") & (df.tf == "4h") & (df.tin >= "2026-11-10")]
    for r in x.drop_duplicates(["tin", "d", "px", "xpx"]).sort_values("tin").itertuples():
        say(f"  {name(GRID[r.g]):32} {'buy ' if r.d > 0 else 'sell'} {r.tin} at {r.px:.5f} stop {r.stop:.5f} target {r.xpx:.5f} ({r.tgt:.1f}R) -> out {r.tout} {r.R:+.2f}R ${r.R * R.DOL:+.0f}")
    say("=================== top 8 settings by 2017-22 $ a trade (for information)")
    for _, s, grp, tf in sorted(best, key=lambda z: -np.nan_to_num(z[0], nan=-9))[:8]:
        say(f"  {grp} {tf} {s.strip()}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
