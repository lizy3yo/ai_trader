"""Round 112: an analyst bot that re-checks the market on a timer (SCORE, PICKER) + 7 new strategy ideas.

Plan (written before any result): results/ROUND112_PLAN.md
    python tools/round112.py [fresh]   -> results/round112/results.txt (+ trades.pkl, not for git)
"""
from __future__ import annotations

import itertools
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round99b as K  # noqa: E402
import round105 as Z  # noqa: E402

OUT = R.ROOT / "results/round112"
WARM = 260
SESS = {"ASIA": (0, 540), "LON": (540, 840), "NY": (840, 1375)}          # minutes after 18:00 New York
PICKS = list(itertools.product((1, 4), (20, 60, 120), (1, 2), ("long", "any")))
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def back(x, n):
    return np.r_[np.full(n, np.nan), x[:-n]]


def roll(x, n, f):
    return getattr(pd.Series(x).rolling(n), f)().to_numpy()


def label(B):
    """Trading day of each daily bar (a bar starts at 17:00 New York the evening before)."""
    return pd.DatetimeIndex((B["t"] + np.timedelta64(7, "h")).astype("datetime64[D]"))


def score(B):
    H, Lo, C = B["H"], B["L"], B["C"]
    e20, e50, e200 = ema(C, 20), ema(C, 50), ema(C, 200)
    hh, ll = back(roll(H, 20, "max"), 1), back(roll(Lo, 20, "min"), 1)
    brk = pd.Series(np.where(C > hh, 1.0, np.where(C < ll, -1.0, np.nan))).ffill().fillna(0).to_numpy()
    macd = ema(C, 12) - ema(C, 26)
    up, dn = np.r_[0, np.diff(H)], np.r_[0, -np.diff(Lo)]
    di = Z.wilder(np.where((up > dn) & (up > 0), up, 0.0), 14) - Z.wilder(np.where((dn > up) & (dn > 0), dn, 0.0), 14)
    v = [C - e20, e20 - e50, C - e200, C - back(C, 20), C - back(C, 100), brk, macd - ema(macd, 9), di, C - ema(C, 120), C - back(C, 5)]
    return np.nan_to_num(np.sign(np.array(v))).mean(axis=0)


def semi(m, B, n):
    """z-score of (up - down variance) / total variance of 5-minute moves over n days."""
    k5 = (m.t.astype("datetime64[m]").astype("int64")) // 5
    i = np.flatnonzero(np.r_[k5[1:] != k5[:-1], True])
    r = np.diff(np.log(m.c[i]))
    ok = np.diff(m.t[i]) <= np.timedelta64(10, "m")
    b = np.searchsorted(B["cut"], i[1:], "right") - 1
    ok &= b >= 0
    up = np.bincount(b[ok], np.where(r > 0, r * r, 0)[ok], B["nb"])
    dn = np.bincount(b[ok], np.where(r < 0, r * r, 0)[ok], B["nb"])
    up, dn = roll(up, n, "sum"), roll(dn, n, "sum")
    x = pd.Series((up - dn) / (up + dn))
    return ((x - x.shift(1).rolling(120).mean()) / x.shift(1).rolling(120).std()).to_numpy()


