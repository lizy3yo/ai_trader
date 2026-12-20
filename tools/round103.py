"""Round 103: did we miss a confluence? Tag every trade of rounds 99-102 with ~20 confluences and search singles / pairs.

Plan (written before any result): results/ROUND103_PLAN.md
    python tools/round103.py   -> results/round103/results.txt (+ tagged.pkl, not for git)
"""
from __future__ import annotations

import itertools
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round101 as Y  # noqa: E402

X, R = Y.X, Y.R
OUT = R.ROOT / "results/round103"
OUT.mkdir(parents=True, exist_ok=True)
HTF = {"15m": "1h", "1h": "4h", "4h": "D"}
FEAT = {  # name: labels (code = index)
    "EMA200": ["with", "against"], "EMA50": ["with", "against"], "EMA50 slope": ["with", "against"],
    "dist EMA200": ["<1 ATR", "1-3 ATR", ">3 ATR"], "RSI (side)": ["<40", "40-60", ">60"],
    "ADX": ["<20", "20-30", ">30"], "volatility": ["low", "normal", "high"],
    "session": ["Asia", "London", "overlap", "NY pm", "n/a"], "weekday": ["Mon", "Tue", "Wed", "Thu", "Fri", "weekend"],
    "daily trend": ["with", "against"], "yesterday candle": ["with", "against"],
    "vs yesterday H/L": ["beyond with", "inside", "beyond against"], "Bollinger %B (side)": ["<0.2", "0.2-0.8", ">0.8"],
    "signal body": ["<0.3", "0.3-0.7", ">0.7"], "stop size": ["<1 ATR", "1-2 ATR", ">2 ATR"],
    "last 5 closes with": ["0-1", "2-3", "4-5"], "spread/stop": ["<5%", "5-15%", ">15%"],
    "weekly trend": ["with", "against"], "20-bar momentum": ["with", "against"], "HTF structure": ["with", "none", "against"],
}
FN = list(FEAT)
PI = {"BUILD": 0, "CHECK": 1, "EXAM": 2}
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def load_trades():
    parts = []
    d = pd.read_pickle(R.ROOT / "results/round99/trades.pkl")
    d = d[(d["style"] == "R") & (d.side == "both")].assign(fam="EMA cross", ratio=1.5)
    parts.append(d[["fam", "sym", "tf", "k", "d", "t", "R1", "R15", "ratio"]])
    d = pd.read_pickle(R.ROOT / "results/round100/trades.pkl")
    parts.append(d[d.exit == "2R"].assign(fam="pullback rules")[["fam", "sym", "tf", "k", "d", "t", "R1", "R15", "ratio"]])
    d = pd.read_pickle(R.ROOT / "results/round101/trades.pkl")
    parts.append(d[(d.conf == "C0") & (d.exit == "2R")].assign(fam="structure")[
        ["fam", "sym", "tf", "k", "d", "t", "R1", "R15", "ratio"]])
    d = pd.read_pickle(R.ROOT / "results/round102/trades.pkl", )
    d = d[(d.conf.astype(str) == "F0") & (d.exit.astype(str) == "X2")]
    parts.append(d.assign(fam="structure+fib")[["fam", "sym", "tf", "k", "d", "t", "R1", "R15", "ratio"]])
    T = pd.concat([p.astype({"sym": str, "tf": str}) for p in parts], ignore_index=True)
    T = T.drop_duplicates(["fam", "sym", "tf", "k", "d"]).reset_index(drop=True)
    T["per"] = T.t.map(R.per_of)
    T = T[T.per.notna()].reset_index(drop=True)
    T["grp"] = T.sym.map({s: g for g, ss in R.GROUPS.items() for s in ss})
    return T


