"""Round 99: EMA crossover strategies (plain / EMA200 trend / ADX / fixed 2R) on 1h, 4h and daily bars.

Plan (written before any result): results/ROUND99_PLAN.md
    python tools/round99.py          -> results/round99/results.txt (+ trades.pkl, not for git)
Today's XM costs (round 27 "today") and 1.5 x spread; stops / targets checked on the minute path. Live bots untouched.
"""
from __future__ import annotations

import os
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import round28 as R28  # noqa: E402  (imports round27 -> today's spreads, also in Pool workers)

OUT = ROOT / "results/round99"
OUT.mkdir(parents=True, exist_ok=True)
FX = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
GROUPS = {"FX": FX, "GOLD": ["GOLD"], "CRYPTO": ["BTCUSD", "ETHUSD"]}
MARKETS = ["GOLD", "BTCUSD", "ETHUSD"] + FX
TFS = ("1h", "4h", "D")
NEED = {"1h": 30, "4h": 120, "D": 600}
PAIRS = ((9, 21), (12, 26), (20, 50), (50, 200))
STYLES = ("P", "T", "A", "R")
SNAME = {"P": "plain, exit on cross back", "T": "with EMA200 trend", "A": "ADX>=25", "R": "stop 1.5 ATR, 2R target"}
SIDES = ("both", "long")
MULTS = (1.0, 1.5)
WARM = 250
DOL = 33.0
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-11-28")}
WEEKS = {k: (pd.Timestamp(b) - pd.Timestamp(a)).days / 7 for k, (a, b) in PER.items()}
YEARS = {k: w / 52.18 for k, w in WEEKS.items()}
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


# ------------------------------------------------------------------ bars and indicators
def make_bars(m, tf):
    t = m.t
    if tf == "1h":
        key = t.astype("datetime64[h]").astype("int64")
    elif tf == "4h":
        key = (t + np.timedelta64(7, "h")).astype("datetime64[h]").astype("int64") // 4
    else:
        key = (t + np.timedelta64(7, "h")).astype("datetime64[D]").astype("int64")
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[cut[1:], m.n]
    H = np.maximum.reduceat(m.h, cut)
    Lo = np.minimum.reduceat(m.l, cut)
    C = m.c[ends - 1]
    keep = (ends - cut) >= NEED[tf]
    cut, H, Lo, C = cut[keep], H[keep], Lo[keep], C[keep]
    Cs, Hs, Ls = pd.Series(C), pd.Series(H), pd.Series(Lo)
    pc = Cs.shift(1)
    tr = pd.concat([Hs - Ls, (Hs - pc).abs(), (Ls - pc).abs()], axis=1).max(axis=1)
    B = {"cut": cut, "C": C, "H": H, "L": Lo, "t": m.t[cut], "nb": len(cut),
         "atr": tr.rolling(14).mean().to_numpy(),
         "ema": {n: Cs.ewm(span=n, adjust=False).mean().to_numpy() for n in {p for pr in PAIRS for p in pr} | {200}}}
    up, dn = Hs.diff(), -Ls.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0))
    ndm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0))
    atw = tr.ewm(alpha=1 / 14, adjust=False).mean()
    pdi = 100 * pdm.ewm(alpha=1 / 14, adjust=False).mean() / atw
    ndi = 100 * ndm.ewm(alpha=1 / 14, adjust=False).mean() / atw
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)
    B["adx"] = dx.ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    return B