def ideas(m, tf, B, crypto):
    """yield (family, setting, d, entry mask, exit mask or None, hold bars)."""
    C = B["C"]
    S = score(B)
    if tf == "D":
        fri = np.asarray(label(B).weekday == 4)
        grids = (("D", np.ones(len(C), bool)), ("W", fri))
    else:
        grids = ((tf, np.ones(len(C), bool)),)
    for (g, on), th, d in itertools.product(grids, (0.8, 1.0), (1, -1)):
        yield "SCORE", f"{g} {th:g}", d, on & (d * S >= th - 1e-9), on & (d * S <= 1e-9), 0
    if tf == "1h":
        return
    e10, e20, e50, e200 = ema(C, 10), ema(C, 20), ema(C, 50), ema(C, 200)
    for n, th, d in itertools.product((20, 50), (0.3, 0.5), (1, -1)):
        net = C - back(C, n)
        er = np.abs(net) / roll(np.abs(np.diff(C, prepend=np.nan)), n, "sum")
        yield "SMOOTH", f"{tf} {n} {th}", d, Z.onset((er >= th) & (d * net > 0) & (d * (C - e20) > 0)), d * (C - e20) < 0, 0
    per = 6 if tf == "4h" else 1
    for n, tr, d in itertools.product((10, 20), ("plain", "trend"), (1, -1)):
        w = n * per
        at = C <= roll(C, w, "min") if d > 0 else C >= roll(C, w, "max")
        if tr == "trend":
            at = at & (d * (C - e200) > 0)
        yield "DIP", f"{tf} {n} {tr}", d, at, d * (C - e10) > 0, 0
    rng = B["atr"] / C
    quiet = rng < back(roll(rng, 250 * per, "median"), 1)
    for d in (1, -1):
        yield "QUIET", tf, d, Z.onset(quiet & (d * (C - e50) > 0)), d * (C - e50) < 0, 0
    if tf != "D":
        return
    s = np.sign(np.diff(C, prepend=np.nan))
    for n, mode, d in itertools.product((1, 5), ("follow", "fade"), (1, -1)):
        yield "SEMI", f"{n}d {mode}", d, (d if mode == "follow" else -d) * semi(m, B, n) > 1, None, 5
    for n, mode, d in itertools.product((3, 5), ("follow", "fade"), (1, -1)):
        yield "STREAK", f"{n} {mode}", d, (d if mode == "follow" else -d) * roll(s, n, "sum") == n, None, 3
    if crypto:
        wk = C - back(C, 5)
        for hold, mode, d in itertools.product((2, 3), ("follow", "fade"), (1, -1)):
            yield "WKND", f"{hold}d {mode}", d, fri & ((d if mode == "follow" else -d) * wk > 0), None, hold


def run(m, B, ent, ex, d, hold, meta=None):
    cut, nb, A = B["cut"], B["nb"], B["atr"]
    ent = np.flatnonzero(ent & (np.arange(nb) >= WARM) & np.isfinite(A) & (A > 0))
    exi = None if ex is None else np.flatnonzero(ex)
    rows, k0 = [], WARM
    while True:
        p = int(np.searchsorted(ent, k0))
        if p >= len(ent) or ent[p] + 1 >= nb:
            break
        k = int(ent[p])
        if exi is None:
            eb = k + 1 + hold
        else:
            q = int(np.searchsorted(exi, k, "right"))
            eb = int(exi[q]) + 1 if q < len(exi) else nb
        eod = eb >= nb
        j, end = int(cut[k + 1]), (m.n - 1 if eod else int(cut[eb]))
        R1, x = R.sim(m, j, end, d, 3 * A[k], None, 1.0, eod)
        R15, _ = R.sim(m, j, end, d, 3 * A[k], None, 1.5, eod)
        rows.append((B["t"][k], k, d, R1, R15, min(eb, nb - 1) - (k + 1)))
        if meta is not None:
            meta.append((j, x))
        k0 = max((int(np.searchsorted(cut, x, "right")) - 1) if x < end else eb - 1, k + 1)
    return rows


def sessions(m):
    t = m.t + np.timedelta64(6, "h")
    day = t.astype("datetime64[D]")
    mn = ((t - day) / np.timedelta64(1, "m")).astype(int)
    for nm, (a, b) in SESS.items():
        idx = np.flatnonzero((mn >= a) & (mn < b))
        st = np.flatnonzero(np.r_[True, day[idx][1:] != day[idx][:-1]])
        i0, i1 = idx[st], idx[np.r_[st[1:] - 1, len(idx) - 1]]
        good = (i1 - i0) > 0.6 * (b - a)
        i0, i1 = i0[good], i1[good]
        r = m.c[i1] / m.o[i0] - 1
        for n in (20, 60):
            past = back(roll(r, n, "mean"), 1)
            for d in (1, -1):
                rows = []
                for q in np.flatnonzero(d * past > 0):
                    dist = m.atr[m.di[i0[q]]]
                    if np.isfinite(dist) and dist > 0:
                        v = [R.sim(m, int(i0[q]), int(i1[q]), d, dist, None, mu, False)[0] for mu in (1.0, 1.5)]
                        rows.append((m.t[i0[q]], -1, d, v[0], v[1], 0))
                yield f"{nm} {n}", d, rows