def ind(B):
    C, H, Lo, O = pd.Series(B["C"]), pd.Series(B["H"]), pd.Series(B["L"]), pd.Series(B["O"])
    A = pd.Series(B["atr"])
    e200 = C.ewm(span=200, adjust=False).mean()
    e50 = C.ewm(span=50, adjust=False).mean()
    dd = C.diff()
    up = dd.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-dd.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    pc = C.shift(1)
    tr = pd.concat([H - Lo, (H - pc).abs(), (Lo - pc).abs()], axis=1).max(axis=1)
    hu, ld = H.diff(), -Lo.diff()
    pdm = pd.Series(np.where((hu > ld) & (hu > 0), hu, 0.0))
    ndm = pd.Series(np.where((ld > hu) & (ld > 0), ld, 0.0))
    atw = tr.ewm(alpha=1 / 14, adjust=False).mean()
    pdi = 100 * pdm.ewm(alpha=1 / 14, adjust=False).mean() / atw
    ndi = 100 * ndm.ewm(alpha=1 / 14, adjust=False).mean() / atw
    adx = (100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)).ewm(alpha=1 / 14, adjust=False).mean()
    sma, sd = C.rolling(20).mean(), C.rolling(20).std()
    return {"C": C.to_numpy(), "e200": e200.to_numpy(), "e50": e50.to_numpy(), "sl50": (e50 - e50.shift(10)).to_numpy(),
            "rsi": rsi.to_numpy(), "adx": adx.to_numpy(), "A": A.to_numpy(),
            "vr": (A / A.rolling(200, min_periods=50).median()).to_numpy(),
            "pb": ((C - (sma - 2 * sd)) / (4 * sd)).to_numpy(),
            "body": ((C - O).abs() / (H - Lo).replace(0, np.nan)).to_numpy(),
            "up5": (dd > 0).astype(float).rolling(5).sum().to_numpy(), "dn5": (dd < 0).astype(float).rolling(5).sum().to_numpy(),
            "mom": (C - C.shift(20)).to_numpy()}


def cut3(x, a, b):
    return np.where(x < a, 0, np.where(x <= b, 1, 2))


def tag_sym(args):
    sym, T = args
    m = R.R28.Mkt(sym)
    Bd = X.make_bars(m, "D")
    dC, dO, dH, dL = Bd["C"], Bd["O"], Bd["H"], Bd["L"]
    de50 = pd.Series(dC).ewm(span=50, adjust=False).mean().to_numpy()
    dts = pd.DatetimeIndex(Bd["t"])
    wk = pd.Series(dC, index=dts).resample("W-FRI").last().dropna()
    we20 = wk.ewm(span=20, adjust=False).mean()
    wav = (wk.index + pd.Timedelta(days=1)).to_numpy()
    codes = np.zeros((len(T), len(FN)), np.int8)
    for tf, idx in T.groupby("tf").groups.items():
        idx = np.asarray(idx)
        B = Bd if tf == "D" else X.make_bars(m, tf)
        I = ind(B)
        k = T.k.to_numpy()[idx].astype(int)
        d = T.d.to_numpy()[idx].astype(int)
        ratio = T.ratio.to_numpy()[idx].astype(float)
        tt = B["t"][k]
        C = I["C"][k]
        w = lambda s: np.where(np.sign(s) * d > 0, 0, 1)  # noqa: E731  with / against
        f = {}
        f["EMA200"] = w(C - I["e200"][k])
        f["EMA50"] = w(C - I["e50"][k])
        f["EMA50 slope"] = w(I["sl50"][k])
        f["dist EMA200"] = cut3(np.abs(C - I["e200"][k]) / I["A"][k], 1, 3)
        rs = np.where(d > 0, I["rsi"][k], 100 - I["rsi"][k])
        f["RSI (side)"] = cut3(rs, 40, 60)
        f["ADX"] = cut3(I["adx"][k], 20, 30)
        f["volatility"] = cut3(I["vr"][k], 0.8, 1.25)
        hr = pd.DatetimeIndex(tt).hour.to_numpy()
        ses = np.select([(hr >= 19) | (hr < 3), hr < 8, hr < 12], [0, 1, 2], 3)
        f["session"] = np.full(len(k), 4) if tf == "D" else ses
        wd = pd.DatetimeIndex(tt + np.timedelta64(7, "h")).weekday.to_numpy()     # trading day (17:00 NY roll)
        f["weekday"] = np.minimum(wd, 5)
        di = np.searchsorted(Bd["t"], tt, "right") - 2
        ok = di >= 0
        di = np.clip(di, 0, None)
        f["daily trend"] = np.where(ok, w(dC[di] - de50[di]), 1)
        f["yesterday candle"] = np.where(ok, w(dC[di] - dO[di]), 1)
        above, below = C > dH[di], C < dL[di]
        f["vs yesterday H/L"] = np.where(d > 0, np.select([above, below], [0, 2], 1), np.select([below, above], [0, 2], 1))
        pb = np.where(d > 0, I["pb"][k], 1 - I["pb"][k])
        f["Bollinger %B (side)"] = cut3(pb, 0.2, 0.8)
        f["signal body"] = cut3(I["body"][k], 0.3, 0.7)
        f["stop size"] = cut3(ratio, 1, 2)
        st5 = np.where(d > 0, I["up5"][k], I["dn5"][k])
        f["last 5 closes with"] = cut3(st5, 1.5, 3.5)
        j = B["cut"][np.minimum(k + 1, B["nb"] - 1)]
        f["spread/stop"] = cut3(m.sp[j] / (ratio * I["A"][k]), 0.05, 0.15)
        wi = np.searchsorted(wav, tt, "right") - 1
        f["weekly trend"] = np.where(wi >= 0, w(wk.to_numpy()[np.clip(wi, 0, None)] - we20.to_numpy()[np.clip(wi, 0, None)]), 1)
        f["20-bar momentum"] = w(I["mom"][k])
        if tf in HTF:
            Bh = X.make_bars(m, HTF[tf])
            sth, _ = Y.structure(Bh)
            h = np.searchsorted(Bh["t"], tt, "right") - 2
            s = np.where(h >= 0, sth[np.clip(h, 0, None)], 0) * d
            f["HTF structure"] = np.select([s > 0, s < 0], [0, 2], 1)
        else:
            f["HTF structure"] = np.ones(len(k), int)
        for c, n in enumerate(FN):
            codes[idx, c] = f[n]
    print(f"  {sym}: tagged {len(T)}", flush=True)
    return codes


