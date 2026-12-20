"""Round 108: GOLD - sell at night / close next day, invalidation exits (no targets), chart patterns.

Plan (written before any result): results/ROUND108_PLAN.md
    python tools/round108.py [fresh]   -> results/round108/results.txt (+ trades.pkl, not for git)
    python tools/round108.py examples  -> results/round108/examples.txt (recent pattern signals to check on a chart)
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
import round100 as X  # noqa: E402
import round105 as Z  # noqa: E402

OUT = R.ROOT / "results/round108"
OUT.mkdir(parents=True, exist_ok=True)
NP = 3
CAP = 500
WARM = 300
HOURS = [h for h in range(24) if h != 17]
PATS = {"DT": "double top / bottom", "TT": "triple top / bottom", "HS": "head and shoulders", "RECT": "rectangle",
        "DTRI": "flat-side triangle", "STRI": "symmetrical triangle", "WEDGE": "wedge", "FLAG": "flag",
        "SFP": "failed breakout"}
SIDE = {-1: "SELL", 1: "BUY"}
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


class Ctx:
    """Bars plus a 'sell space' view: for buys every price is negated, so each rule is written once, for sells."""

    def __init__(self, m, tf):
        self.m, self.tf = m, tf
        self.B = B = X.make_bars(m, tf)
        self.cut, self.nb, self.A, self.t = B["cut"], B["nb"], B["atr"], B["t"]
        D = X.make_bars(m, "D")
        e20 = pd.Series(D["C"]).ewm(span=20, adjust=False).mean().to_numpy()
        te = np.r_[B["t"][1:], B["t"][-1]]                     # entry time = start of the next bar
        i = np.searchsorted(D["t"], te, "right") - 2            # last daily bar that is already closed
        self.down = np.where(i >= 20, np.sign(B["C"] - e20[np.maximum(i, 0)]), 0.0)   # -1 below EMA20, +1 above
        self.view = {}
        for d in (-1, 1):
            hi, lo = (B["H"], B["L"]) if d < 0 else (-B["L"], -B["H"])
            c = -d * B["C"]
            ph, pl = X.pivots(hi, lo, NP)
            conf = np.full(self.nb, np.inf)                     # swing high that becomes known at this bar
            p = np.flatnonzero(ph[:self.nb - NP])
            conf[p + NP] = hi[p]
            self.view[d] = (hi, lo, c, np.flatnonzero(ph), np.flatnonzero(pl), conf)


def trade(x, k, d, lv0, rule, mult):
    """Signal at bar k's close, filled at the next open. Returns (R, exit minute, first free bar) or None."""
    m, cut, nb = x.m, x.cut, x.nb
    _, _, c, _, _, conf = x.view[d]
    if k + 1 >= nb or not np.isfinite(x.A[k]) or not np.isfinite(lv0):
        return None
    j = int(cut[k + 1])
    px = m.o[j] + (m.sp[j] * mult if d > 0 else 0.0)
    dist = lv0 + 0.5 * x.A[k] - (-d * px)
    if dist <= max(3 * m.sp[j], 0.3 * x.A[k]):
        return None
    last = min(k + 1 + (23 if rule in ("T", "TV") else CAP), nb)
    eb = last
    if rule != "T":
        lv = np.minimum(lv0, np.minimum.accumulate(conf[k + 1:last]))
        out = np.flatnonzero(c[k + 1:last] > lv)
        if len(out):
            eb = k + 1 + int(out[0]) + 1
    eod = eb >= nb
    end = m.n - 1 if eod else int(cut[eb])
    r, xm = R.sim(m, j, end, d, dist, None, mult, eod)
    free = int(np.searchsorted(cut, xm, "right")) - 1 if xm < end else eb - 1
    return r, xm, max(free, k + 1), dist / x.A[k]


def level(x, k, d):
    """Last swing high (sell space) known at bar k that is above the close."""
    hi, _, c, ph, _, _ = x.view[d]
    q = int(np.searchsorted(ph, k - NP, "right")) - 1
    for i in range(q, max(q - 40, -1), -1):
        if hi[ph[i]] > c[k]:
            return hi[ph[i]]
    return np.nan


def run(x, sig, d, rule, tag):
    rows, free = [], 0
    for k, lv0 in sig:
        if k < free:
            continue
        a = trade(x, k, d, lv0, rule, 1.0)
        if a is None:
            continue
        b = trade(x, k, d, lv0, rule, 1.5)
        free = a[2]
        rows.append((*tag, x.t[k], k, d, a[0], b[0] if b else np.nan, a[3], x.m.t[int(x.cut[k + 1])], x.m.t[a[1]]))
    return rows