# ------------------------------------------------------------------ one trade on the minute path
def sim(m, j, end, d, dist, tgt_r, mult, eod):
    """Fill at minute j's open (long at the ask). Stop checked from minute j, target from j+1, stop wins ties.
    Otherwise out at minute `end`'s open (its close at the end of the data). Returns (R after swaps, exit minute)."""
    end = max(end, j + 1)
    sl = slice(j, end)
    sp = m.sp[sl] * mult
    if d > 0:
        px = m.o[j] + sp[0]
        stop = px - dist
        hit = m.l[sl] <= stop
    else:
        px = m.o[j]
        stop = px + dist
        hit = m.h[sl] + sp >= stop
    s = int(np.argmax(hit)) if hit.any() else None
    k = None
    if tgt_r:
        tp = px + d * tgt_r * dist
        th = (m.h[sl] >= tp) if d > 0 else (m.l[sl] + sp <= tp)
        th[0] = False
        if th.any():
            k = int(np.argmax(th))
    if k is not None and (s is None or k < s):
        i = j + k
        fill = max(tp, m.o[i]) if d > 0 else min(tp, m.o[i] + sp[k])
        x = i
    elif s is not None:
        i = j + s
        fill = stop if s == 0 else (min(stop, m.o[i]) if d > 0 else max(stop, m.o[i] + sp[s]))
        x = i
    else:
        x = min(end, m.n - 1)
        base = m.c[x] if eod else m.o[x]
        fill = base + (m.sp[x] * mult if d < 0 else 0.0)
    return ((fill - px) * d + m.swap(j, x, d, px)) / dist, x


def cross_arrays(B, fast, slow):
    ef, es = B["ema"][fast], B["ema"][slow]
    up = np.r_[False, (ef[:-1] <= es[:-1]) & (ef[1:] > es[1:])]
    dn = np.r_[False, (ef[:-1] >= es[:-1]) & (ef[1:] < es[1:])]
    return up, dn


def entry_masks(B, fast, slow, style, side):
    up, dn = cross_arrays(B, fast, slow)
    ok = (np.arange(B["nb"]) >= WARM) & np.isfinite(B["atr"]) & (B["atr"] > 0)
    okL, okS = up & ok, dn & ok
    if style == "T":
        okL &= B["C"] > B["ema"][200]
        okS &= B["C"] < B["ema"][200]
    if style == "A":
        a = np.nan_to_num(B["adx"])
        okL &= a >= 25
        okS &= a >= 25
    if side == "long":
        okS[:] = False
    return up, dn, okL, okS


def run_cfg(m, B, fast, slow, style, side, meta=None):
    cut, nb = B["cut"], B["nb"]
    up, dn, okL, okS = entry_masks(B, fast, slow, style, side)
    ent = np.flatnonzero(okL | okS)
    upi, dni = np.flatnonzero(up), np.flatnonzero(dn)
    sm, tg = (1.5, 2.0) if style == "R" else (3.0, None)
    rows, k0 = [], WARM
    while True:
        p = int(np.searchsorted(ent, k0))
        if p >= len(ent) or ent[p] + 1 >= nb:
            break
        k = int(ent[p])
        d = 1 if okL[k] else -1
        j = int(cut[k + 1])
        dist = sm * B["atr"][k]
        if style == "R":
            eb = k + 1 + 100
        else:
            opp = dni if d > 0 else upi
            q = int(np.searchsorted(opp, k, "right"))
            eb = int(opp[q]) + 1 if q < len(opp) else nb
        eod = eb >= nb
        end = m.n - 1 if eod else int(cut[eb])
        R1, x = sim(m, j, end, d, dist, tg, 1.0, eod)
        R15, _ = sim(m, j, end, d, dist, tg, 1.5, eod)
        rows.append((k, d, R1, R15, min(eb, nb - 1) - (k + 1), x < end))
        if meta is not None:
            meta.append((j, x))
        xb = int(np.searchsorted(cut, x, "right")) - 1
        k0 = xb if (style == "R" or x < end) else eb - 1
        k0 = max(k0, k + 1)
    return rows


def task(sym):
    m = R28.Mkt(sym)
    out = []
    for tf in TFS:
        B = make_bars(m, tf)
        for fast, slow in PAIRS:
            for st in STYLES:
                for side in SIDES:
                    for k, d, R1, R15, hb, stopped in run_cfg(m, B, fast, slow, st, side):
                        out.append((sym, tf, f"{fast}/{slow}", st, side, B["t"][k], k, d, R1, R15, hb, stopped))
    print(f"  {sym}: {len(out)} trades", flush=True)
    return out