def daily(sym):
    B = R.make_bars(R.R28.Mkt(sym), "D")
    return sym, label(B), B["C"]


def picks(closes):
    """-> {sym: {setting: {d: (entry dates, exit dates)}}}; decisions only on Fridays, from closes known by then."""
    P = pd.DataFrame({s: pd.Series(c, index=i) for s, i, c in closes}).sort_index()
    P = P[P.index.weekday < 5].ffill()
    sd = np.log(P).diff().rolling(120).std()
    fr = P.index[P.index.weekday == 4]
    out = {s: {} for s in P}
    for wk, n, top, side in PICKS:
        z = (np.log(P).diff(n) / (sd * np.sqrt(n))).loc[fr[::wk]]
        rk = (z if side == "long" else z.abs()).rank(axis=1, ascending=False)
        for s in P:
            held = (rk[s] <= top) & (z[s] > 0 if side == "long" else z[s].notna())
            out[s][f"{wk}w {n} top{top} {side}"] = {
                d: (z.index[held & (d * z[s] > 0)], z.index[~(held & (d * z[s] > 0))]) for d in ((1,) if side == "long" else (1, -1))}
    return out


def picker(m, B, pk):
    lb = label(B)
    for key, sides in pk.items():
        for d, (a, b) in sides.items():
            yield key, d, lb.isin(a), lb.isin(b)


def task(a):
    sym, pk = a
    m = R.R28.Mkt(sym)
    out = []
    for tf in R.TFS:
        B = R.make_bars(m, tf)
        for fam, p, d, en, ex, hold in ideas(m, tf, B, sym in K.COINS):
            out += [(sym, tf, fam, p, "L" if d > 0 else "S", *r) for r in run(m, B, en, ex, d, hold)]
        if tf == "D":
            for p, d, en, ex in picker(m, B, pk):
                out += [(sym, tf, "PICKER", p, "LS", *r) for r in run(m, B, en, ex, d, 0)]
    for p, d, rows in sessions(m):
        out += [(sym, "S", "SESS", p, "L" if d > 0 else "S", *r) for r in rows]
    print(f"  {sym}: {len(out):,} trades", flush=True)
    return out


def trades_meta(sym, key, pk):
    tf, fam, p, side = key
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, tf)
    src = ([("PICKER", q, d, en, ex, 0) for q, d, en, ex in picker(m, B, pk)] if fam == "PICKER" else ideas(m, tf, B, sym in K.COINS))
    out = []
    for f, q, d, en, ex, hold in src:
        if f == fam and q == p and (fam == "PICKER" or (d > 0) == (side == "L")):
            meta = []
            rows = run(m, B, en, ex, d, hold, meta)
            out += [(sym, r[0], r[2], r[3], m.t[j], m.t[x]) for r, (j, x) in zip(rows, meta)]
    return out