def part_a():
    x = Ctx(R.R28.Mkt("GOLD"), "1h")
    c = x.B["C"]
    hr = np.r_[pd.DatetimeIndex(x.t).hour.to_numpy()[1:], -1]
    ago = np.r_[np.full(23, np.nan), c[:-23]]
    rows = []
    for h in HOURS:
        ks = [k for k in np.flatnonzero(hr == h) if k >= WARM]
        lv = {k: level(x, k, -1) for k in ks}
        for f in ("F0", "F1", "F2", "F3"):
            ok = [k for k in ks if (f in ("F0", "F2") or x.down[k] < 0) and (f in ("F0", "F1") or c[k] < ago[k])]
            for rule in ("T", "V", "TV"):
                rows += run(x, [(k, lv[k]) for k in ok], -1, rule, ("A", "1h", f"{h:02d}:00", f, rule))
    return rows


def patterns(x, d):
    """Bearish patterns in sell space -> {name: [(bar, last-swing level, broken-line level)]}."""
    hi, lo, c, ph, pl, _ = x.view[d]
    A, nb = x.A, x.nb
    out = {p: [] for p in PATS}
    fired = set()
    ev = np.unique(np.r_[ph, pl]) + NP
    ev = ev[(ev >= WARM) & (ev < nb)]
    for e, nxt in zip(ev, np.r_[ev[1:], nb]):
        a = A[e]
        if not np.isfinite(a):
            continue
        qh, ql = int(np.searchsorted(ph, e - NP, "right")), int(np.searchsorted(pl, e - NP, "right"))
        if qh < 3 or ql < 3:
            continue
        h0, h1, h2 = ph[qh - 3], ph[qh - 2], ph[qh - 1]
        l1, l2 = pl[ql - 2], pl[ql - 1]
        H0, H1, H2, L1, L2 = hi[h0], hi[h1], hi[h2], lo[l1], lo[l2]
        ks = np.arange(e, min(nxt, max(h2, l2) + 30))
        if not len(ks):
            continue
        flat = lambda v: np.full(len(ks), v)  # noqa: E731
        line = lambda p, P, q, Q: P + (Q - P) / (q - p) * (ks - p)  # noqa: E731
        vA, vB = (lo[h1:h2 + 1].min(), lo[h0:h1 + 1].min())
        cand = []
        if abs(H1 - H2) <= 0.5 * a and min(H1, H2) - vA >= 2 * a:
            cand.append(("DT", flat(vA)))
        if max(H0, H1, H2) - min(H0, H1, H2) <= 0.75 * a and min(H0, H1, H2) - min(vA, vB) >= 2 * a:
            cand.append(("TT", flat(min(vA, vB))))
        if H1 > max(H0, H2) + 0.5 * a and abs(H0 - H2) <= 1.5 * a and min(H0, H2) - max(vA, vB) >= a:
            pa, pb = h0 + int(np.argmin(lo[h0:h1 + 1])), h1 + int(np.argmin(lo[h1:h2 + 1]))
            if pb > pa:
                cand.append(("HS", line(pa, vB, pb, vA)))
        if h2 - h1 <= 60 and l2 - l1 <= 60:
            if abs(H1 - H2) <= 0.5 * a and abs(L1 - L2) <= 0.5 * a and min(H1, H2) - max(L1, L2) >= 2 * a:
                cand.append(("RECT", flat(min(L1, L2))))
            if H2 < H1 - 0.5 * a and abs(L1 - L2) <= 0.5 * a and H2 - max(L1, L2) >= a:
                cand.append(("DTRI", flat(min(L1, L2))))
            if H2 < H1 - 0.3 * a and L2 > L1 + 0.3 * a and H2 - L2 >= a:
                cand.append(("STRI", line(l1, L1, l2, L2)))
            if H2 > H1 + 0.3 * a and L2 > L1 + 0.3 * a and (L2 - L1) / (l2 - l1) > (H2 - H1) / (h2 - h1):
                cand.append(("WEDGE", line(l1, L1, l2, L2)))
        if h1 < l2 < h2 and l2 - h1 <= 15:
            pole = hi[h1] - L2
            if pole >= 4 * a and 0.2 <= (H2 - L2) / pole <= 0.6:
                cand.append(("FLAG", flat(L2)))
        for name, ln in cand:
            key = (name, h2)
            if key in fired:
                continue
            hit = np.flatnonzero((c[ks] < ln) & (c[ks - 1] >= ln))
            if len(hit):
                k = int(ks[hit[0]])
                fired.add(key)
                out[name].append((k, H2, ln[hit[0]] + 0.5 * A[k]))
        sw = np.arange(e, min(nxt, h2 + 50))
        if len(sw) and ("SFP", h2) not in fired:
            over = np.flatnonzero(hi[sw] > H2)
            if len(over):
                fired.add(("SFP", h2))
                k = int(sw[over[0]])
                if c[k] < H2:
                    out["SFP"].append((k, hi[k], H2 + 0.5 * A[k]))
    return {p: sorted(v) for p, v in out.items()}