# ------------------------------------------------------------------ random-entry control
def rand_task(args):
    sym, tf, pair, st, side, trades, draws, seed = args
    m = R28.Mkt(sym)
    B = make_bars(m, tf)
    rng = np.random.default_rng(seed)
    sm, tg = (1.5, 2.0) if st == "R" else (3.0, None)
    bt = B["t"]
    lo = np.searchsorted(bt, bt - np.timedelta64(60, "D"))
    hi = np.searchsorted(bt, bt + np.timedelta64(60, "D"), "right") - 1
    res = np.full((draws, len(trades)), np.nan)
    for i, (k, d, hb) in enumerate(trades):
        a, b = max(int(lo[k]), WARM), min(int(hi[k]), B["nb"] - 2)
        if b <= a:
            continue
        for r in range(draws):
            for _ in range(5):
                k2 = int(rng.integers(a, b + 1))
                if k2 != k and np.isfinite(B["atr"][k2]) and B["atr"][k2] > 0:
                    break
            else:
                continue
            j = int(B["cut"][k2 + 1])
            eb = k2 + 1 + max(hb, 1)
            eod = eb >= B["nb"]
            end = m.n - 1 if eod else int(B["cut"][eb])
            res[r, i] = sim(m, j, end, d, sm * B["atr"][k2], tg, 1.0, eod)[0]
    return sym, res


# ------------------------------------------------------------------ report
def per_of(t):
    t = pd.Timestamp(t)
    for k, (a, b) in PER.items():
        if pd.Timestamp(a) <= t < pd.Timestamp(b):
            return k
    return None


