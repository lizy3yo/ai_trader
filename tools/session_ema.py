"""Session EMA Trend System (Part A) and Session Confluence System (Part B). Plan: results/SESSION_EMA_PLAN.md.

  python tools/session_ema.py trades SYM     -> results/session_ema/trades_SYM.pkl   (all candidate trades, every setup)
  python tools/session_ema.py score          -> results/session_ema/score.txt        (BUILD + CHECK gates, no exam data shown)
  python tools/session_ema.py exam           -> results/session_ema/exam.txt         (EXAM 2025-26 once, best 10 G2 survivors)
"""
from __future__ import annotations

import itertools
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import load, rsi, stats      # noqa: E402

OUT = ROOT / "results/session_ema"
MARKETS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "US500Cash", "US100Cash"]
TF = 15
H = lambda hh, mm=0: hh * 60 + mm                          # noqa: E731
# signal windows (signal bar CLOSE time, NY minutes), flat time, opening-range start
SESS = {"fx": {"core": (H(8), H(11)), "full": (H(3), H(11)), "flat": H(12), "or": H(3)},
        "idx": {"core": (H(9, 45), H(11, 30)), "full": (H(9, 45), H(15)), "flat": H(15, 55), "or": H(9, 30)},
        "btc": {"core": (H(9, 30), H(12)), "full": (H(8), H(15)), "flat": H(16), "or": H(8)}}
KIND = {s: ("idx" if s.startswith("US") else "btc" if s == "BTCUSD" else "fx") for s in MARKETS}
STOPS, TARGETS, QUOTAS = (1.5, 2.0), (1.5, 2.0), ("none", "1w2l")
PER = {"build": ("2017-01-01", "2023-01-01"), "check": ("2023-01-01", "2025-01-01"), "exam": ("2025-01-01", "2027-01-01")}


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def adx(h, l, c, n=14):
    pc, ph, pl = np.r_[np.nan, c[:-1]], np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    up, dn = h - ph, pl - l
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    w = lambda x: pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()    # noqa: E731
    atr = w(tr)
    pdi, mdi = 100 * w(pdm) / atr, 100 * w(mdm) / atr
    dx = 100 * np.abs(pdi - mdi) / np.where(pdi + mdi > 0, pdi + mdi, np.nan)
    return w(np.nan_to_num(dx))


def features(M):
    """Per 15-min bar: trend side, EMAs, ADX, vote parts, close minute, flat minute index."""
    c, h, l = M["c5"], M["h5"], M["l5"]
    t = pd.DatetimeIndex(M["t"])
    s1 = pd.Series(M["c"], index=t).resample("60min", label="left", closed="left").last().dropna()
    e50, e200 = s1.ewm(span=50, adjust=False).mean(), s1.ewm(span=200, adjust=False).mean()
    side = np.where((e50 > e200) & (s1 > e200), 1, np.where((e50 < e200) & (s1 < e200), -1, 0))
    side[:200] = 0
    end1 = (s1.index + pd.Timedelta("60min")).to_numpy()
    k = np.searchsorted(end1, M["t5"] + np.timedelta64(TF, "m"), side="right") - 1
    F = {"trend": np.where(k >= 0, side[np.clip(k, 0, None)], 0)}
    for n in (9, 20, 21, 50):
        F[f"e{n}"] = ema(c, n)
    F["adx"] = adx(h, l, c)
    F["close_min"] = M["mins5"] + TF
    kind = SESS[KIND[M["sym"]]]
    # opening range (first 30 minutes from the market's open) per day
    day = M["day5"]
    in_or = (M["mins5"] >= kind["or"]) & (M["mins5"] < kind["or"] + 30)
    g = pd.DataFrame({"day": day[in_or], "h": h[in_or], "l": l[in_or]}).groupby("day").agg(h=("h", "max"), l=("l", "min"))
    orh, orl = g.h.reindex(day).to_numpy(), g.l.reindex(day).to_numpy()
    or_done = F["close_min"] >= kind["or"] + 30 + (TF if kind["or"] % TF else 0)
    v_or = np.where(or_done & (c > orh), 1, np.where(or_done & (c < orl), -1, 0))
    dh = pd.Series(h).shift(1).rolling(20).max().to_numpy()
    dl = pd.Series(l).shift(1).rolling(20).min().to_numpy()
    r14 = rsi(c, 14)
    F["vote"] = (F["trend"] + np.sign(F["e9"] - F["e21"]) + np.sign(c - M["vwap5"])
                 + np.where(c > M["pdh5"], 1, np.where(c < M["pdl5"], -1, 0)) + v_or
                 + np.where(c > dh, 1, np.where(c < dl, -1, 0)) + np.where(r14 > 55, 1, np.where(r14 < 45, -1, 0)))
    flat_ts = M["day5"] + np.timedelta64(kind["flat"], "m")
    F["xend"] = np.searchsorted(M["t"], flat_ts) - 1
    return F