def part_b(tf):
    x = Ctx(R.R28.Mkt("GOLD"), tf)
    rows = []
    for d in (-1, 1):
        for name, sig in patterns(x, d).items():
            for w in ("W0", "W1"):
                s = [z for z in sig if w == "W0" or x.down[z[0]] == d]
                for ex in ("I1", "I2"):
                    rows += run(x, [(k, a if ex == "I1" else b) for k, a, b in s], d, "V",
                                ("B", tf, f"{name} {SIDE[d]}", w, ex))
    return rows


def job(a):
    return part_a() if a == "A" else part_b(a)


def rand_job(a):
    """Random bars within +-60 days, same side, stop size and exit rule."""
    tf, rule, trades, draws, seed = a
    x = Ctx(R.R28.Mkt("GOLD"), tf)
    rng = np.random.default_rng(seed)
    lo = np.searchsorted(x.t, x.t - np.timedelta64(60, "D"))
    hi = np.searchsorted(x.t, x.t + np.timedelta64(60, "D"), "right") - 1
    res = np.full((draws, len(trades)), np.nan)
    for i, (k, d, ratio) in enumerate(trades):
        a0, b0 = max(int(lo[k]), WARM), min(int(hi[k]), x.nb - 2)
        for r in range(draws):
            k2 = int(rng.integers(a0, b0 + 1))
            z = trade(x, k2, d, x.view[d][2][k2] + (ratio - 0.5) * x.A[k2], rule, 1.0)
            if z:
                res[r, i] = z[0]
    return res