def st_(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return n, np.nan, np.nan, np.nan
    sd = x.std(ddof=1)
    return n, x.mean(), (x.mean() / sd * np.sqrt(n) if sd > 0 else np.nan), (x > 0).mean() * 100


def fmt(g, per, col="R1"):
    x = g[g.per == per][col]
    n, a, t, w = st_(x)
    if n < 2:
        return f"{per[:1]} n {n:4d}" + " " * 44
    return (f"{per[:1]} {n / YEARS[per]:5.0f}/yr win {w:3.0f}% {a:+.3f}R t{t:+5.1f} ${a * DOL:+6.2f}/tr "
            f"${x.sum() * DOL / WEEKS[per]:+6.1f}/wk")


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            rows = [r for part in p.map(task, MARKETS) for r in part]
        df = pd.DataFrame(rows, columns=["sym", "tf", "pair", "style", "side", "t", "k", "d", "R1", "R15", "hb", "stopped"])
        df.to_pickle(f)
    df["per"] = df.t.map(per_of)
    df = df[df.per.notna()]
    df["grp"] = df.sym.map({s: g for g, ss in GROUPS.items() for s in ss})
    say("Round 99: EMA crossover strategies - today's XM costs, $ = R x $33 a trade (x 0.30 for the $500 x 2% account)")
    say("Periods: B = BUILD 2017-22, C = CHECK 2023-24, E = EXAM 2025-26. '$/wk' = all markets of the group traded at once.")
    say("Styles: " + "; ".join(f"{k} = {v}" for k, v in SNAME.items()))
    say()
    keys = ["grp", "tf", "pair", "style", "side"]
    surv = []
    for grp in GROUPS:
        say(f"=================== {grp}")
        G = df[df.grp == grp]
        fam = {p: 0 for p in PER}
        total = 0
        for key, g in G.groupby(keys[1:], sort=False):
            total += 1
            r = {p: st_(g[g.per == p].R1) for p in PER}
            r15 = {p: st_(g[g.per == p].R15)[1] for p in PER}
            for p in PER:
                fam[p] += int(r[p][0] >= 2 and r[p][1] > 0)
            ok = (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0
                  and r["EXAM"][1] > 0 and all(r15[p] > 0 for p in PER))
            tag = "GATE" if ok else ""
            say(f"{key[0]:2} {key[1]:6} {key[2]} {key[3]:4} | {fmt(g, 'BUILD')} | {fmt(g, 'CHECK')} | {fmt(g, 'EXAM')}"
                f" | 1.5x {r15['BUILD']:+.3f} {r15['CHECK']:+.3f} {r15['EXAM']:+.3f} {tag}")
            if ok:
                surv.append((grp, *key))
        say(f"-- family: of {total} tries, positive in BUILD {fam['BUILD']}, CHECK {fam['CHECK']}, EXAM {fam['EXAM']}")
        both = G.groupby(keys[1:] + ["per"]).R1.mean().unstack().reindex(columns=list(PER)).gt(0).all(axis=1)
        say(f"-- positive in all three periods: {int(both.sum())} of {total}")
        say()

    say("=================== per market, all 96 tries pooled (average R per trade in B / C / E)")
    for sym in MARKETS:
        S = df[df.sym == sym]
        say(f"  {sym:7} " + "  ".join(f"{p[:1]} {S[S.per == p].R1.mean():+.3f}R (${S[S.per == p].R1.mean() * DOL:+.2f})"
                                     for p in PER))
    say()
    say("=================== best single market x try (BUILD t >= 2, n >= 60), with C / E")
    best = []
    for key, g in df.groupby(["sym", "tf", "pair", "style", "side"]):
        b = st_(g[g.per == "BUILD"].R1)
        if b[0] >= 60 and b[2] >= 2:
            best.append((b[2], key, g))
    for tb, key, g in sorted(best, key=lambda z: -z[0])[:25]:
        say(f"  {' '.join(map(str, key)):28} | {fmt(g, 'BUILD')} | {fmt(g, 'CHECK')} | {fmt(g, 'EXAM')}")
    say(f"  ({len(best)} market x try combos reach BUILD t >= 2 out of {df.groupby(['sym','tf','pair','style','side']).ngroups};"
        f" ~{0.023 * df.groupby(['sym','tf','pair','style','side']).ngroups:.0f} expected by luck alone)")
    say()

    say(f"=================== gate survivors: {len(surv)}")
    for grp, tf, pair, st, side in surv:
        g = df[(df.grp == grp) & (df.tf == tf) & (df.pair == pair) & (df["style"] == st) & (df.side == side)]
        n = len(g)
        draws = int(min(200, max(40, 600_000 // max(n, 1))))
        args = []
        for i, sym in enumerate(GROUPS[grp]):
            gs = g[g.sym == sym]
            if len(gs):
                args.append((sym, tf, pair, st, side, list(zip(gs.k, gs.d, gs.hb)), draws, 99 + i))
        with Pool(4) as p:
            parts = dict(p.map(rand_task, args))
        verdict = []
        for pset in (("BUILD",), ("CHECK", "EXAM")):
            act, rnd = [], []
            for sym, res in parts.items():
                gs = g[g.sym == sym]
                msk = gs.per.isin(pset).to_numpy()
                act.append(gs.R1.to_numpy()[msk])
                rnd.append(res[:, msk])
            act = np.concatenate(act)
            rnd = np.concatenate(rnd, axis=1)
            rm = np.nanmean(rnd, axis=1)
            beat = (act.mean() > rm).mean() * 100
            verdict.append(beat)
            say(f"  {grp} {tf} {pair} {st} {side} {'+'.join(pset):11}: actual {act.mean():+.3f}R vs random "
                f"{np.nanmean(rm):+.3f}R, beats {beat:.0f}% of {draws} draws")
        say(f"  -> {'WORKS (backtest)' if min(verdict) >= 90 else 'FAILS the random control'}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
