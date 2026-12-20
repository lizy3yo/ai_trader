"""Round 92: scalping - which reward-to-risk ratio is better? (plan: results/ROUND92_PLAN.md)

    python tools/round92.py          -> results/round92/results.txt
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
import round28 as R28  # noqa: E402  (loads XM minute data at today's spreads, New York clock)

OUT = ROOT / "results/round92"
NS = 1_000_000_000
MIN = 60 * NS
MARKETS = R28.MARKETS
GROUP = {**{s: "FX" for s in R28.FX}, "GOLD": "GOLD", "BTCUSD": "CRYPTO", "ETHUSD": "CRYPTO"}
TFS = (1, 5, 15)
RRS = (0.5, 1.0, 1.5, 2.0, 3.0)
MODES = {"today": 1.0, "x1.5": 1.5, "gross": 0.0}
ENTRIES = ("E1 trend pullback", "E2 breakout", "E3 fade", "E4 session open", "E0 random")
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
HOLD = 48
GAP = 12
USD = 33.0
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def stops_for(tf):
    return (0.5, 1.0, 2.0) if tf == 5 else (1.0,)


# ------------------------------------------------------------------ bars + signals
def make_bars(m, tf):
    tns = m.t.astype("int64")
    key = tns // (tf * MIN)
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], m.n] - 1
    B = dict(cut=cut, last=last, O=m.o[cut], H=np.maximum.reduceat(m.h, cut), L=np.minimum.reduceat(m.l, cut),
             C=m.c[last], smin=((key[cut] * tf) % 1440).astype(int), day=(key[cut] * tf) // 1440)
    C, H, Lo = pd.Series(B["C"]), pd.Series(B["H"]), pd.Series(B["L"])
    B["e20"] = C.ewm(span=20, adjust=False).mean().to_numpy()
    B["e50"] = C.ewm(span=50, adjust=False).mean().to_numpy()
    tr = np.fmax(B["H"], C.shift(1).to_numpy()) - np.fmin(B["L"], C.shift(1).to_numpy())
    B["atr"] = pd.Series(tr).rolling(14).mean().to_numpy()
    mid, sd = C.rolling(20).mean(), C.rolling(20).std(ddof=0)
    B["up"], B["lo"] = (mid + 2 * sd).to_numpy(), (mid - 2 * sd).to_numpy()
    dlt = C.diff()
    g = dlt.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    ls = (-dlt.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    B["rsi"] = (100 - 100 / (1 + g / ls.replace(0, np.nan))).to_numpy()
    B["hh"] = H.rolling(20).max().shift(1).to_numpy()
    B["ll"] = Lo.rolling(20).min().shift(1).to_numpy()
    nb = len(cut)
    ok = (B["smin"] < 16 * 60) | (B["smin"] >= 19 * 60)
    ok &= np.isfinite(B["atr"]) & (B["atr"] > 0)
    ok[:60] = False
    nxt = last + 1                                                # entry minute
    good_next = nxt < m.n
    gap = np.full(nb, np.inf)
    gap[good_next] = (tns[nxt[good_next]] - tns[last[good_next]]) / MIN
    ok &= gap <= 5
    B["ok"], B["nb"] = ok, nb
    return B


def spaced(idx, gap=GAP):
    out, nxt = [], -1
    for b in idx:
        if b >= nxt:
            out.append(b)
            nxt = b + gap
    return np.array(out, dtype=np.int64)


def signals(B, rng):
    O, H, Lo, C, e20, e50 = B["O"], B["H"], B["L"], B["C"], B["e20"], B["e50"]
    ok = B["ok"]
    S = {}
    L1 = ok & (e20 > e50) & (Lo <= e20) & (C > e20) & (C > O)
    S1 = ok & (e20 < e50) & (H >= e20) & (C < e20) & (C < O)
    L2 = ok & (C > B["hh"]) & (C > e50)
    S2 = ok & (C < B["ll"]) & (C < e50)
    L3 = ok & (C < B["lo"]) & (B["rsi"] < 30)
    S3 = ok & (C > B["up"]) & (B["rsi"] > 70)
    for name, lg, sh in (("E1 trend pullback", L1, S1), ("E2 breakout", L2, S2), ("E3 fade", L3, S3)):
        b = spaced(np.flatnonzero(lg | sh))
        S[name] = (b, np.where(lg[b], 1, -1))
    # E4: first 15 minutes of London (03:00 NY) / New York (08:00 NY), first close beyond it in the next 2 hours
    bs, ds = [], []
    day, smin = B["day"], B["smin"]
    cut = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    ends = np.r_[cut[1:], B["nb"]]
    for a, e in zip(cut, ends):
        sm = smin[a:e]
        for s0 in (180, 480):
            rg = np.flatnonzero((sm >= s0) & (sm < s0 + 15))
            if len(rg) == 0 or sm[rg[0]] != s0:
                continue
            hi, lo = H[a + rg].max(), Lo[a + rg].min()
            after = np.flatnonzero((sm >= s0 + 15) & (sm < s0 + 135))
            for k in after:
                b = a + k
                if not ok[b]:
                    continue
                if C[b] > hi or C[b] < lo:
                    bs.append(b)
                    ds.append(1 if C[b] > hi else -1)
                    break
    S["E4 session open"] = (np.array(bs, dtype=np.int64), np.array(ds, dtype=np.int64))
    pool = np.flatnonzero(ok)
    k = min(len(S["E1 trend pullback"][0]), len(pool))
    rb = np.sort(rng.choice(pool, size=k, replace=False))
    S["E0 random"] = (rb, rng.choice(np.array([-1, 1]), size=k))
    return S


# ------------------------------------------------------------------ exits (vectorised over trades)
def sim(m, j, d, dist, wmin, mult):
    sp = m.sp * mult
    idx = j[:, None] + np.arange(wmin)[None, :]
    h, lo, o = m.h[idx], m.l[idx], m.o[idx]
    s = sp[idx]
    px = m.o[j] + np.where(d > 0, sp[j], 0.0)
    stop = px - d * dist
    lng = (d > 0)[:, None]
    adv = np.where(lng, lo <= stop[:, None], h + s >= stop[:, None])
    fa = np.where(adv.any(1), adv.argmax(1), wmin)
    xe = j + wmin - 1
    tfill = m.c[xe] + np.where(d > 0, 0.0, sp[xe])
    out = {}
    rows = np.arange(len(j))
    for rr in RRS:
        tp = px + d * rr * dist
        fav = np.where(lng, h >= tp[:, None], lo + s <= tp[:, None])
        fav[:, 0] = False                                          # targets from the minute after entry
        ff = np.where(fav.any(1), fav.argmax(1), wmin)
        win = ff < fa
        loss = (fa <= ff) & (fa < wmin)
        k = np.where(win, ff, np.where(loss, fa, wmin - 1))
        ok_ = np.minimum(k, wmin - 1)
        oo, ss = o[rows, ok_], s[rows, ok_]
        fill = np.where(win, np.where(d > 0, np.maximum(tp, oo), np.minimum(tp, oo + ss)),
                        np.where(loss, np.where(d > 0, np.minimum(stop, oo), np.maximum(stop, oo + ss)), tfill))
        x = j + ok_
        nights = m.cum[m.rk[x]] - m.cum[m.rk[j]]
        sw = nights * np.where(d > 0, m.lng, m.sht) * px / m.ref
        out[rr] = ((fill - px) * d + sw) / dist
    return out


def task(sym):
    rng = np.random.default_rng(92 + MARKETS.index(sym))
    m = R28.Mkt(sym)
    yr = pd.DatetimeIndex(m.t).year.to_numpy()
    agg = {}
    tr_store = {}
    for tf in TFS:
        B = make_bars(m, tf)
        S = signals(B, rng)
        wmin = HOLD * tf
        for en, (b, d) in S.items():
            if len(b) == 0:
                continue
            j = B["last"][b] + 1
            keep = j + wmin < m.n
            b, d, j = b[keep], d[keep], j[keep]
            when = m.t[j]
            pk = np.select([when < np.datetime64(PER["BUILD"][1]), when < np.datetime64(PER["CHECK"][1])], [0, 1], 2)
            pk = np.where(when < np.datetime64(PER["BUILD"][0]), -1, pk)
            for sk in stops_for(tf):
                dist = sk * B["atr"][b]
                res = {md: sim(m, j, d, dist, wmin, mu) for md, mu in MODES.items()}
                cost = m.sp[j] / dist
                for p in (0, 1, 2):
                    sel = pk == p
                    n = int(sel.sum())
                    rec = {"n": n, "cost": float(cost[sel].mean()) if n else np.nan}
                    for md in MODES:
                        for rr in RRS:
                            R = res[md][rr][sel]
                            rec[(md, rr)] = (float(R.sum()), float((R * R).sum()), int((R > 0).sum()),
                                             float(R[R > 0].sum()), float(R[R <= 0].sum()))
                    agg[(tf, en, sk, p)] = rec
                if sk == 1.0 and en != "E0 random":
                    tr_store[(tf, en)] = dict(j=j, d=d, ratio=np.full(len(j), sk), pk=pk,
                                              R={rr: res["today"][rr] for rr in RRS})
    return sym, agg, tr_store


# ------------------------------------------------------------------ random timing control (only for survivors)
def rand_task(args):
    sym, tf, en, rr, sel_idx = args
    m = R28.Mkt(sym)
    B = make_bars(m, tf)
    rng = np.random.default_rng(7)
    S = pickle.load(open(OUT / "trades.pkl", "rb"))[sym][(tf, en)]
    j, d = S["j"][sel_idx], S["d"][sel_idx]
    lastb = B["last"]
    wmin = HOLD * tf
    draws = []
    for _ in range(200):
        off = rng.integers(1, 61, size=len(j)) * np.where(rng.random(len(j)) < 0.5, 1, -1)
        tt = m.t[j] + off.astype("timedelta64[D]")
        j2 = np.searchsorted(m.t, tt)
        good = (j2 < m.n - wmin - 1) & (j2 > 0)
        j2 = np.where(good, j2, 1)
        good &= np.abs(m.t[j2] - tt) <= np.timedelta64(2, "m")
        bb = np.searchsorted(lastb, j2 - 1)
        bb = np.clip(bb, 0, len(lastb) - 1)
        a = B["atr"][bb]
        good &= np.isfinite(a) & (a > 0)
        if good.sum() < 10:
            continue
        R = sim(m, j2[good], d[good], a[good], wmin, 1.0)[rr]
        draws.append(R.mean())
    return np.array(draws)


def stat(rec, md, rr):
    n = rec["n"]
    if n == 0:
        return dict(n=0, mean=np.nan, t=np.nan, win=np.nan, be=np.nan)
    s, s2, w, sw, sl = rec[(md, rr)]
    mean = s / n
    var = max(s2 / n - mean * mean, 1e-12)
    aw = sw / w if w else 0.0
    al = sl / (n - w) if n - w else 0.0
    be = -al / (aw - al) if aw - al > 0 else np.nan
    return dict(n=n, mean=mean, t=mean / np.sqrt(var / n), win=w / n, be=be)


def merge(recs):
    out = {"n": sum(r["n"] for r in recs)}
    out["cost"] = np.nansum([r["cost"] * r["n"] for r in recs]) / out["n"] if out["n"] else np.nan
    for md in MODES:
        for rr in RRS:
            out[(md, rr)] = tuple(np.sum([r[(md, rr)][q] for r in recs]) for q in range(5))
    return out


def days(p):
    a, b = PER[p]
    return np.busday_count(a, min(b, "2026-11-26"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(5) as pool:
        parts = pool.map(task, MARKETS)
    A = {sym: agg for sym, agg, _ in parts}
    pickle.dump({sym: st for sym, _, st in parts}, open(OUT / "trades.pkl", "wb"))
    pickle.dump(A, open(OUT / "agg.pkl", "wb"))
    report(A)


def report(A):
    P = ("BUILD", "CHECK", "EXAM")
    groups = {"GOLD": ["GOLD"], "FX": R28.FX, "CRYPTO": ["BTCUSD", "ETHUSD"]}

    def g_rec(syms, tf, en, sk, ps):
        return merge([A[s][(tf, en, sk, p)] for s in syms for p in ps if (tf, en, sk, p) in A[s]])

    say("Round 92 - scalping: which reward-to-risk (RRR) is better? (plan: results/ROUND92_PLAN.md)")
    say("Stop = 1 ATR of the bar size, target = RRR x stop, 48-bar time stop. $ at $33 a trade. 2017-2026 pooled unless said.")
    say("")
    say("A. RRR table - entries E1-E4 together vs random entries (E0); win% / break-even win% / avg R with costs / avg R")
    say("   with NO costs / $ a trade / $ a trading day per market")
    for gname, syms in groups.items():
        for tf in TFS:
            say(f"  {gname} {tf}-minute bars:")
            for lab, ens in (("E1-E4", ENTRIES[:4]), ("random", ("E0 random",))):
                rec = merge([g_rec(syms, tf, en, 1.0, (0, 1, 2)) for en in ens])
                nd = sum(days(p) for p in P)
                per_mkt_day = rec["n"] / nd / len(syms)
                say(f"    {lab:7s} cost {100 * rec['cost']:5.1f}% of the stop a trade, {per_mkt_day:5.2f} trades a day per market")
                for rr in RRS:
                    a, g = stat(rec, "today", rr), stat(rec, "gross", rr)
                    say(f"      1:{rr:<3g} win {100 * a['win']:4.1f}% (need {100 * a['be']:4.1f}%) | avg {a['mean']:+.3f}R with costs, "
                        f"{g['mean']:+.3f}R no costs | ${a['mean'] * USD:+6.2f} a trade, ${a['mean'] * USD * per_mkt_day:+7.2f} a day per market")
    say("")
    say("B. Each entry x bar size x RRR (stop 1 ATR): avg R BUILD / CHECK / EXAM with costs | no-cost BUILD | 1.5x spread BUILD")
    for gname, syms in groups.items():
        say(f"  {gname}:")
        for tf in TFS:
            for en in ENTRIES:
                parts = []
                for rr in RRS:
                    r = [stat(g_rec(syms, tf, en, 1.0, (k,)), "today", rr)["mean"] for k in range(3)]
                    g = stat(g_rec(syms, tf, en, 1.0, (0,)), "gross", rr)["mean"]
                    x = stat(g_rec(syms, tf, en, 1.0, (0,)), "x1.5", rr)["mean"]
                    parts.append(f"1:{rr:g} {r[0]:+.2f}/{r[1]:+.2f}/{r[2]:+.2f} g{g:+.2f} x{x:+.2f}")
                say(f"    {tf:2d}m {en:18s} " + " | ".join(parts))
    say("")
    say("C. Stop size (5-minute bars, E1-E4 together, 2017-26): avg R with costs by stop 0.5 / 1 / 2 ATR")
    for gname, syms in groups.items():
        for rr in RRS:
            parts = []
            for sk in (0.5, 1.0, 2.0):
                rec = merge([g_rec(syms, 5, en, sk, (0, 1, 2)) for en in ENTRIES[:4]])
                st = stat(rec, "today", rr)
                parts.append(f"stop {sk:g} ATR: cost {100 * rec['cost']:4.1f}%, win {100 * st['win']:4.1f}%, {st['mean']:+.3f}R")
            say(f"  {gname} 1:{rr:g} | " + " | ".join(parts))
    say("")
    say("D. Gate (stop 1 ATR, E1-E4, per market and per group): BUILD t>=2 & n>=300 & >0 -> CHECK >0 -> EXAM >0 -> 1.5x spread >0 all")
    units = {s: [s] for s in MARKETS}
    units.update({"group " + k: v for k, v in groups.items()})
    stage = [0, 0, 0, 0, 0]
    surv = []
    for un, syms in units.items():
        for tf in TFS:
            for en in ENTRIES[:4]:
                for rr in RRS:
                    stage[0] += 1
                    b = stat(g_rec(syms, tf, en, 1.0, (0,)), "today", rr)
                    if not (b["n"] >= 300 and b["mean"] > 0 and b["t"] >= 2):
                        continue
                    stage[1] += 1
                    c = stat(g_rec(syms, tf, en, 1.0, (1,)), "today", rr)
                    if not c["mean"] > 0:
                        say(f"  build pass, check fail: {un} {tf}m {en} 1:{rr:g} build {b['mean']:+.3f}R t{b['t']:.1f} | check {c['mean']:+.3f}R")
                        continue
                    stage[2] += 1
                    e = stat(g_rec(syms, tf, en, 1.0, (2,)), "today", rr)
                    if not e["mean"] > 0:
                        say(f"  check pass, exam fail: {un} {tf}m {en} 1:{rr:g} {b['mean']:+.3f} / {c['mean']:+.3f} / {e['mean']:+.3f}R")
                        continue
                    stage[3] += 1
                    xs = [stat(g_rec(syms, tf, en, 1.0, (k,)), "x1.5", rr)["mean"] for k in range(3)]
                    if min(xs) <= 0:
                        say(f"  exam pass, 1.5x fail: {un} {tf}m {en} 1:{rr:g} {b['mean']:+.3f} / {c['mean']:+.3f} / {e['mean']:+.3f}R; 1.5x {xs}")
                        continue
                    stage[4] += 1
                    surv.append((un, syms, tf, en, rr, b, c, e))
                    say(f"  ALL COST GATES PASS: {un} {tf}m {en} 1:{rr:g} {b['mean']:+.3f} / {c['mean']:+.3f} / {e['mean']:+.3f}R")
    say(f"  tried {stage[0]}, BUILD {stage[1]}, CHECK {stage[2]}, EXAM {stage[3]}, 1.5x spread {stage[4]}")
    pickle.dump(surv, open(OUT / "survivors.pkl", "wb"))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


def random_check():
    """Random timing control for the survivors of section D (appends to results.txt)."""
    surv = pickle.load(open(OUT / "survivors.pkl", "rb"))
    T = pickle.load(open(OUT / "trades.pkl", "rb"))
    say("")
    say("E. Random timing control for the section-D survivors (200 draws; same side, stop in ATR, clock time, day +-60)")
    if not surv:
        say("  no survivors - nothing to check")
    for un, syms, tf, en, rr, b, c, e in surv:
        res = []
        for era, ks in (("BUILD", (0,)), ("CHECK+EXAM", (1, 2))):
            real_s, real_n, draws = 0.0, 0, []
            jobs = []
            for s in syms:
                S = T[s][(tf, en)]
                sel = np.flatnonzero(np.isin(S["pk"], ks))
                real_s += S["R"][rr][sel].sum()
                real_n += len(sel)
                jobs.append((s, tf, en, rr, sel))
            with Pool(5) as p:
                dr = p.map(rand_task, jobs)
            k = min(len(x) for x in dr)
            rmean = np.mean([np.mean([x[i] for x in dr]) for i in range(k)]) if k else np.nan
            beat = np.mean([real_s / real_n > np.mean([x[i] for x in dr]) for i in range(k)]) if k else np.nan
            res.append(f"{era}: real {real_s / real_n:+.3f}R vs random {rmean:+.3f}R, beats {100 * beat:.0f}%")
        say(f"  {un} {tf}m {en} 1:{rr:g} | " + " | ".join(res))
    with open(OUT / "results.txt", "a", encoding="utf-8") as f:
        f.write(chr(10) + chr(10).join(L))


if __name__ == "__main__":
    random_check() if sys.argv[1:] == ["random"] else main()