def examples():
    x = Ctx(R.R28.Mkt("GOLD"), "1h")
    s = ["Recent GOLD 1-hour pattern signals (New York time, bar start; entry = next bar's open)", ""]
    for d in (-1, 1):
        for name, sig in patterns(x, d).items():
            s.append(f"{PATS[name]} {SIDE[d]}: {len(sig)} signals since 2016")
            for k, a, b in sig[-3:]:
                z = trade(x, k, d, a, "V", 1.0)
                s.append(f"   {pd.Timestamp(x.t[k]):%Y-%m-%d %H:%M} close {x.B['C'][k]:.2f} wrong if close beyond {-d * a:.2f}"
                         + (f" -> out {pd.Timestamp(x.m.t[z[1]]):%m-%d %H:%M} {z[0]:+.2f}R" if z else " (skipped)"))
    (OUT / "examples.txt").write_text("\n".join(s), encoding="utf-8")
    print("\n".join(s))


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        df = pd.read_pickle(f)
    else:
        with Pool(4) as p:
            rows = [r for part in p.map(job, ["A", "15m", "1h", "4h"], chunksize=1) for r in part]
        df = pd.DataFrame(rows, columns=["part", "tf", "name", "flt", "exit", "t", "k", "d", "R1", "R15", "ratio", "tin", "tout"])
        df.to_pickle(f)
    allt = df
    df = df.assign(per=df.t.map(R.per_of))
    df = df[df.per.notna()].reset_index(drop=True)
    usd = lambda S: "  ".join(f"{p[:1]} ${S[S.per == p].R1.mean() * 10:+6.2f}" for p in R.PER) + f"  win {100 * (S.R1 > 0).mean():.0f}%  n {len(S)}"  # noqa: E731,E501
    say("Round 108: GOLD - night sells, invalidation exits, patterns. Today's XM costs. $ = $10 risk a trade ($500 at 2%)")
    say("B = 2017-22, C = 2023-24, E = 2025-26 (to 27 Nov)")
    say()
    S = df[df.part == "A"]
    say("=================== A: sell at each New York hour, close the next day (no filter) | with the daily downtrend")
    for h in HOURS[17:] + HOURS[:17]:
        n = f"{h:02d}:00"
        z = S[(S["name"] == n) & (S.exit == "T")]
        say(f"  {n}  {usd(z[z.flt == 'F0'])} | {usd(z[z.flt == 'F1'])}")
    say()
    for col, nm in (("flt", {"F0": "no filter", "F1": "daily downtrend", "F2": "down last 24 h", "F3": "both"}),
                    ("exit", {"T": "next day", "V": "invalidated", "TV": "either"})):
        for v, t in nm.items():
            say(f"  A {t:18} {usd(S[S[col] == v])}")
    say()
    S = df[df.part == "B"]
    say("=================== B: patterns (bar sizes, filters, exits pooled)")
    for p, t in PATS.items():
        for sd in ("SELL", "BUY"):
            say(f"  {t:22} {sd:4} {usd(S[S['name'] == f'{p} {sd}'])}")
    for col, nm in (("tf", ("15m", "1h", "4h")), ("flt", ("W0", "W1")), ("exit", ("I1", "I2"))):
        for v in nm:
            say(f"  B {v:4} {usd(S[S[col] == v])}")
    say()
    surv = []
    keys = ["part", "tf", "name", "flt", "exit"]
    pos = {"A": [0, 0, 0], "B": [0, 0, 0]}
    best = []
    for key, g in df.groupby(keys):
        r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
        r15 = {p: g[g.per == p].R15.mean() for p in R.PER}
        pos[key[0]][0] += 1
        pos[key[0]][1] += all(r[p][1] > 0 for p in R.PER)
        pos[key[0]][2] += bool(r["BUILD"][2] >= 2)
        ok = (r["BUILD"][0] >= 100 and r["BUILD"][1] > 0 and r["BUILD"][2] >= 2 and r["CHECK"][1] > 0 and r["EXAM"][1] > 0
              and all(r15[p] > 0 for p in R.PER))
        txt = f"{' '.join(key):28} " + " | ".join(
            f"{p[:1]} n {r[p][0]:4d} win {r[p][3]:3.0f}% ${r[p][1] * 10:+5.2f} t{r[p][2]:+4.1f}" for p in R.PER)
        if r["BUILD"][0] >= 60:
            best.append((r["BUILD"][2], txt))
        if ok:
            surv.append((key, g, txt))
    for a, v in pos.items():
        say(f"Part {a}: {v[0]} tries with trades, positive in all three periods {v[1]}, BUILD t >= 2: {v[2]}")
    say("Best 12 by BUILD t (n >= 60):")
    for _, t in sorted(best, key=lambda z: -z[0] if np.isfinite(z[0]) else 99)[:12]:
        say("  " + t)
    say()
    say(f"=================== gate passes: {len(surv)}; random control (same side, stop size and exit rule)")
    base = None
    for i, (key, g, txt) in enumerate(surv):
        rule = key[4] if key[0] == "A" else "V"
        tr = list(zip(g.k, g.d, g.ratio))
        with Pool(4) as p:
            res = np.concatenate(p.map(rand_job, [(key[1], rule, tr, 50, 1080 + 10 * i + s) for s in range(4)]))
        beats = []
        for ps in (("BUILD",), ("CHECK", "EXAM")):
            msk = g.per.isin(ps).to_numpy()
            beats.append((g.R1.to_numpy()[msk].mean() > np.nanmean(res[:, msk], axis=1)).mean() * 100)
        say("  " + txt)
        say(f"     beats random {beats[0]:.0f}% (B) / {beats[1]:.0f}% (C+E) -> {'PASS' if min(beats) >= 90 else 'fail'}")
        if min(beats) >= 90:
            base = K.frame(Z.goldbot()) if base is None else base
            kw, rs, adds = Z.adds_money(base, list(zip(["GOLD"] * len(g), g.t, g.d, g.R1, g.tin, g.tout)))
            say("     gold bot alone " + " | ".join(f"${kw[p][0]:+.1f}" for p in R.PER) + "  together "
                + " | ".join(f"${v:+.1f}" for v in rs) + f" a week at $33 -> {'ADDS MONEY' if adds else 'no'}")
    say()
    say("=================== C: the peer - sell gold every evening, close the next day ($10 risk a trade, no filter)")
    P = allt[(allt.part == "A") & (allt.exit == "T") & (allt.flt == "F0")]
    for n in ("20:00", "22:00", "08:00", "10:00"):
        g = P[P["name"] == n]
        yr = g.groupby(pd.DatetimeIndex(g.t).year).R1.sum() * 10
        say(f"  {n} NY by year: " + "  ".join(f"{y} ${v:+.0f}" for y, v in yr.items()))
        mo = g.groupby(pd.DatetimeIndex(g.t).to_period("M")).R1.sum() * 10
        q = mo.rolling(3).sum().dropna()
        rec = g[g.t >= np.datetime64("2026-09-01")]
        say(f"        Sep-Nov 2026: {len(rec)} sells, win {100 * (rec.R1 > 0).mean():.0f}%, ${rec.R1.sum() * 10:+.0f}; "
            f"months up {100 * (mo > 0).mean():.0f}%; Sep-Nov 2026 beats {100 * (q < q.iloc[-1]).mean():.0f}% of all 3-month windows")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    examples() if "examples" in sys.argv else main()