def simulate(M, sig, dirs, S, xend, km, sp):
    """Entry at the first minute of the bar after `sig`. Returns per target: R, entry minute, exit minute."""
    o, h, l, c = M["o"], M["h"], M["l"], M["c"]
    st5, nmin = M["start5"], len(o)
    res = {tm: (np.full(len(sig), np.nan), np.full(len(sig), -1), np.full(len(sig), -1)) for tm in TARGETS}
    for n, (i, d, s, xe) in enumerate(zip(sig, dirs, S, xend)):
        if i + 1 >= len(st5) or not np.isfinite(s) or s <= 0:
            continue
        e = st5[i + 1]
        x = min(int(xe), int(M["flat_idx"][e]), nmin - 1)
        if x <= e:
            continue
        if d > 0:
            px = o[e] + sp[e]
            adv = np.maximum.accumulate(px - l[e:x + 1])
            fav = np.maximum.accumulate(h[e:x + 1] - px)
            last = c[x] - px
        else:
            px = o[e]
            adv = np.maximum.accumulate(h[e:x + 1] + sp[e:x + 1] - px)
            fav = np.maximum.accumulate(px - l[e:x + 1] - sp[e:x + 1])
            last = px - (c[x] + sp[x])
        stop = km * s
        js = np.searchsorted(adv, stop, side="left")
        for tm in TARGETS:
            jt = np.searchsorted(fav, tm * stop, side="left")
            R, E, X = res[tm]
            if js < len(adv) and js <= jt:
                R[n], X[n] = -1.0, e + js
            elif jt < len(fav):
                R[n], X[n] = tm, e + jt
            else:
                R[n], X[n] = last / stop, x
            E[n] = e
    return res


def signal_sets(M, F):
    """Yields (part, params, sig idx, dirs)."""
    kind = SESS[KIND[M["sym"]]]
    cm = F["close_min"]
    for wname in ("core", "full"):
        a, z = kind[wname]
        inw = (cm >= a) & (cm <= z)
        for fa, sl in ((9, 21), (20, 50)):
            diff = np.sign(F[f"e{fa}"] - F[f"e{sl}"])
            prev = np.r_[0, diff[:-1]]
            cross = (diff != prev) & (diff != 0) & (prev != 0)
            base = inw & cross & (diff == F["trend"]) & (F["trend"] != 0)
            for ax in ("off", "on"):
                m = base & (F["adx"] > 20) if ax == "on" else base
                idx = np.flatnonzero(m)
                yield "A", f"ema{fa}/{sl} {wname} adx_{ax}", idx, F["trend"][idx]
        vote = F["vote"] * F["trend"]                       # votes in the trend's direction
        for V in (5, 6, 7):
            ok = (vote >= V) & (F["trend"] != 0)
            first = ok & ~np.r_[False, ok[:-1]]             # vote newly reaches >= V
            idx = np.flatnonzero(first & inw)
            yield "B", f"vote>={V} {wname}", idx, F["trend"][idx]