def search(F, R1, R15, per, mon, nmon_b, min_n=200, tmin=3.0):
    """All singles and pairs; returns list of (desc, n_build, avg B, monthly t, avg C, avg E)."""
    out = []
    nf = F.shape[1]
    cards = [len(FEAT[n]) for n in FN]
    b = per == 0
    combos = [((i,), None) for i in range(nf)] + [((i, j), None) for i, j in itertools.combinations(range(nf), 2)]
    for cols, _ in combos:
        code = np.zeros(len(R1), np.int64)
        size = 1
        for c in cols:
            code = code * cards[c] + F[:, c]
            size *= cards[c]
        nB = np.bincount(code[b], minlength=size)
        sB = np.bincount(code[b], R1[b], minlength=size)
        cand = np.flatnonzero((nB >= min_n) & (sB > 0))
        if not len(cand):
            continue
        ms = np.bincount(code[b] * nmon_b + mon[b], R1[b], minlength=size * nmon_b).reshape(size, nmon_b)
        for v in cand:
            x = ms[v]
            sd = x.std(ddof=1)
            t = x.mean() / sd * np.sqrt(nmon_b) if sd > 0 else 0
            if t < tmin:
                continue
            res = [sB[v] / nB[v]]
            okk = True
            for p in (1, 2):
                mk = (per == p) & (code == v)
                if mk.sum() < 20 or R1[mk].mean() <= 0:
                    okk = False
                    break
                res.append(R1[mk].mean())
            if not okk:
                continue
            if any(R15[(per == p) & (code == v)].mean() <= 0 for p in (0, 1, 2)):
                continue
            desc = " & ".join(f"{FN[c]}={FEAT[FN[c]][(v // int(np.prod([cards[q] for q in cols[i + 1:]]))) % cards[c]]}"
                              for i, c in enumerate(cols))
            out.append((desc, int(nB[v]), res[0], t, res[1], res[2]))
    return out


