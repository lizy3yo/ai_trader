"""Round 104: the video trader's EMA rejection entry + trailing stops, every EMA length, extra confluences.

Plan (written before any result): results/ROUND104_PLAN.md
    python tools/round104.py [fresh]   -> results/round104/results.txt (+ trades.pkl, not for git)
    python tools/round104.py examples  -> results/round104/examples.txt (recent GOLD 15m signals, EMA 9)
Today's XM costs (round 27 "today") and 1.5 x spread; every stop checked on the minute path. Live bots untouched.
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round100 as X  # noqa: E402
import round99b as K  # noqa: E402

R = X.R
OUT = R.ROOT / "results/round104"
OUT.mkdir(parents=True, exist_ok=True)
TFS = ("5m", "15m", "1h")
EMAS = (5, 8, 9, 10, 13, 20, 21, 34, 50, 89, 100, 200)
EXITS = ("T1", "T2", "T3", "T4", "T5")
XNAME = {"T1": "swing trail (hers)", "T2": "close back over EMA", "T3": "ATR trail 3x", "T4": "fixed 2R, no trail",
         "T5": "break-even at 1R + swing trail"}
CONFS = ("Q0", "Q1", "Q2", "Q3", "Q4")
QNAME = {"Q0": "none", "Q1": "psychological level", "Q2": "EMA200 side", "Q3": "London+NY hours", "Q4": "EMA200 + London/NY"}
STEP = {"GOLD": 10.0, "BTCUSD": 1000.0, "ETHUSD": 50.0, "USDJPY": 0.5}
HOLD = 300
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def context(m, B):
    O, H, Lo, C, A = B["O"], B["H"], B["L"], B["C"], B["atr"]
    ph, pl = X.pivots(H, Lo, 2)
    phc, plc = np.full(B["nb"], np.nan), np.full(B["nb"], np.nan)
    idx = np.flatnonzero(ph[:-2])
    phc[idx + 2] = H[idx]
    idx = np.flatnonzero(pl[:-2])
    plc[idx + 2] = Lo[idx]
    ema = {n: pd.Series(C).ewm(span=n, adjust=False).mean().to_numpy() for n in EMAS}
    cnt = np.diff(np.r_[B["cut"], m.n])
    return {"O": O, "H": H, "L": Lo, "C": C, "A": A, "phc": phc, "plc": plc, "ema": ema, "cnt": cnt, "B": B}


def signals(ctx, n):
    O, H, Lo, C, A, e = ctx["O"], ctx["H"], ctx["L"], ctx["C"], ctx["A"], ctx["ema"][n]
    nb = len(C)
    rng = H - Lo
    e5 = np.r_[np.full(5, np.nan), e[:-5]]
    hh20 = pd.Series(H).shift(1).rolling(20).max().to_numpy()
    ll20 = pd.Series(Lo).shift(1).rolling(20).min().to_numpy()
    sell = (C < e) & (e < e5) & (H >= e) & ((H - np.maximum(O, C)) >= 0.5 * rng) & (H < hh20)
    buy = (C > e) & (e > e5) & (Lo <= e) & ((np.minimum(O, C) - Lo) >= 0.5 * rng) & (Lo > ll20)
    ok = (np.arange(nb) >= 250) & np.isfinite(A) & (rng > 0)
    raw = np.flatnonzero((sell | buy) & ok)
    out, last = [], -10
    for k in raw:
        if k - last <= 3:
            continue
        last = k
        d = -1 if sell[k] else 1
        out.append((int(k), d, H[k] + 0.1 * A[k] if d < 0 else Lo[k] - 0.1 * A[k]))
    return out


def sim_one(m, ctx, n, k, d, S0, x, mult):
    """One trade entered at the open after bar k, side d, first stop S0 (real price). Returns R or nan."""
    B, cut, A = ctx["B"], ctx["B"]["cut"], ctx["A"]
    nb = B["nb"]
    if k + 1 >= nb:
        return np.nan
    j = int(cut[k + 1])
    sp = m.sp[j] * mult
    px = m.o[j] + (sp if d > 0 else 0.0)
    dist = (px - S0) * d
    if dist <= 3 * m.sp[j]:
        return np.nan
    eb = min(k + 1 + HOLD, nb)
    eod = eb >= nb
    if x == "T4":
        end = m.n - 1 if eod else int(cut[eb])
        return R.sim(m, j, end, d, dist, 2.0, mult, eod)[0]
    bs = slice(k + 1, eb)
    if d > 0:
        hh, cc, ee, piv = ctx["H"][bs], ctx["C"][bs], ctx["ema"][n][bs], ctx["plc"][bs]
    else:
        hh, cc, ee, piv = -ctx["L"][bs], -ctx["C"][bs], -ctx["ema"][n][bs], -ctx["phc"][bs]
    S0m, pxm = d * S0, d * px
    Ab = A[bs]
    if x == "T2":
        below = np.flatnonzero(cc < ee)
        if len(below):
            eb, eod = k + 1 + int(below[0]) + 1, False
            eb = min(eb, nb)
            eod = eb >= nb
        lv = np.full(eb - (k + 1), S0m)
    else:
        if x in ("T1", "T5"):
            pv = np.where(np.isfinite(piv), piv - 0.1 * Ab, -np.inf)
            lv = np.maximum(S0m, np.maximum.accumulate(pv))
            if x == "T5":
                be = np.where(np.maximum.accumulate(hh) >= pxm + dist, pxm, -np.inf)
                lv = np.maximum(lv, be)
        else:
            lv = np.maximum(S0m, np.maximum.accumulate(np.maximum.accumulate(hh) - 3 * Ab))
        lv = np.r_[S0m, lv[:-1]]                      # a level known at a bar's close applies from the next bar
    nbars = len(lv)
    cnt = ctx["cnt"][k + 1:k + 1 + nbars]
    lvm = np.repeat(d * lv, cnt)                      # back to real prices, per minute
    endm = j + len(lvm)
    if eod:
        endm = min(endm, m.n - 1)
    lvm = lvm[:endm - j]
    sl = slice(j, endm)
    spm = m.sp[sl] * mult
    hit = (m.l[sl] <= lvm) if d > 0 else (m.h[sl] + spm >= lvm)
    if hit.any():
        s = int(np.argmax(hit))
        i = j + s
        if d > 0:
            fill = lvm[s] if s == 0 else min(lvm[s], m.o[i])
        else:
            fill = lvm[s] if s == 0 else max(lvm[s], m.o[i] + spm[s])
        xm = i
    else:
        xm = min(endm, m.n - 1)
        base = m.c[xm] if eod else m.o[xm]
        fill = base + (m.sp[xm] * mult if d < 0 else 0.0)
        xm = xm
    return ((fill - px) * d + m.swap(j, xm, d, px)) / dist


def run_market(sym):
    m = R.R28.Mkt(sym)
    step = STEP.get(sym, 0.005)
    rows = []
    for tf in TFS:
        B = X.make_bars(m, tf)
        ctx = context(m, B)
        e200 = pd.Series(B["C"]).ewm(span=200, adjust=False).mean().to_numpy()
        hr = pd.DatetimeIndex(B["t"]).hour.to_numpy()
        for n in EMAS:
            for k, d, S0 in signals(ctx, n):
                lvl = ctx["H"][k] if d < 0 else ctx["L"][k]
                q1 = abs(lvl - round(lvl / step) * step) <= 0.3 * ctx["A"][k]
                q2 = d * (ctx["C"][k] - e200[k]) > 0
                q3 = 3 <= hr[k] < 12
                r1 = [sim_one(m, ctx, n, k, d, S0, x, 1.0) for x in EXITS]
                if not np.isfinite(r1[0]):
                    continue
                r15 = [sim_one(m, ctx, n, k, d, S0, x, 1.5) for x in EXITS]
                rows.append((sym, tf, n, B["t"][k], k, d, abs(ctx["C"][k] - S0) / ctx["A"][k], q1, q2, q3, *r1, *r15))
        print(f"  {sym} {tf}: {len(rows)} signals so far", flush=True)
    cols = (["sym", "tf", "ema", "t", "k", "d", "ratio", "q1", "q2", "q3"] + [f"R1_{x}" for x in EXITS]
            + [f"R15_{x}" for x in EXITS])
    d = pd.DataFrame(rows, columns=cols)
    for c in d.columns:
        if c.startswith("R"):
            d[c] = d[c].astype("float32")
    return d


def rand_task(args):
    sym, tf, n, x, trades, draws, seed = args
    m = R.R28.Mkt(sym)
    B = X.make_bars(m, tf)
    ctx = context(m, B)
    rng = np.random.default_rng(seed)
    bt = B["t"]
    lo = np.searchsorted(bt, bt - np.timedelta64(60, "D"))
    hi = np.searchsorted(bt, bt + np.timedelta64(60, "D"), "right") - 1
    res = np.full((draws, len(trades)), np.nan)
    for i, (k, d, ratio) in enumerate(trades):
        a, b = max(int(lo[k]), 250), min(int(hi[k]), B["nb"] - 2)
        if b <= a:
            continue
        for r in range(draws):
            k2 = int(rng.integers(a, b + 1))
            if k2 == k or not np.isfinite(ctx["A"][k2]):
                continue
            S0 = ctx["C"][k2] - d * ratio * ctx["A"][k2]
            res[r, i] = sim_one(m, ctx, n, k2, d, S0, x, 1.0)
    return sym, res


def examples():
    m = R.R28.Mkt("GOLD")
    B = X.make_bars(m, "15m")
    ctx = context(m, B)
    sig = signals(ctx, 9)
    out = ["Recent GOLD 15-minute signals, EMA 9 (New York time; XM server = NY + 7 h). Entry = next bar's open.", ""]
    for k, d, S0 in sig[-15:]:
        r = {x: sim_one(m, ctx, 9, k, d, S0, x, 1.0) for x in EXITS}
        out.append(f"  {pd.Timestamp(B['t'][k]):%Y-%m-%d %H:%M} {'SELL' if d < 0 else 'BUY '} candle H {ctx['H'][k]:.2f} "
                   f"L {ctx['L'][k]:.2f} C {ctx['C'][k]:.2f} EMA9 {ctx['ema'][9][k]:.2f} stop {S0:.2f} | "
                   + " ".join(f"{x} {v:+.2f}R" for x, v in r.items()))
    (OUT / "examples.txt").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


def long_form(df):
    parts = []
    for x in EXITS:
        base = df[["sym", "tf", "ema", "t", "k", "d", "ratio", "q1", "q2", "q3", "per", "grp"]].copy()
        base["exit"] = x
        base["R1"], base["R15"] = df[f"R1_{x}"].to_numpy(), df[f"R15_{x}"].to_numpy()
        parts.append(base[np.isfinite(base.R1)])
    return pd.concat(parts, ignore_index=True)


def qmask(d, q):
    return {"Q0": np.ones(len(d), bool), "Q1": d.q1.to_numpy(), "Q2": d.q2.to_numpy(), "Q3": d.q3.to_numpy(),
            "Q4": (d.q2 & d.q3).to_numpy()}[q]


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            df = pd.concat(p.map(run_market, R.MARKETS), ignore_index=True)
        df.to_pickle(f)
    df["per"] = df.t.map(R.per_of)
    df = df[df.per.notna()].reset_index(drop=True)
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    LF = long_form(df)
    say("Round 104: the video trader's EMA rejection entry + trailing stops - today's XM costs, $ = R x $33 a trade")
    say(f"Signals: {len(df):,}. B = 2017-22, C = 2023-24, E = 2025-26. Tables pool everything else.")
    say()

    def table(title, col, names, data):
        say(f"=================== {title}")
        for grp in R.GROUPS:
            G = data[data.grp == grp]
            for v, nm in names.items():
                S = G[G[col] == v]
                say(f"  {grp:6} {str(v):4} {nm:32} " + "  ".join(
                    f"{p[:1]} ${S[S.per == p].R1.mean() * R.DOL:+6.2f}" for p in R.PER) + f"  win {100 * (S.R1 > 0).mean():.0f}%")
            say()
    table("by exit (does a trailing stop help?)", "exit", XNAME, LF)
    table("by EMA length", "ema", {n: f"EMA {n}" for n in EMAS}, LF)
    table("by bar size", "tf", {t: t for t in TFS}, LF)
    say("=================== by confluence ($ a trade)")
    for grp in R.GROUPS:
        G = LF[LF.grp == grp]
        for q, nm in QNAME.items():
            S = G[qmask(G, q)]
            say(f"  {grp:6} {q} {nm:24} " + "  ".join(f"{p[:1]} ${S[S.per == p].R1.mean() * R.DOL:+6.2f}" for p in R.PER)
                + f"  ({100 * len(S) / len(G):.0f}% of trades)")
        say()
    surv = []
    for grp in R.GROUPS:
        G = LF[LF.grp == grp]
        allp, lines = 0, []
        for (tf, n, x), g0 in G.groupby(["tf", "ema", "exit"]):
            for q in CONFS:
                g = g0[qmask(g0, q)]
                r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
                r15 = {p: R.st_(g[g.per == p].R15)[1] for p in R.PER}
                allp += all(r[p][1] > 0 for p in R.PER)
                ok = (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0
                      and r["EXAM"][1] > 0 and all(r15[p] > 0 for p in R.PER))
                if ok:
                    surv.append((grp, tf, n, x, q, g))
                    lines.append(f"{tf:3} EMA{n:<3} {x} {q} | {R.fmt(g, 'BUILD')} | {R.fmt(g, 'CHECK')} | {R.fmt(g, 'EXAM')}"
                                 f" | 1.5x {r15['BUILD']:+.3f} {r15['CHECK']:+.3f} {r15['EXAM']:+.3f}")
        say(f"=================== {grp}: positive in all three periods {allp} of {G.groupby(['tf', 'ema', 'exit']).ngroups * 5};"
            f" gate passes {len(lines)}")
        for s in lines:
            say(s)
        say()
    say("=================== per market, all tries pooled ($ a trade)")
    for sym in R.MARKETS:
        S = LF[LF.sym == sym]
        say(f"  {sym:7} " + "  ".join(f"{p[:1]} ${S[S.per == p].R1.mean() * R.DOL:+6.2f}" for p in R.PER))
    say()
    say(f"=================== random control for the {len(surv)} gate passes")
    passed = []
    for grp, tf, n, x, q, g in surv:
        draws = int(min(200, max(30, 200_000 // max(len(g), 1))))
        args = [(sym, tf, n, x, list(zip(gs.k, gs.d, gs.ratio)), draws, 104 + i)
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
            beats.append((np.nanmean(act) > np.nanmean(rnd, axis=1)).mean() * 100)
        ok = min(beats) >= 90
        say(f"  {grp} {tf} EMA{n} {x} {q}: beats random {beats[0]:.0f}% (B) / {beats[1]:.0f}% (C+E) -> {'PASS' if ok else 'fail'}")
        if ok:
            passed.append((grp, tf, n, x, q, g))
    crypto = [r for r in passed if r[0] == "CRYPTO"]
    if crypto:
        say()
        say("=================== crypto passes vs the Keltner bots ($ a week at Keltner's own worst drop)")
        with Pool(2) as p:
            Kt = K.frame([r for part in p.map(kelt, K.COINS) for r in part])
        kw = {p: K.curve(Kt, p) for p in R.PER}
        say("  Keltner alone " + " | ".join(f"{p[:1]} ${kw[p][0]:+.1f}/wk" for p in R.PER))
        for grp, tf, n, x, q, g in crypto:
            tin = pd.to_datetime(g.t.to_numpy())
            Fr = K.frame(list(zip(g.sym, g.t, g.d, g.R1, tin, tin + pd.Timedelta(hours=1))))
            res = []
            for p in R.PER:
                cw = K.curve(pd.concat([Kt, Fr]), p)
                res.append(cw[0] * (kw[p][1] / cw[1]) if cw[1] < 0 else np.nan)
            adds = all(res[i] > kw[p][0] for i, p in enumerate(R.PER))
            say(f"  {tf} EMA{n} {x} {q}: together " + " | ".join(f"${v:+.1f}" for v in res)
                + f" -> {'ADDS MONEY' if adds else 'does not add money in all 3'}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


def kelt(sym):
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, "4h")
    return [(sym, *r[:3], m.t[r[3]], m.t[r[4]]) for r in K.keltner(m, B)]


if __name__ == "__main__":
    examples() if "examples" in sys.argv else main()
