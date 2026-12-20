"""Round 102: market structure (HH+HL / LH+LL) + Fibonacci pullback zones + support/resistance + candlestick triggers.

Plan (written before any result): results/ROUND102_PLAN.md
    python tools/round102.py [fresh]   -> results/round102/results.txt (+ trades.pkl, not for git)
    python tools/round102.py examples  -> results/round102/examples.txt (recent GOLD 1h signals)
Today's XM costs (round 27 "today") and 1.5 x spread; stops / targets on the minute path. Live bots untouched.
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round101 as Y  # noqa: E402
import round99b as K  # noqa: E402

X, R = Y.X, Y.R
OUT = R.ROOT / "results/round102"
OUT.mkdir(parents=True, exist_ok=True)
TFS = ("15m", "1h", "4h")
ZONES = {"Z1": (0.382, 0.5), "Z2": (0.5, 0.618), "Z3": (0.618, 0.786)}
ZNAME = {"Z1": "38.2-50%", "Z2": "50-61.8%", "Z3": "61.8-78.6%"}
CANDLES = ("K0", "K1", "K2", "K3")
KNAME = {"K0": "zone touch, no candle", "K1": "engulfing", "K2": "hammer / pin bar", "K3": "close above prev high"}
CONFS = ("F0", "F1", "F2", "F3", "F4", "F5")
FNAME = {"F0": "none", "F1": "support/resistance", "F2": "EMA200 side", "F3": "higher-timeframe structure",
         "F4": "London+NY hours", "F5": "S/R + EMA200 + HTF"}
EXITS = ("X1", "X2", "X3", "X4")
XNAME = {"X1": "back to the leg high", "X2": "2R", "X3": "127.2% extension", "X4": "ride until structure breaks"}
L = []
COLS = ["sym", "tf", "zone", "candle", "conf", "exit", "t", "k", "d", "R1", "R15", "hb", "ratio", "tgt", "tin", "tout"]


def say(s=""):
    print(s, flush=True)
    L.append(s)


def scan(B, n=X.NPIV):
    """Signals: list of (bar, side, zone, candle, stop, leg-high price, 127.2% price, S/R flag), real prices."""
    O, H, Lo, C, A, nb = B["O"], B["H"], B["L"], B["C"], B["atr"], B["nb"]
    state, _ = Y.structure(B, n)
    ph, pl = X.pivots(H, Lo, n)
    tr = {1: (O, H, Lo, C), -1: (-O, -Lo, -H, -C)}
    sh, sl, allp = [], [], []                  # (bar, price) of confirmed swings; allp = every swing (bar, price)
    out = []
    leg = None
    for i in range(nb):
        p = i - n
        if p >= n:
            if ph[p]:
                sh.append((p, H[p]))
                allp.append((p, H[p]))
            if pl[p]:
                sl.append((p, Lo[p]))
                allp.append((p, Lo[p]))
        st = int(state[i])
        if st == 0 or not np.isfinite(A[i]) or i < 1:
            leg = None
            continue
        o, h, lo, c = tr[st]
        sb, sp = (sl[-1][0], sl[-1][1]) if st == 1 else (sh[-1][0], -sh[-1][1])
        key = (st, sb)
        if leg is None or leg["key"] != key:
            if i <= sb:
                leg = None
                continue
            hb = sb + 1 + int(np.argmax(h[sb + 1:i + 1]))
            leg = {"key": key, "lo": sp, "hi": h[hb], "hb": hb, "used": set(), "mincl": np.inf, "pbl": np.inf,
                   "touch": set()}
            if hb < i:
                leg["mincl"] = c[hb + 1:i + 1].min()
                leg["pbl"] = lo[hb + 1:i + 1].min()
            else:
                continue
        elif h[i] > leg["hi"]:
            leg.update(hi=h[i], hb=i, used=set(), mincl=np.inf, pbl=np.inf, touch=set())
            continue
        else:
            leg["mincl"] = min(leg["mincl"], c[i])
            leg["pbl"] = min(leg["pbl"], lo[i])
        rng = leg["hi"] - leg["lo"]
        if rng < 2 * A[i]:
            continue
        pat = {"K0": True,
               "K1": c[i - 1] < o[i - 1] and c[i] > o[i] and c[i] >= o[i - 1] and o[i] <= c[i - 1],
               "K2": (h[i] > lo[i]) and (min(o[i], c[i]) - lo[i]) >= max(2 * abs(c[i] - o[i]), 0.6 * (h[i] - lo[i])),
               "K3": c[i] > h[i - 1]}
        stop = leg["lo"] - 0.1 * A[i]
        for z, (f1, f2) in ZONES.items():
            upper, lower = leg["hi"] - f1 * rng, leg["hi"] - f2 * rng
            if leg["mincl"] < lower or leg["pbl"] > upper:
                continue
            for k in CANDLES:
                if (z, k) in leg["used"] or not pat[k]:
                    continue
                if k != "K0" and c[i] < lower:
                    continue
                leg["used"].add((z, k))
                lv = [st * v for b, v in allp[-40:] if b < sb]
                sr = any(abs(v - leg["pbl"]) <= 0.3 * A[i] for v in lv)
                out.append((i, st, z, k, st * stop, st * leg["hi"], st * (leg["hi"] + 0.272 * rng), sr))
    return state, out


def run_market(sym):
    m = R.R28.Mkt(sym)
    rows = []
    for tf in TFS:
        B = X.make_bars(m, tf)
        state, sig = scan(B)
        F = Y.filters(m, B, tf)
        nb, cut, Cb = B["nb"], B["cut"], B["C"]
        off = {d: np.flatnonzero(state != d) for d in (1, -1)}
        for z in ZONES:
            for kc in CANDLES:
                base = [s for s in sig if s[2] == z and s[3] == kc and s[0] >= 200]
                for f in CONFS:
                    def ok(s):
                        k, d, sr = s[0], s[1], s[7]
                        e1 = d * (Cb[k] - F["ema"][k]) > 0
                        e2 = F["htf"][k] == d
                        return {"F0": True, "F1": sr, "F2": e1, "F3": e2, "F4": bool(F["sess"][k]),
                                "F5": sr and e1 and e2}[f]
                    sel = [s for s in base if ok(s)]
                    for x in EXITS:
                        free = -1
                        for k, d, _, _, S, hiP, extP, _ in sel:
                            if k + 1 >= nb:
                                continue
                            j = int(cut[k + 1])
                            if j <= free:
                                continue
                            sp = m.sp[j]
                            px = m.o[j] + (sp if d > 0 else 0.0)
                            dist = (px - S) * d
                            if dist <= 3 * sp:
                                continue
                            tgt = {"X1": (hiP - px) * d / dist, "X2": 2.0, "X3": (extP - px) * d / dist, "X4": None}[x]
                            if tgt is not None and tgt <= 0.05:
                                continue
                            if x == "X4":
                                q = int(np.searchsorted(off[d], k, "right"))
                                eb = int(off[d][q]) + 1 if q < len(off[d]) else nb
                            else:
                                eb = k + 1 + X.CAP
                            eod = eb >= nb
                            end = m.n - 1 if eod else int(cut[eb])
                            R1, xm = R.sim(m, j, end, d, dist, tgt, 1.0, eod)
                            d15 = dist + (0.5 * sp if d > 0 else 0.0)
                            t15 = None if tgt is None else (tgt * dist - (0.5 * sp if d > 0 else 0.0)) / d15
                            R15, _ = R.sim(m, j, end, d, d15, t15 if x != "X2" else 2.0, 1.5, eod)
                            free = xm
                            rows.append((sym, tf, z, kc, f, x, B["t"][k], k, d, R1, R15,
                                         min(eb, nb - 1) - (k + 1), dist / B["atr"][k], tgt, m.t[j], m.t[xm]))
    print(f"  {sym}: {len(rows)} trades", flush=True)
    d = pd.DataFrame(rows, columns=COLS)
    for c in ("sym", "tf", "zone", "candle", "conf", "exit"):
        d[c] = d[c].astype("category")
    for c in ("R1", "R15", "ratio", "tgt"):
        d[c] = d[c].astype("float32")
    d["k"] = d.k.astype("int32")
    d["d"] = d.d.astype("int8")
    d["hb"] = d.hb.astype("int16")
    return d


def rand_task(args):
    sym, tf, trades, draws, seed = args
    m = R.R28.Mkt(sym)
    B = X.make_bars(m, tf)
    rng = np.random.default_rng(seed)
    bt = B["t"]
    lo = np.searchsorted(bt, bt - np.timedelta64(60, "D"))
    hi = np.searchsorted(bt, bt + np.timedelta64(60, "D"), "right") - 1
    res = np.full((draws, len(trades)), np.nan)
    for i, (k, d, hb, ratio, tgt) in enumerate(trades):
        a, b = max(int(lo[k]), 20), min(int(hi[k]), B["nb"] - 2)
        if b <= a:
            continue
        tg = None if (tgt is None or not np.isfinite(tgt)) else float(tgt)
        for r in range(draws):
            k2 = int(rng.integers(a, b + 1))
            if k2 == k or not np.isfinite(B["atr"][k2]):
                continue
            j = int(B["cut"][k2 + 1])
            eb = k2 + 1 + max(hb, 1)
            eod = eb >= B["nb"]
            end = m.n - 1 if eod else int(B["cut"][eb])
            res[r, i] = R.sim(m, j, end, d, ratio * B["atr"][k2], tg, 1.0, eod)[0]
    return sym, res


def examples():
    m = R.R28.Mkt("GOLD")
    B = X.make_bars(m, "1h")
    _, sig = scan(B)
    out = ["Recent GOLD 1-hour fib signals (New York time; XM server = NY + 7 h). Entry = next bar's open.", ""]
    for k, d, z, kc, S, hiP, extP, sr in sig[-25:]:
        out.append(f"  {pd.Timestamp(B['t'][k]):%Y-%m-%d %H:%M} {'BUY ' if d > 0 else 'SELL'} {ZNAME[z]:10} {KNAME[kc]:22}"
                   f" close {B['C'][k]:.2f} stop {S:.2f} leg-high target {hiP:.2f} ext {extP:.2f} S/R {sr}")
    (OUT / "examples.txt").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


def pooled(df, col, names):
    for grp in R.GROUPS:
        G = df[df.grp == grp]
        for v, nm in names.items():
            S = G[G[col] == v]
            say(f"  {grp:6} {v:3} {nm:28} " + "  ".join(
                f"{p[:1]} {S[S.per == p].R1.mean():+.3f} (${S[S.per == p].R1.mean() * R.DOL:+.2f})" for p in R.PER)
                + f"  win {100 * (S.R1 > 0).mean():.0f}%")
        say()


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            df = pd.concat(p.map(run_market, R.MARKETS), ignore_index=True)
        for c in ("sym", "tf", "zone", "candle", "conf", "exit"):
            df[c] = df[c].astype(str).astype("category")
        df.to_pickle(f)
    df["per"] = df.t.map(R.per_of)
    df = df[df.per.notna()]
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    say("Round 102: structure + Fibonacci + S/R + candles - today's XM costs, $ = R x $33 a trade (x 0.30 for $500 x 2%)")
    say("B = 2017-22, C = 2023-24, E = 2025-26. Each table pools everything else (all bar sizes / other factors).")
    say()
    say("=================== by Fibonacci zone")
    pooled(df, "zone", ZNAME)
    say("=================== by candle trigger")
    pooled(df, "candle", KNAME)
    say("=================== by confluence")
    pooled(df, "conf", FNAME)
    say("=================== by exit")
    pooled(df, "exit", XNAME)
    say("=================== by bar size")
    pooled(df, "tf", {t: t for t in TFS})
    keys = ["tf", "zone", "candle", "conf", "exit"]
    surv = []
    for grp in R.GROUPS:
        G = df[df.grp == grp]
        allp, lines = 0, []
        for key, g in G.groupby(keys, sort=False, observed=True):
            r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
            r15 = {p: R.st_(g[g.per == p].R15)[1] for p in R.PER}
            allp += all(r[p][1] > 0 for p in R.PER)
            ok = (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0
                  and r["EXAM"][1] > 0 and all(r15[p] > 0 for p in R.PER))
            if ok:
                surv.append((grp, *key))
                lines.append(f"{' '.join(key):18} | {R.fmt(g, 'BUILD')} | {R.fmt(g, 'CHECK')} | {R.fmt(g, 'EXAM')} | "
                             f"1.5x {r15['BUILD']:+.3f} {r15['CHECK']:+.3f} {r15['EXAM']:+.3f}")
        say(f"=================== {grp}: positive in all three periods {allp} of {G.groupby(keys, observed=True).ngroups}; "
            f"gate passes {len(lines)}")
        for s in lines:
            say(s)
        say()
    say("=================== per market, all tries pooled")
    for sym in R.MARKETS:
        S = df[df.sym == sym]
        say(f"  {sym:7} " + "  ".join(f"{p[:1]} {S[S.per == p].R1.mean():+.3f}R (${S[S.per == p].R1.mean() * R.DOL:+.2f})"
                                     for p in R.PER))
    say()
    say(f"=================== random control for the {len(surv)} gate passes")
    rnd_ok = []
    for grp, tf, z, kc, fc, x in surv:
        g = df[(df.grp == grp) & (df.tf == tf) & (df.zone == z) & (df.candle == kc) & (df.conf == fc) & (df.exit == x)]
        draws = int(min(200, max(40, 400_000 // max(len(g), 1))))
        args = [(sym, tf, list(zip(gs.k, gs.d, gs.hb, gs.ratio, gs.tgt)), draws, 102 + i)
                for i, sym in enumerate(R.GROUPS[grp]) if len(gs := g[g.sym == sym])]
        with Pool(4) as p:
            parts = dict(p.map(rand_task, args))
        beats = []
        for pset in (("BUILD",), ("CHECK", "EXAM")):
            act, rnd = [], []
            for sym, res in parts.items():
                gs = g[g.sym == sym]
                msk = gs.per.isin(pset).to_numpy()
                act.append(gs.R1.to_numpy()[msk])
                rnd.append(res[:, msk])
            act, rnd = np.concatenate(act), np.concatenate(rnd, axis=1)
            beats.append((act.mean() > np.nanmean(rnd, axis=1)).mean() * 100)
        ok = min(beats) >= 90
        say(f"  {grp} {tf} {z} {kc} {fc} {x}: beats random {beats[0]:.0f}% (B) / {beats[1]:.0f}% (C+E) "
            f"-> {'PASS' if ok else 'fail'}")
        if ok:
            rnd_ok.append((grp, tf, z, kc, fc, x, g))
    say()
    crypto = [r for r in rnd_ok if r[0] == "CRYPTO"]
    if crypto:
        say("=================== crypto passes vs the Keltner bots ($ a week at Keltner's own worst drop)")
        with Pool(2) as p:
            Kt = K.frame([r for part in p.map(kelt, K.COINS) for r in part])
        kw = {p: K.curve(Kt, p) for p in R.PER}
        say("  Keltner alone " + " | ".join(f"{p[:1]} ${kw[p][0]:+.1f}/wk" for p in R.PER))
        for grp, tf, z, kc, fc, x, g in crypto:
            Fr = K.frame(list(zip(g.sym, g.t, g.d, g.R1, g.tin, g.tout)))
            res = []
            for p in R.PER:
                cw = K.curve(pd.concat([Kt, Fr]), p)
                res.append(cw[0] * (kw[p][1] / cw[1]) if cw[1] < 0 else np.nan)
            adds = all(res[i] > kw[p][0] for i, p in enumerate(R.PER))
            say(f"  {tf} {z} {kc} {fc} {x}: together " + " | ".join(f"${v:+.1f}" for v in res)
                + f" -> {'ADDS MONEY' if adds else 'does not add money in all 3'}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


def kelt(sym):
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, "4h")
    return [(sym, *r[:3], m.t[r[3]], m.t[r[4]]) for r in K.keltner(m, B)]


if __name__ == "__main__":
    examples() if "examples" in sys.argv else main()