def main():
    f = OUT / "tagged.pkl"
    if f.exists():
        T = pd.read_pickle(f)
    else:
        T = load_trades()
        print(f"trades after de-duplication: {len(T)}", flush=True)
        groups = [(s, T[T.sym == s].reset_index(drop=True)) for s in R.MARKETS]
        with Pool(4) as p:
            res = p.map(tag_sym, groups)
        T = pd.concat([g.assign(**{n: c[:, i] for i, n in enumerate(FN)}) for (s, g), c in zip(groups, res)],
                      ignore_index=True)
        T.to_pickle(f)
    T["pi"] = T.per.map(PI)
    T["mon"] = (pd.DatetimeIndex(T.t).year - 2017) * 12 + pd.DatetimeIndex(T.t).month - 1
    yrs = {0: 6.0, 1: 2.0, 2: 1.9}
    say("Round 103: did we miss a confluence? Every trade of rounds 99-102 (2R exit) tagged with 20 confluences.")
    say(f"Trades: {len(T):,} (BUILD 2017-22 / CHECK 2023-24 / EXAM 2025-26), today's XM costs, $ = R x $33.")
    say()
    say("=================== each confluence on its own, all families pooled: $ a trade B / C / E (share of trades)")
    for grp in R.GROUPS:
        G = T[T.grp == grp]
        base = [G[G.pi == p].R1.mean() * R.DOL for p in range(3)]
        say(f"--- {grp}: all trades ${base[0]:+.2f} / ${base[1]:+.2f} / ${base[2]:+.2f}")
        best = []
        for n in FN:
            for v, lab in enumerate(FEAT[n]):
                S = G[G[n] == v]
                if len(S) < 500:
                    continue
                a = [S[S.pi == p].R1.mean() * R.DOL for p in range(3)]
                best.append((min(a), n, lab, a, len(S) / len(G)))
        for mn, n, lab, a, sh in sorted(best, key=lambda z: -z[0]):
            say(f"   {n + ' = ' + lab:38} ${a[0]:+6.2f} / ${a[1]:+6.2f} / ${a[2]:+6.2f}  ({100 * sh:4.1f}% of trades)")
        say()
    fams = ["EMA cross", "pullback rules", "structure", "structure+fib", "ALL"]
    rng = np.random.default_rng(103)
    real_tot, plac_tot = [], np.zeros(20)
    say("=================== search: singles + pairs, chosen on BUILD (n >= 200, avg > 0, monthly t >= 3), then CHECK > 0,"
        " EXAM > 0, 1.5 x spread > 0")
    say("    'luck' = the same search with confluences shuffled between trades (20 runs): average / most")
    for fam in fams:
        for grp in R.GROUPS:
            S = T[(T.grp == grp) & ((T.fam == fam) if fam != "ALL" else True)]
            if len(S) < 1000:
                continue
            F = S[FN].to_numpy(np.int64)
            args = (S.R1.to_numpy(float), S.R15.to_numpy(float), S.pi.to_numpy(), S.mon.to_numpy() % 72, 72)
            mon = S.mon.to_numpy()
            mon_b = np.where(S.pi.to_numpy() == 0, mon, 0)
            real = search(F, args[0], args[1], args[2], mon_b, 72)
            pl = []
            for r in range(20):
                pl.append(len(search(F[rng.permutation(len(F))], args[0], args[1], args[2], mon_b, 72)))
            plac_tot += np.array(pl)
            real_tot += [(fam, grp, *x) for x in real]
            say(f"  {fam:15} {grp:6} trades {len(S):8,}: survivors {len(real):3d} | luck {np.mean(pl):5.1f} avg, "
                f"{max(pl):3d} most")
    say(f"  TOTAL survivors {len(real_tot)} vs luck {plac_tot.mean():.1f} avg ({plac_tot.min():.0f}-{plac_tot.max():.0f})")
    say()
    say("=================== real survivors (best BUILD t first): $ a trade B / C / E, BUILD trades a year")
    for fam, grp, desc, nb, aB, t, aC, aE in sorted(real_tot, key=lambda z: -z[5])[:40]:
        say(f"  {fam:14} {grp:6} {desc:70} ${aB * R.DOL:+6.2f} / ${aC * R.DOL:+6.2f} / ${aE * R.DOL:+6.2f}"
            f"  t {t:.1f}  {nb / yrs[0]:5.0f}/yr")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