def trades(sym):
    M = load(sym, TF)
    F = features(M)
    atr = M["atr5"]
    zero = np.zeros_like(M["sp"])
    rows = []
    for part, prm, idx, dirs in signal_sets(M, F):
        for km in STOPS:
            S = atr[idx]
            keep = np.isfinite(S) & (M["sp_bar"][idx] <= 0.10 * km * S)
            ii, dd, SS = idx[keep], dirs[keep], S[keep]
            xe = F["xend"][ii]
            res = simulate(M, ii, dd, SS, xe, km, M["sp"])
            res0 = simulate(M, ii, dd, SS, xe, km, zero)
            for tm in TARGETS:
                R, E, X = res[tm]
                ok = E >= 0
                rows.append({"sym": sym, "part": part, "prm": prm, "km": km, "tm": tm,
                             "ent": M["t"][E[ok]], "ext": M["t"][X[ok]], "R": R[ok], "R0": res0[tm][0][ok], "dir": dd[ok]})
    OUT.mkdir(parents=True, exist_ok=True)
    pickle.dump(rows, open(OUT / f"trades_{sym}.pkl", "wb"))
    print(sym, len(rows), "setups,", sum(len(r["R"]) for r in rows), "candidate trades")


def sequence(cands, quota, scope="market"):
    """cands: DataFrame sym, ent, ext, R, R0 (candidate trades). One open trade per market; quota reacts to CLOSED trades.
    scope 'market': quota per market and day; 'account': quota counts all markets' closed trades that day."""
    cands = cands.sort_values("ent", kind="stable")
    last_exit = {}
    closed = {}                                             # key -> list of (exit time, R) for the current day
    cur_day = {}
    take = np.zeros(len(cands), bool)
    for n, (sym, ent, ext, R) in enumerate(zip(cands.sym.to_numpy(), cands.ent.to_numpy(), cands.ext.to_numpy(),
                                               cands.R.to_numpy())):
        if sym in last_exit and ent <= last_exit[sym]:
            continue
        key = sym if scope == "market" else "ALL"
        day = ent.astype("datetime64[D]")
        if cur_day.get(key) != day:
            cur_day[key], closed[key] = day, []
        if quota == "1w2l":
            done = [r for x, r in closed[key] if x < ent]
            if sum(r > 0 for r in done) >= 1 or sum(r < 0 for r in done) >= 2:
                continue
        take[n] = True
        last_exit[sym] = ext
        closed[key].append((ext, R))
    return cands[take]


def load_all():
    S = {}
    for sym in MARKETS:
        for r in pickle.load(open(OUT / f"trades_{sym}.pkl", "rb")):
            k = (r["part"], r["prm"], r["km"], r["tm"])
            S.setdefault(k, {})[sym] = pd.DataFrame({"sym": sym, "ent": r["ent"], "ext": r["ext"], "R": r["R"], "R0": r["R0"]})
    return S


def setups():
    """All 1,400 setups -> (name, sym or ALL, quota, scope, trade DataFrame)."""
    for k, per in load_all().items():
        part, prm, km, tm = k
        base = f"{part} {prm} stop{km} tgt{tm}"
        for q in QUOTAS:
            seqs = {sym: sequence(df, q) for sym, df in per.items()}
            for sym, df in seqs.items():
                yield base, sym, q, df
            yield base, "ALL", q, pd.concat(seqs.values())
        yield base, "ALL", "1w2l-account", sequence(pd.concat(per.values()), "1w2l", "account")


def pstats(df, p):
    a, z = PER[p]
    m = (df.ent >= np.datetime64(a)) & (df.ent < np.datetime64(z))
    d = df[m]
    s = stats(d.R.to_numpy(float), d.ent.to_numpy())
    s["avg0"] = float(d.R0.mean()) if len(d) else np.nan
    return s


