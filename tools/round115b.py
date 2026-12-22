"""Round 115 stricter checks on the settings that passed A and B. Plan: results/ROUND115_PLAN.md (added section)."""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round115 as F  # noqa: E402
R = F.R
CANDS = [("GOLD", "1h", s) for s in ("T0 edge S1 2R", "T0 edge S2 TR", "T0 mid S1 2R", "T0 mid S2 TR", "T1 edge S1 2R", "T1 mid S1 2R", "T2 edge S1 2R", "T2 edge S1 TR",
                                     "T2 edge S2 TR", "T2 mid S1 2R")] + [("GOLD", "4h", s) for s in ("T0 edge S1 TR", "T0 mid S1 2R", "T1 mid S1 2R", "T2 edge S1 2R", "T2 mid S1 2R")] \
    + [("CRYPTO", "1h", "T0 edge S2 2R")]
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def trade(m, B, k, d, level, s1, stop, ex, live=10, thru=0.0, minstop=0.3, tgt=2.0, ratio=None):
    cut, nb, a = B["cut"], B["nb"], B["atr"][k]
    lo, hi = int(cut[k + 1]), int(cut[min(k + 1 + live, nb - 1)])
    if hi <= lo:
        return None
    lv = level - d * thru * a
    hit = (m.l[lo:hi] + m.sp[lo:hi] <= lv) if d > 0 else (m.h[lo:hi] >= lv)
    if not hit.any():
        return None
    j = lo + int(np.argmax(hit))
    px = (min(level, m.o[j] + m.sp[j]) if d > 0 else max(level, m.o[j])) if thru == 0 else ((min(level, m.o[j] + m.sp[j])) if d > 0 else max(level, m.o[j]))
    if ratio is not None:
        st = px - d * ratio * a
    elif stop == "S1":
        st = s1 if d * (px - s1) >= minstop * a else px - d * minstop * a
    else:
        st = px - d * 3 * a
    if ex == "TR":
        bk = int(np.searchsorted(cut, j, "right")) - 1
        eb = min(int((B["xup"] if d > 0 else B["xdn"])[bk]) + 1, nb)
        eod = eb >= nb
        end, tg = (m.n - 1 if eod else int(cut[eb])), None
    else:
        end, tg, eod = m.n - 1, tgt, True
    r, x = F.sim(m, j, px, d, st, end, tg, 1.0, eod)
    return r, j, x, abs(px - st) / a


def run(m, B, sig, flt, size, ent, stop, ex, **kw):
    cand = []
    for k, d, edge, mid, s1, gs in sig:
        if gs < size or (flt != "T0" and B["dir"][flt][k] != d):
            continue
        lvl = edge if ent == "edge" else mid
        r = trade(m, B, k, d, lvl, s1, stop, ex, **kw)
        if r is not None:
            cand.append((r[1], k, d, lvl, r))
    rows, busy = [], -1
    for j, k, d, lvl, r in sorted(cand, key=lambda z: (z[0], z[1])):          # in the order they fill
        if j <= busy:
            continue
        busy = r[2]
        rows.append((k, d, r[0], m.t[r[1]], m.t[r[2]], r[3], d * (B["C"][k] - lvl) / B["atr"][k]))
    return pd.DataFrame(rows, columns=["k", "d", "R", "tin", "tout", "ratio", "off"])


def job(a):
    sym, tf, s = a
    flt, ent, stop, ex = s.split()
    m = F.A.R.R28.Mkt(sym)
    B = F.bars(m, tf)
    sig = F.signals(B)
    out = {}
    base = run(m, B, sig, flt, 0.0, ent, stop, ex)
    out["base"] = base
    for th in (0.02, 0.05):
        out[f"thru {th}"] = run(m, B, sig, flt, 0.0, ent, stop, ex, thru=th)
    for lv in (5, 20):
        out[f"live {lv}"] = run(m, B, sig, flt, 0.0, ent, stop, ex, live=lv)
    if stop == "S1":
        for ms in (0.2, 0.5):
            out[f"minstop {ms}"] = run(m, B, sig, flt, 0.0, ent, stop, ex, minstop=ms)
    if ex == "2R":
        for tg in (1.5, 3.0):
            out[f"target {tg}R"] = run(m, B, sig, flt, 0.0, ent, stop, ex, tgt=tg)
    # C: random limit orders, same offset / stop distance / exit
    rng = np.random.default_rng(1151)
    okb = {d: np.flatnonzero(((B["dir"][flt] == d) if flt != "T0" else np.ones(B["nb"], bool)) & (np.arange(B["nb"]) >= F.WARM) & np.isfinite(B["atr"])
                             & (np.arange(B["nb"]) < B["nb"] - 12)) for d in (1, -1)}
    rr = []
    for run_ in range(20):
        for t in base.itertuples():
            for _ in range(8):
                k = int(rng.choice(okb[t.d]))
                lvl = B["C"][k] - t.d * t.off * B["atr"][k]
                r = trade(m, B, k, t.d, lvl, None, stop, ex, ratio=t.ratio)
                if r is not None:
                    rr.append((run_, R.per_of(t.tin), r[0]))       # one random twin per real trade (twins may overlap: no selection by outcome)
                    break
    out["rand"] = pd.DataFrame(rr, columns=["run", "per", "R"])
    return (sym, tf, s), out


def main():
    jobs = [(s, tf, c) for grp, tf, c in CANDS for s in R.GROUPS[grp]]
    with Pool(6) as p:
        res = p.map(job, jobs, chunksize=1)
    pd.to_pickle(res, F.OUT / "robust.pkl")
    say("Round 115 stricter checks. $ a $33 trade 2017-22 / 2023-24 / 2025-26")
    for grp, tf, c in CANDS:
        parts = [o for (sym, t, s), o in res if t == tf and s == c and sym in R.GROUPS[grp]]
        cat = lambda key: pd.concat([o[key] for o in parts if key in o]) if any(key in o for o in parts) else None  # noqa: E731
        b = cat("base")
        b["per"] = b.tin.map(R.per_of)
        av = [b[b.per == p].R.mean() for p in R.PER]
        rnd = cat("rand").groupby(["run", "per"]).R.mean().unstack()
        beat = [100 * (rnd[p] < av[i]).mean() for i, p in enumerate(R.PER)]
        say(f"=== {grp} {tf} {c}: $" + " / ".join(f"{v * R.DOL:+.2f}" for v in av) + f" (n {len(b)}) | C random limit orders $" + " / ".join(f"{rnd[p].mean() * R.DOL:+.2f}" for p in R.PER)
            + " -> beats " + " / ".join(f"{v:.0f}%" for v in beat) + (" PASS" if min(beat) >= 90 else " fail"))
        for key in [k for k in parts[0] if k not in ("base", "rand")]:
            x = cat(key)
            x["per"] = x.tin.map(R.per_of)
            v = [x[x.per == p].R.mean() for p in R.PER]
            say(f"     {key:12}: $" + " / ".join(f"{u * R.DOL:+.2f}" for u in v) + (" ok" if all(u > 0 for u in v) else " NOT ALL >0"))
        for d, nm in ((1, "buys"), (-1, "sells")):
            x = b[b.d == d]
            say(f"     {nm:12}: $" + " / ".join(f"{x[x.per == p].R.mean() * R.DOL:+.2f}" for p in R.PER) + f" (n {len(x)})")
        y = b[b.per.notna()].groupby(b.tin.dt.year).R.sum()
        say(f"     years up {int((y > 0).sum())} of {len(y)}: " + ", ".join(f"{i} {v * R.DOL:+,.0f}" for i, v in y.items()))
    (F.OUT / "robust.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
