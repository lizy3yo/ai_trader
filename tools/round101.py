"""Round 101: plain market structure (HH + HL up / LH + LL down) with confluence filters.

Plan (written before any result): results/ROUND101_PLAN.md
    python tools/round101.py [fresh]   -> results/round101/results.txt (+ trades.pkl, not for git)
    python tools/round101.py examples  -> results/round101/examples.txt (recent GOLD 1h signals)
Today's XM costs (round 27 "today") and 1.5 x spread; stops / targets on the minute path. Live bots untouched.
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round100 as X  # noqa: E402  (bars, pivots, random control; X.R = round99: sim, stats, periods, $33)

R = X.R
OUT = R.ROOT / "results/round101"
OUT.mkdir(parents=True, exist_ok=True)
TFS = ("15m", "1h", "4h")
HTF = {"15m": "1h", "1h": "4h", "4h": "D"}
ENTRIES = ("S1", "S2")
ENAME = {"S1": "break of structure (close above last swing high)", "S2": "buy the new higher low (sell the lower high)"}
CONFS = ("C0", "C1", "C2", "C3", "C4", "C5", "C6")
CNAME = {"C0": "none", "C1": "EMA200 side", "C2": "higher-timeframe structure", "C3": "RSI 50 side", "C4": "ADX>=25",
         "C5": "London+NY hours", "C6": "EMA200 + HTF + RSI"}
EXITS = X.EXITS
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def structure(B, n=X.NPIV):
    """State after each close (+1 HH+HL unbroken, -1 LH+LL unbroken, 0) and signals {S1/S2: [(bar, side, stop)]}."""
    H, Lo, C, A, nb = B["H"], B["L"], B["C"], B["atr"], B["nb"]
    ph, pl = X.pivots(H, Lo, n)
    state = np.zeros(nb, np.int8)
    sig = {"S1": [], "S2": []}
    sh, sl = [], []
    brk_lo = brk_hi = False
    bos_h = bos_l = -1                    # index of the swing high / low already broken by an S1 signal
    for i in range(nb):
        p = i - n
        new_hi = new_lo = False
        if p >= n:
            if ph[p]:
                sh.append(H[p])
                new_hi, brk_hi = True, False
            if pl[p]:
                sl.append(Lo[p])
                new_lo, brk_lo = True, False
        if len(sh) < 2 or len(sl) < 2:
            continue
        if C[i] < sl[-1]:
            brk_lo = True
        if C[i] > sh[-1]:
            brk_hi = True
        up = sh[-1] > sh[-2] and sl[-1] > sl[-2] and not brk_lo
        dn = sh[-1] < sh[-2] and sl[-1] < sl[-2] and not brk_hi
        st = 1 if up else (-1 if dn else 0)
        state[i] = st
        if st == 0 or not np.isfinite(A[i]):
            continue
        a = A[i]
        if st == 1:
            if C[i] > sh[-1] and bos_h != len(sh):
                bos_h = len(sh)
                sig["S1"].append((i, 1, sl[-1] - 0.1 * a))
            if new_lo and C[i] > sl[-1]:
                sig["S2"].append((i, 1, sl[-1] - 0.1 * a))
        else:
            if C[i] < sl[-1] and bos_l != len(sl):
                bos_l = len(sl)
                sig["S1"].append((i, -1, sh[-1] + 0.1 * a))
            if new_hi and C[i] < sh[-1]:
                sig["S2"].append((i, -1, sh[-1] + 0.1 * a))
    return state, sig


def filters(m, B, tf):
    C = pd.Series(B["C"])
    H, Lo = pd.Series(B["H"]), pd.Series(B["L"])
    ema = C.ewm(span=200, adjust=False).mean().to_numpy()
    d = C.diff()
    up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
    pc = C.shift(1)
    trr = pd.concat([H - Lo, (H - pc).abs(), (Lo - pc).abs()], axis=1).max(axis=1)
    hu, ld = H.diff(), -Lo.diff()
    pdm = pd.Series(np.where((hu > ld) & (hu > 0), hu, 0.0))
    ndm = pd.Series(np.where((ld > hu) & (ld > 0), ld, 0.0))
    atw = trr.ewm(alpha=1 / 14, adjust=False).mean()
    pdi = 100 * pdm.ewm(alpha=1 / 14, adjust=False).mean() / atw
    ndi = 100 * ndm.ewm(alpha=1 / 14, adjust=False).mean() / atw
    adx = (100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    hr = pd.DatetimeIndex(B["t"]).hour.to_numpy()
    sess = (hr >= 3) & (hr < 12)
    Bh = X.make_bars(m, HTF[tf])
    sth, _ = structure(Bh)
    h = np.searchsorted(Bh["t"], B["t"], "right") - 2          # last higher-timeframe bar surely closed
    htf = np.where(h >= 0, sth[np.clip(h, 0, None)], 0)
    return {"ema": ema, "rsi": rsi, "adx": adx, "sess": sess, "htf": htf}


def conf_ok(F, C, k, d, c):
    if c == "C0":
        return True
    e1 = d * (C[k] - F["ema"][k]) > 0
    e2 = F["htf"][k] == d
    e3 = d * (F["rsi"][k] - 50) > 0
    return {"C1": e1, "C2": e2, "C3": e3, "C4": F["adx"][k] >= 25, "C5": bool(F["sess"][k]),
            "C6": e1 and e2 and e3}[c]


def run_market(sym):
    m = R.R28.Mkt(sym)
    rows = []
    for tf in TFS:
        B = X.make_bars(m, tf)
        state, sig = structure(B)
        F = filters(m, B, tf)
        nb, cut = B["nb"], B["cut"]
        off = {d: np.flatnonzero(state != d) for d in (1, -1)}
        for e in ENTRIES:
            for c in CONFS:
                sel = [s for s in sig[e] if s[0] >= 200 and conf_ok(F, B["C"], s[0], s[1], c)]
                for x in EXITS:
                    free = -1
                    for k, d, S in sel:
                        if k + 1 >= nb:
                            continue
                        j = int(cut[k + 1])
                        if j <= free:
                            continue
                        sp = m.sp[j]
                        dist = (m.o[j] + sp - S) if d > 0 else (S - m.o[j])
                        if dist <= 3 * sp:
                            continue
                        if x == "RIDE":
                            q = int(np.searchsorted(off[d], k, "right"))
                            eb = int(off[d][q]) + 1 if q < len(off[d]) else nb
                        else:
                            eb = k + 1 + X.CAP
                        eod = eb >= nb
                        end = m.n - 1 if eod else int(cut[eb])
                        R1, xm = R.sim(m, j, end, d, dist, X.TGT[x], 1.0, eod)
                        R15, _ = R.sim(m, j, end, d, dist + (0.5 * sp if d > 0 else 0.0), X.TGT[x], 1.5, eod)
                        free = xm
                        rows.append((sym, tf, e, c, x, B["t"][k], k, d, R1, R15, min(eb, nb - 1) - (k + 1),
                                     dist / B["atr"][k], m.t[j], m.t[xm]))
    print(f"  {sym}: {len(rows)} trades", flush=True)
    return rows


def examples():
    m = R.R28.Mkt("GOLD")
    B = X.make_bars(m, "1h")
    state, sig = structure(B)
    out = ["Recent GOLD 1-hour structure signals (New York time; XM server = NY + 7 h). Entry = next bar's open.", ""]
    for e in ENTRIES:
        out.append(f"== {e}: {ENAME[e]}")
        for k, d, S in sig[e][-8:]:
            out.append(f"   signal candle {pd.Timestamp(B['t'][k]):%Y-%m-%d %H:%M}  {'BUY ' if d > 0 else 'SELL'}  "
                       f"close {B['C'][k]:.2f}  stop {S:.2f}")
    (OUT / "examples.txt").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            rows = [r for part in p.map(run_market, R.MARKETS) for r in part]
        df = pd.DataFrame(rows, columns=["sym", "tf", "entry", "conf", "exit", "t", "k", "d", "R1", "R15", "hb",
                                         "ratio", "tin", "tout"])
        df.to_pickle(f)
    df["per"] = df.t.map(R.per_of)
    df = df[df.per.notna()]
    df["grp"] = df.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    say("Round 101: market structure (HH+HL / LH+LL) + confluences - today's XM costs, $ = R x $33 a trade")
    say("B = 2017-22, C = 2023-24, E = 2025-26. Entries: " + "; ".join(f"{k} {v}" for k, v in ENAME.items()))
    say("Confluences: " + "; ".join(f"{k} {v}" for k, v in CNAME.items()))
    say()
    say("=================== does a confluence help? average R ($ a trade) per group, all bar sizes / entries / exits")
    for grp in R.GROUPS:
        G = df[df.grp == grp]
        for c in CONFS:
            S = G[G.conf == c]
            say(f"  {grp:6} {c} {CNAME[c]:27} " + "  ".join(
                f"{p[:1]} {S[S.per == p].R1.mean():+.3f} (${S[S.per == p].R1.mean() * R.DOL:+.2f})" for p in R.PER)
                + f"  win {100 * (S.R1 > 0).mean():.0f}%  {len(S) / 9.9:6.0f} trades/yr")
        say()
    keys = ["tf", "entry", "conf", "exit"]
    surv = []
    for grp in R.GROUPS:
        say(f"=================== {grp} (tries positive in all three periods, and gate passes)")
        G = df[df.grp == grp]
        allp = 0
        for key, g in G.groupby(keys, sort=False):
            r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
            r15 = {p: R.st_(g[g.per == p].R15)[1] for p in R.PER}
            pos = all(r[p][1] > 0 for p in R.PER)
            allp += pos
            ok = (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0
                  and r["EXAM"][1] > 0 and all(r15[p] > 0 for p in R.PER))
            if pos or ok:
                say(f"{key[0]:3} {key[1]} {key[2]} {key[3]:4} | {R.fmt(g, 'BUILD')} | {R.fmt(g, 'CHECK')} | "
                    f"{R.fmt(g, 'EXAM')} | 1.5x {r15['BUILD']:+.3f} {r15['CHECK']:+.3f} {r15['EXAM']:+.3f} {'GATE' if ok else ''}")
            if ok:
                surv.append((grp, *key))
        say(f"-- positive in all three periods: {allp} of {G.groupby(keys).ngroups}")
        say()
    say("=================== per market, all tries pooled")
    for sym in R.MARKETS:
        S = df[df.sym == sym]
        say(f"  {sym:7} " + "  ".join(f"{p[:1]} {S[S.per == p].R1.mean():+.3f}R (${S[S.per == p].R1.mean() * R.DOL:+.2f})"
                                     for p in R.PER))
    say()
    say(f"=================== gate survivors: {len(surv)}")
    for grp, tf, e, c, x in surv:
        g = df[(df.grp == grp) & (df.tf == tf) & (df.entry == e) & (df.conf == c) & (df.exit == x)]
        draws = int(min(200, max(40, 600_000 // max(len(g), 1))))
        args = [(sym, tf, x, list(zip(gs.k, gs.d, gs.hb, gs.ratio)), draws, 101 + i)
                for i, sym in enumerate(R.GROUPS[grp]) if len(gs := g[g.sym == sym])]
        with Pool(4) as p:
            parts = dict(p.map(X.rand_task, args))
        beats = []
        for pset in (("BUILD",), ("CHECK", "EXAM")):
            act, rnd = [], []
            for sym, res in parts.items():
                gs = g[g.sym == sym]
                msk = gs.per.isin(pset).to_numpy()
                act.append(gs.R1.to_numpy()[msk])
                rnd.append(res[:, msk])
            act, rnd = np.concatenate(act), np.concatenate(rnd, axis=1)
            rm = np.nanmean(rnd, axis=1)
            beats.append((act.mean() > rm).mean() * 100)
            say(f"  {grp} {tf} {e} {c} {x} {'+'.join(pset):11}: actual {act.mean():+.3f}R vs random "
                f"{np.nanmean(rm):+.3f}R, beats {beats[-1]:.0f}% of {draws}")
        say(f"  -> {'beats random' if min(beats) >= 90 else 'FAILS the random control'}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    examples() if "examples" in sys.argv else main()
