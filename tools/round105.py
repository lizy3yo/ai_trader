"""Round 105: trend-indicator zoo (12 untested families) - hunt for a new winner that adds money to the live bots.

Plan (written before any result): results/ROUND105_PLAN.md
    python tools/round105.py [fresh]   -> results/round105/results.txt (+ trades.pkl, not for git)
Today's XM costs (round 27 "today") and 1.5 x spread; stops on the minute path. Live bots untouched.
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round99b as K  # noqa: E402

OUT = R.ROOT / "results/round105"
OUT.mkdir(parents=True, exist_ok=True)
TFS = ("1h", "4h", "D")
FAMS = {"AROON": (25, 50), "VORTEX": (14, 28), "LINREG": (50, 100), "KAMA": (10, 30), "SUPERT": ((10, 3), (20, 4)),
        "HULL": (55, 100), "ICHI": ((9, 26, 52), (20, 60, 120)), "PSAR": ((0.02, 0.2), (0.01, 0.1)), "HEIKIN": (2, 3),
        "TRIX": (15, 30), "TSMOM": (100, 300), "CCI": (20, 50)}
SIDES = {"L": 1, "S": -1}
EXITS = ("X1", "X2")
WARM = 310
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def xup(a, b):
    """a crosses above b at this bar (b may be a number)."""
    b = np.broadcast_to(b, a.shape)
    return np.r_[False, (a[:-1] <= b[:-1]) & (a[1:] > b[1:])]


def onset(c):
    c = np.nan_to_num(c.astype(float)).astype(bool)
    return c & ~np.r_[False, c[:-1]]


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def tr_of(H, Lo, C):
    pc = np.r_[np.nan, C[:-1]]
    return np.nanmax(np.c_[H - Lo, np.abs(H - pc), np.abs(Lo - pc)], axis=1)


def wma(x, n):
    w = np.arange(1, n + 1, dtype=float)
    out = np.full(len(x), np.nan)
    out[n - 1:] = np.convolve(x, w[::-1] / w.sum(), "valid")
    return out


def signals(fam, p, B):
    """-> entL, exL, entS, exS (bool arrays over bars)."""
    O, H, Lo, C = B["O"], B["H"], B["L"], B["C"]
    nb = len(C)
    Hs, Ls, Cs = pd.Series(H), pd.Series(Lo), pd.Series(C)
    if fam == "AROON":
        n = p
        up = Hs.rolling(n + 1).apply(lambda w: n - np.argmax(w[::-1]), raw=True).to_numpy() * 100 / n
        dn = Ls.rolling(n + 1).apply(lambda w: n - np.argmin(w[::-1]), raw=True).to_numpy() * 100 / n
        return onset((up > dn) & (up >= 70)), dn > up, onset((dn > up) & (dn >= 70)), up > dn
    if fam == "VORTEX":
        n = p
        tr = pd.Series(tr_of(H, Lo, C)).rolling(n).sum()
        vp = (Hs - Ls.shift(1)).abs().rolling(n).sum() / tr
        vm = (Ls - Hs.shift(1)).abs().rolling(n).sum() / tr
        vp, vm = vp.to_numpy(), vm.to_numpy()
        return xup(vp, vm), vm > vp, xup(vm, vp), vp > vm
    if fam == "LINREG":
        n = p
        i = np.arange(nb, dtype=float)
        sy = Cs.rolling(n).sum().to_numpy()
        siy = pd.Series(i * C).rolling(n).sum().to_numpy()
        si = n * i - n * (n - 1) / 2
        slope = (siy - si * sy / n) / (n * (n * n - 1) / 12)
        return xup(slope, 0.0), slope < 0, xup(-slope, 0.0), slope > 0
    if fam == "KAMA":
        n = p
        ch = np.abs(C - np.r_[np.full(n, np.nan), C[:-n]])
        vol = pd.Series(np.abs(np.diff(C, prepend=np.nan))).rolling(n).sum().to_numpy()
        er = np.where(vol > 0, ch / vol, 0.0)
        sc = (er * (2 / 3 - 2 / 31) + 2 / 31) ** 2
        k = np.full(nb, np.nan)
        k[n] = C[n]
        for t in range(n + 1, nb):
            k[t] = k[t - 1] + sc[t] * (C[t] - k[t - 1])
        kp = np.r_[np.nan, k[:-1]]
        return onset((C > k) & (k > kp)), C < k, onset((C < k) & (k < kp)), C > k
    if fam == "SUPERT":
        n, mlt = p
        a = wilder(tr_of(H, Lo, C), n)
        hl2 = (H + Lo) / 2
        ub, lb = hl2 + mlt * a, hl2 - mlt * a
        fu, fl, tr = ub.copy(), lb.copy(), np.ones(nb)
        for t in range(1, nb):
            fu[t] = ub[t] if (ub[t] < fu[t - 1] or C[t - 1] > fu[t - 1]) else fu[t - 1]
            fl[t] = lb[t] if (lb[t] > fl[t - 1] or C[t - 1] < fl[t - 1]) else fl[t - 1]
            tr[t] = 1 if C[t] > fu[t - 1] else (-1 if C[t] < fl[t - 1] else tr[t - 1])
        return onset(tr > 0), tr < 0, onset(tr < 0), tr > 0
    if fam == "HULL":
        n = p
        h = wma(2 * wma(C, n // 2) - wma(C, n), int(np.sqrt(n)))
        rise = h > np.r_[np.nan, h[:-1]]
        fall = h < np.r_[np.nan, h[:-1]]
        return onset(rise), fall, onset(fall), rise
    if fam == "ICHI":
        a, b, c = p
        mid = lambda n: ((Hs.rolling(n).max() + Ls.rolling(n).min()) / 2).to_numpy()  # noqa: E731
        ten, kij, sb = mid(a), mid(b), mid(c)
        sa = (ten + kij) / 2
        top = np.fmax(np.r_[np.full(b, np.nan), sa[:-b]], np.r_[np.full(b, np.nan), sb[:-b]])
        bot = np.fmin(np.r_[np.full(b, np.nan), sa[:-b]], np.r_[np.full(b, np.nan), sb[:-b]])
        return (onset((C > top) & (C > kij) & (ten > kij)), C < kij,
                onset((C < bot) & (C < kij) & (ten < kij)), C > kij)
    if fam == "PSAR":
        af0, afm = p
        tr, sar = np.ones(nb), np.empty(nb)
        sar[0], ep, af, up = Lo[0], H[0], af0, True
        for t in range(1, nb):
            s = sar[t - 1] + af * (ep - sar[t - 1])
            if up:
                s = min(s, Lo[t - 1], Lo[t - 2] if t > 1 else Lo[t - 1])
                if Lo[t] < s:
                    up, s, ep, af = False, ep, Lo[t], af0
                elif H[t] > ep:
                    ep, af = H[t], min(af + af0, afm)
            else:
                s = max(s, H[t - 1], H[t - 2] if t > 1 else H[t - 1])
                if H[t] > s:
                    up, s, ep, af = True, ep, H[t], af0
                elif Lo[t] < ep:
                    ep, af = Lo[t], min(af + af0, afm)
            sar[t], tr[t] = s, 1 if up else -1
        return onset(tr > 0), tr < 0, onset(tr < 0), tr > 0
    if fam == "HEIKIN":
        k = p
        hc = (O + H + Lo + C) / 4
        ho = pd.Series(np.r_[(O[0] + C[0]) / 2, hc[:-1]]).ewm(alpha=0.5, adjust=False).mean().to_numpy()
        bull, bear = hc > ho, hc < ho
        upc = bull & (Lo >= np.minimum(ho, hc))
        dnc = bear & (H <= np.maximum(ho, hc))
        ru = pd.Series(upc.astype(float)).rolling(k).sum().to_numpy() == k
        rd = pd.Series(dnc.astype(float)).rolling(k).sum().to_numpy() == k
        return onset(ru), bear, onset(rd), bull
    if fam == "TRIX":
        n = p
        e = pd.Series(np.log(C))
        for _ in range(3):
            e = e.ewm(span=n, adjust=False).mean()
        x = e.diff().to_numpy()
        return xup(x, 0.0), x < 0, xup(-x, 0.0), x > 0
    if fam == "TSMOM":
        n = p
        m = C - np.r_[np.full(n, np.nan), C[:-n]]
        return onset(m > 0), m < 0, onset(m < 0), m > 0
    if fam == "CCI":
        n = p
        tp = pd.Series((H + Lo + C) / 3)
        md = tp.rolling(n).apply(lambda w: np.abs(w - w.mean()).mean(), raw=True)
        cci = ((tp - tp.rolling(n).mean()) / (0.015 * md)).to_numpy()
        return xup(cci, 100.0), cci < 0, xup(-cci, 100.0), cci > 0
    raise ValueError(fam)


def run_cfg(m, B, ent, ex, d, chand, meta=None):
    cut, nb, A, C = B["cut"], B["nb"], B["atr"], B["C"]
    ok = (np.arange(nb) >= WARM) & np.isfinite(A) & (A > 0)
    ent = np.flatnonzero(ent & ok)
    exi = np.flatnonzero(np.nan_to_num(ex.astype(float)).astype(bool))
    rows, k0 = [], WARM
    while True:
        p = int(np.searchsorted(ent, k0))
        if p >= len(ent) or ent[p] + 1 >= nb:
            break
        k = int(ent[p])
        j = int(cut[k + 1])
        dist = 3 * A[k]
        q = int(np.searchsorted(exi, k, "right"))
        e = int(exi[q]) if q < len(exi) else nb - 1
        if chand:
            cc = d * C[k:e + 1]
            hit = np.flatnonzero(cc[1:] < np.maximum.accumulate(cc)[:-1] - dist)
            if len(hit):
                e = k + 1 + int(hit[0])
        eb = e + 1 if q < len(exi) or chand and e < nb - 1 else nb
        eod = eb >= nb
        end = m.n - 1 if eod else int(cut[eb])
        R1, x = R.sim(m, j, end, d, dist, None, 1.0, eod)
        R15, _ = R.sim(m, j, end, d, dist, None, 1.5, eod)
        rows.append((k, d, R1, R15, min(eb, nb - 1) - (k + 1)))
        if meta is not None:
            meta.append((j, x))
        xb = int(np.searchsorted(cut, x, "right")) - 1
        k0 = max(xb if x < end else eb - 1, k + 1)
    return rows


def bars(m, tf):
    B = R.make_bars(m, tf)
    B["O"] = m.o[B["cut"]]
    return B


def task(sym):
    m = R.R28.Mkt(sym)
    out = []
    for tf in TFS:
        B = bars(m, tf)
        for fam, ps in FAMS.items():
            for p in ps:
                eL, xL, eS, xS = signals(fam, p, B)
                for side, d in SIDES.items():
                    for xx in EXITS:
                        for k, dd, R1, R15, hb in run_cfg(m, B, eL if d > 0 else eS, xL if d > 0 else xS, d, xx == "X2"):
                            out.append((sym, tf, fam, str(p), side, xx, B["t"][k], k, dd, R1, R15, hb))
        print(f"  {sym} {tf}: {len(out)} trades so far", flush=True)
    return out


def trades_meta(sym, tf, fam, p, side, xx):
    m = R.R28.Mkt(sym)
    B = bars(m, tf)
    pv = [q for q in FAMS[fam] if str(q) == p][0]
    eL, xL, eS, xS = signals(fam, pv, B)
    d = SIDES[side]
    meta = []
    rows = run_cfg(m, B, eL if d > 0 else eS, xL if d > 0 else xS, d, xx == "X2", meta)
    return [(sym, B["t"][r[0]], r[1], r[2], m.t[j], m.t[x]) for r, (j, x) in zip(rows, meta)]


def goldbot(sym="GOLD"):
    """Gold bot rule: 1h close crosses above the prior 360-bar high while above EMA400; 3-ATR stop, 5-ATR target."""
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, "1h")
    C, cut, nb, A = B["C"], B["cut"], B["nb"], B["atr"]
    hh = pd.Series(B["H"]).rolling(360).max().shift(1).to_numpy()
    ema = pd.Series(C).ewm(span=400, adjust=False).mean().to_numpy()
    bu = xup(C, hh) & (C > ema)
    bu[:2000] = False
    rows, busy = [], -1
    for k in np.flatnonzero(bu):
        if k + 1 >= nb or cut[k + 1] <= busy or not np.isfinite(A[k]):
            continue
        j = int(cut[k + 1])
        r1, x = R.sim(m, j, m.n - 1, 1, 3 * A[k], 5 / 3, 1.0, True)
        rows.append((sym, B["t"][k], 1, r1, m.t[j], m.t[x]))
        busy = x
    return rows


def kelt(sym):
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, "4h")
    return [(sym, *r[:3], m.t[r[3]], m.t[r[4]]) for r in K.keltner(m, B)]


def adds_money(base, rows):
    F = K.frame(rows)
    kw = {p: K.curve(base, p) for p in R.PER}
    res = []
    for p in R.PER:
        cw = K.curve(pd.concat([base, F]), p)
        res.append(cw[0] * (kw[p][1] / cw[1]) if cw[1] < 0 else np.nan)
    return kw, res, all(res[i] > kw[p][0] for i, p in enumerate(R.PER))


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            rows = [r for part in p.map(task, R.MARKETS) for r in part]
        df = pd.DataFrame(rows, columns=["sym", "tf", "fam", "p", "side", "exit", "t", "k", "d", "R1", "R15", "hb"])
        for c in ("sym", "tf", "fam", "p", "side", "exit"):
            df[c] = df[c].astype("category")
        df.to_pickle(f)
    df["per"] = df.t.map(R.per_of)
    df = df[df.per.notna()].reset_index(drop=True)
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss}).astype(str)
    say("Round 105: trend-indicator zoo - today's XM costs, $ = R x $33 a trade (x 0.30 for the $500 x 2% account)")
    say(f"Trades: {len(df):,}. B = 2017-22, C = 2023-24, E = 2025-26. Exits X1 own signal, X2 + 3-ATR close chandelier.")
    say()
    for col, title in (("fam", "by family"), ("tf", "by bar size"), ("side", "by side")):
        say(f"=================== {title} ($ a trade, all other settings pooled)")
        for grp in R.GROUPS:
            G = df[df.grp == grp]
            for v, S in G.groupby(col, observed=True):
                say(f"  {grp:6} {str(v):7} " + "  ".join(f"{p[:1]} ${S[S.per == p].R1.mean() * R.DOL:+6.2f}" for p in R.PER)
                    + f"  win {100 * (S.R1 > 0).mean():.0f}%")
            say()
    keys = ["tf", "fam", "p", "side", "exit"]
    surv = []
    for grp in R.GROUPS:
        G = df[df.grp == grp]
        allp, lines, total = 0, [], 0
        for key, g in G.groupby(keys, observed=True):
            total += 1
            r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
            r15 = {p: R.st_(g[g.per == p].R15)[1] for p in R.PER}
            allp += all(r[p][1] > 0 for p in R.PER)
            ok = (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0
                  and r["EXAM"][1] > 0 and all(r15[p] > 0 for p in R.PER))
            if ok:
                surv.append((grp, key, g))
                lines.append(f"  {' '.join(map(str, key)):34} | {R.fmt(g, 'BUILD')} | {R.fmt(g, 'CHECK')} | {R.fmt(g, 'EXAM')}"
                             f" | 1.5x {r15['BUILD']:+.3f} {r15['CHECK']:+.3f} {r15['EXAM']:+.3f}")
        say(f"=================== {grp}: positive in all three periods {allp} of {total}; gate passes {len(lines)}")
        for s in lines:
            say(s)
        say()
    say("=================== per market, all tries pooled ($ a trade)")
    for sym in R.MARKETS:
        S = df[df.sym == sym]
        say(f"  {sym:7} " + "  ".join(f"{p[:1]} ${S[S.per == p].R1.mean() * R.DOL:+6.2f}" for p in R.PER))
    say()
    say(f"=================== random control for the {len(surv)} gate passes")
    passed = []
    for grp, key, g in surv:
        tf, fam, p, side, xx = key
        draws = int(min(200, max(40, 400_000 // max(len(g), 1))))
        args = [(sym, tf, "-", "P", "-", list(zip(gs.k, gs.d, gs.hb)), draws, 105 + i)
                for i, sym in enumerate(R.GROUPS[grp]) if len(gs := g[g.sym == sym])]
        with Pool(4) as pool:
            parts = dict(pool.map(R.rand_task, args))
        beats = []
        for pset in (("BUILD",), ("CHECK", "EXAM")):
            act, rnd = [], []
            for sym, res in parts.items():
                gs = g[g.sym == sym]
                msk = gs.per.isin(pset).to_numpy()
                act.append(gs.R1.to_numpy()[msk])
                rnd.append(res[:, msk])
            act, rnd = np.concatenate(act), np.concatenate(rnd, axis=1)
            beats.append((np.nanmean(act) > np.nanmean(rnd, axis=1)).mean() * 100)
        ok = min(beats) >= 90
        say(f"  {grp:6} {' '.join(map(str, key)):34}: beats random {beats[0]:3.0f}% (B) / {beats[1]:3.0f}% (C+E)"
            f" -> {'PASS' if ok else 'fail'}")
        if ok:
            passed.append((grp, key, g))
    say()
    bases = {}
    if any(r[0] == "CRYPTO" for r in passed):
        with Pool(2) as pool:
            bases["CRYPTO"] = K.frame([r for part in pool.map(kelt, K.COINS) for r in part])
    if any(r[0] == "GOLD" for r in passed):
        bases["GOLD"] = K.frame(goldbot())
    say("=================== does it add money on top of the bot we already run? ($ a week at the bot's own worst drop)")
    winners = []
    for grp, key, g in passed:
        if grp == "FX":
            say(f"  FX     {' '.join(map(str, key)):34}: no FX bot to compare -> CANDIDATE")
            winners.append((grp, key))
            continue
        with Pool(4) as pool:
            rows = [r for part in pool.starmap(trades_meta, [(s, *map(str, key)) for s in R.GROUPS[grp]]) for r in part]
        kw, res, adds = adds_money(bases[grp], rows)
        say(f"  {grp:6} {' '.join(map(str, key)):34}: bot alone " + " | ".join(f"${kw[p][0]:+5.1f}" for p in R.PER)
            + "  together " + " | ".join(f"${v:+5.1f}" for v in res) + f" -> {'ADDS MONEY' if adds else 'no'}")
        if adds:
            winners.append((grp, key))
    say()
    say(f"WINNERS: {len(winners)}")
    for w in winners:
        say(f"  {w[0]} {' '.join(map(str, w[1]))}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