def main():
    with Pool(4) as p:
        pk = picks(p.map(daily, R.MARKETS, chunksize=1))
        f = OUT / "trades.pkl"
        if f.exists() and "fresh" not in sys.argv:
            df = pd.read_pickle(f)
        else:
            rows = [r for part in p.map(task, [(s, pk[s]) for s in R.MARKETS], chunksize=1) for r in part]
            df = pd.DataFrame(rows, columns=["sym", "tf", "fam", "p", "side", "t", "k", "d", "R1", "R15", "hb"])
            df.to_pickle(f)
    df["per"] = df.t.map(R.per_of)
    df = df[df.per.notna()].reset_index(drop=True)
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    df.loc[df.fam == "PICKER", "grp"] = "ALL"
    say("Round 112: analyst bot + new strategies. Today's XM costs, $ = R x $33 a trade. B = 2017-22, C = 2023-24, E = 2025-26")
    keys, surv, tries, nb = ["tf", "fam", "p", "side"], [], 0, 0
    for grp in ("ALL", "FX", "GOLD", "CRYPTO"):
        say(f"=================== {grp}")
        for fam, F in df[df.grp == grp].groupby("fam", sort=False):
            pos, best, n = 0, [], 0
            for key, g in F.groupby(keys, sort=False):
                n += 1
                r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
                r15 = [R.st_(g[g.per == p].R15)[1] for p in R.PER]
                a3 = all(r[p][1] > 0 for p in R.PER)
                pos += a3
                ok = bool(r["BUILD"][0] >= 100 and r["BUILD"][2] >= 2 and a3 and all(v > 0 for v in r15))
                best.append((ok, a3, r["BUILD"][2] if r["BUILD"][0] >= 30 else -9, key, g, r15))
                if ok:
                    surv.append((grp, key, g))
            tries, nb = tries + n, nb + pos
            say(f"  {fam:7} {n:3d} tries | $ a trade " + " / ".join(f"{F[F.per == p].R1.mean() * R.DOL:+.2f}" for p in R.PER)
                + f" | positive in all periods {pos} | gate {sum(b[0] for b in best)}")
            for ok, a3, t, key, g, r15 in sorted(best, key=lambda b: (-b[0], -b[1], -b[2]))[:max(2, sum(b[0] for b in best))]:
                say(f"     {' '.join(key):28} | {R.fmt(g, 'BUILD')} | {R.fmt(g, 'CHECK')} | {R.fmt(g, 'EXAM')} | 1.5x "
                    + " ".join(f"{v:+.2f}" for v in r15) + ("  GATE" if ok else ""))
    say(f"Tries {tries}, positive in all three periods {nb}, gate passes {len(surv)}")
    say("=================== random-entry control (same side, stop and holding time, start within 60 days)")
    passed = []
    for grp, key, g in surv:
        if key[1] == "SESS":
            say(f"  {grp} {' '.join(key)}: session trade, needs its own control")
            continue
        draws = int(min(200, max(40, 400_000 // len(g))))
        args = [(s, key[0], "-", "P", "-", list(zip(gs.k, gs.d, gs.hb)), draws, 112 + i) for i, (s, gs) in enumerate(g.groupby("sym"))]
        with Pool(4) as p:
            parts = dict(p.map(R.rand_task, args, chunksize=1))
        beats = []
        for ps in (("BUILD",), ("CHECK", "EXAM")):
            msk = {s: g[g.sym == s].per.isin(ps).to_numpy() for s in parts}
            act = np.concatenate([g[g.sym == s].R1.to_numpy()[msk[s]] for s in parts])
            rnd = np.concatenate([parts[s][:, msk[s]] for s in parts], axis=1)
            beats.append((100 * (act.mean() > np.nanmean(rnd, axis=1)).mean(), np.nanmean(rnd)))
        ok = min(b[0] for b in beats) >= 90
        say(f"  {grp:6} {' '.join(key):30}: beats {beats[0][0]:3.0f}% / {beats[1][0]:3.0f}% (random {beats[0][1]:+.2f} / {beats[1][1]:+.2f}R) -> {'PASS' if ok else 'fail'}")
        if ok:
            passed.append((grp, key, g))
    say("=================== does it add money to the bot we already have? ($ a week at that bot's own worst drop)")
    with Pool(4) as p:
        kel = K.frame([r for part in p.map(Z.kelt, K.COINS) for r in part])
    gold = K.frame(Z.goldbot())
    base = {"CRYPTO": kel, "GOLD": gold, "ALL": pd.concat([kel, gold]), "FX": pd.concat([kel, gold])}
    for grp, key, g in passed:
        ss = sorted(set(g.sym))
        with Pool(4) as p:
            rows = [r for part in p.starmap(trades_meta, [(s, key, pk[s]) for s in ss]) for r in part]
        kw, res, adds = Z.adds_money(base[grp], rows)
        sh = g.assign(R=g.R1).groupby("sym").R.agg(["size", "mean"])
        say(f"  {grp:6} {' '.join(key):30}: bot alone " + " | ".join(f"${kw[p][0]:+5.1f}" for p in R.PER) + "  together "
            + " | ".join(f"${v:+5.1f}" for v in res) + f" -> {'ADDS MONEY' if adds else 'no'}")
        say("         by market: " + ", ".join(f"{s} {int(r['size'])} x {r['mean']:+.2f}R" for s, r in sh.iterrows()))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