def score():
    rows = []
    for base, sym, q, df in setups():
        b, c = pstats(df, "build"), pstats(df, "check")
        rows.append({"setup": base, "sym": sym, "quota": q, "part": base[0],
                     "b_n": b["n"], "b_avg": b.get("avg", np.nan), "b_t": b.get("td", np.nan), "b_yrs": b.get("yrs_pos", 0),
                     "b_avg0": b["avg0"], "c_n": c["n"], "c_avg": c.get("avg", np.nan), "c_t": c.get("td", np.nan),
                     "c_avg0": c["avg0"]})
    T = pd.DataFrame(rows)
    nmin = np.where(T.sym == "ALL", 250, 150)
    T["G1"] = (T.b_n >= nmin) & (T.b_avg >= 0.05) & (T.b_t >= 3) & (T.b_yrs >= 4)
    T["G2"] = T.G1 & (T.c_avg >= 0.03) & (T.c_t >= 1.5)
    T.to_csv(OUT / "configs.csv", index=False)
    L = [f"{len(T)} setups (Part A {int((T.part == 'A').sum())}, Part B {int((T.part == 'B').sum())})", ""]
    for part in ("A", "B"):
        P = T[T.part == part]
        L.append(f"== Part {part}: G1 {int(P.G1.sum())}, G1+G2 {int(P.G2.sum())}")
        L.append(f"   average setup BUILD: {P.b_avg.mean():+.3f}R after spread, {P.b_avg0.mean():+.3f}R before spread; "
                 f"share of setups positive after spread {np.mean(P.b_avg > 0):.0%}")
        L.append(f"   average setup CHECK: {P.c_avg.mean():+.3f}R after spread, {P.c_avg0.mean():+.3f}R before spread")
        for q in ("none", "1w2l", "1w2l-account"):
            Q = P[P.quota == q]
            if len(Q):
                L.append(f"   quota {q:13s}: {len(Q):4d} setups, BUILD avg {Q.b_avg.mean():+.3f}R, trades {Q.b_n.mean():.0f}")
        L.append("   by market (best BUILD t of its setups, average BUILD R):")
        for sym, G in P.groupby("sym"):
            L.append(f"      {sym:10s} best t {G.b_t.max():+.1f}, avg {G.b_avg.mean():+.3f}R (before spread {G.b_avg0.mean():+.3f}R)")
        L.append("")
    G1 = T[T.G1].sort_values("b_t", ascending=False)
    L.append("== G1 survivors (BUILD 2017-22) and their CHECK 2023-24")
    for _, r in G1.iterrows():
        L.append(f"   {r.setup:42s} {r.sym:9s} {r.quota:12s} build {r.b_n:5.0f} {r.b_avg:+.3f}R t {r.b_t:+.1f} yrs {r.b_yrs} | "
                 f"check {r.c_n:4.0f} {r.c_avg:+.3f}R t {r.c_t:+.1f} {'G2' if r.G2 else ''}")
    txt = "\n".join(L)
    print(txt)
    (OUT / "score.txt").write_text(txt, encoding="utf-8")


def exam():
    T = pd.read_csv(OUT / "configs.csv")
    fin = T[T.G2].sort_values("c_t", ascending=False).head(10)
    L = [f"EXAM 2025-26, once, {len(fin)} finalists (G2 survivors, best CHECK t first)", ""]
    want = set(zip(fin.setup, fin.sym, fin.quota))
    if not want:
        L.append("no G2 survivors -> no exam")
    for base, sym, q, df in setups():
        if (base, sym, q) not in want:
            continue
        e = pstats(df, "exam")
        ok = e["n"] >= 20 and e["avg"] > 0.03 and e["td"] >= 2 and e["mo_pos"] >= 0.5
        L.append(f"   {base:42s} {sym:9s} {q:12s} exam {e['n']:4d} trades, {e.get('avg', np.nan):+.3f}R, t {e.get('td', np.nan):+.1f}, "
                 f"months up {e.get('mo_pos', np.nan):.0%} -> {'PASS' if ok else 'FAIL'}")
    txt = "\n".join(L)
    print(txt)
    (OUT / "exam.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "trades":
        trades(sys.argv[2])
    else:
        {"score": score, "exam": exam}[cmd]()
