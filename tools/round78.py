"""Round 78: is gold's "ribbon pullback, long, London / New York" (round 77's top list) a real family?

Plan (written before any result): results/ROUND78_PLAN.md
    python tools/round78.py     -> results/round78/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round77 as R77  # noqa: E402

R74, R29, R28 = R77.R74, R77.R29, R77.R28
OUT = ROOT / "results/round78"
G = ROOT / "results/round77"


def fam_stats(S, N, idx):
    out = {}
    for p, (a, b) in R77.PM.items():
        s = S[idx, a:b].astype(float)
        n = N[idx, a:b].sum(1)
        tot = s.sum(1)
        fam = s.mean(0)
        sd = fam.std(ddof=1)
        out[p] = {"pos": float((tot[n > 0] > 0).mean()) if (n > 0).any() else np.nan, "usd": float(tot.mean() * R77.DOLLARS / (b - a)),
                  "t": float(fam.mean() / (sd / np.sqrt(b - a))) if sd > 0 else 0.0, "n": float(n.mean())}
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    z = np.load(G / "grid_today.npz")
    S, N = z["S"], z["N"]
    keys = pickle.load(open(G / "keys_today.pkl", "rb"))
    tf = np.array([k[0] for k in keys])
    side = np.array([k[4] for k in keys])
    ctx = np.array([k[5] for k in keys])
    ses = np.array([k[6] for k in keys])
    base = np.isin(tf, (15, 30))
    fams = {
        "F: LONG, RIBBON/HTF, ACTIVE, 15/30m": base & (side == 1) & np.isin(ctx, ("RIBBON", "HTF")) & (ses == "ACTIVE"),
        "control: no filter (NONE)": base & (side == 1) & (ctx == "NONE") & (ses == "ACTIVE"),
        "control: all hours (ALL)": base & (side == 1) & np.isin(ctx, ("RIBBON", "HTF")) & (ses == "ALL"),
        "control: SHORT mirror": base & (side == -1) & np.isin(ctx, ("RIBBON", "HTF")) & (ses == "ACTIVE"),
    }
    L = ["Round 78: is gold's ribbon-pullback long family real? (plan: results/ROUND78_PLAN.md). From round 77's grid; today's XM costs; "
         "$ = R x $33.", ""]
    L.append("A. Families: share of versions positive / family $ a month / family t (2017-22 | 2023-24 | 2025-26):")
    st = {}
    for nm, msk in fams.items():
        idx = np.flatnonzero(msk)
        st[nm] = fam_stats(S, N, idx)
        L.append(f"   {nm:38s} ({len(idx)} versions): " + " | ".join(
            f"{st[nm][p]['pos']:.0%} pos, ${st[nm][p]['usd']:+.0f}/mo, t {st[nm][p]['t']:.2f}, {st[nm][p]['n']:.0f} tr" for p in R77.PM))
    fk = "F: LONG, RIBBON/HTF, ACTIVE, 15/30m"
    F = np.flatnonzero(fams[fk])
    L.append("   F by exit / filter / bar size ($ a month 2017-22 | 2023-24 | 2025-26):")
    for lab, arr_, vals in (("exit", np.array([k[7] for k in keys]), R77.EXITS), ("filter", ctx, ("RIBBON", "HTF")), ("bar", tf, (15, 30))):
        for v in vals:
            ii = F[arr_[F] == v]
            s_ = fam_stats(S, N, ii)
            L.append(f"      {lab} {v}: " + " | ".join(f"${s_[p]['usd']:+.0f} ({s_[p]['pos']:.0%} pos)" for p in R77.PM))

    # random timing on 20 sampled members
    rng = np.random.default_rng(78)
    elig = F[N[F, 0:72].sum(1) >= 30]
    pick = rng.choice(elig, size=min(20, len(elig)), replace=False)
    m = R29.Mkt("GOLD")
    R29._V.pop("GOLD", None)
    C = R77.contexts(m)
    Ps = {}
    beats = []
    L.append("")
    L.append("B. Random timing (2017-22) for 20 sampled members of F:")
    for i in pick:
        k = keys[i]
        if k[0] not in Ps:
            Ps[k[0]] = R77.prep_tf(m, k[0], C)
        P = Ps[k[0]]
        tr, _ = R77.version_trades(m, C, k, P)
        sigs = R77.signals(R77.lists_for(P, k[4]), k[4], k[1], k[2], k[3])
        smap = {P["last"][s_[0]] + 1: s_ for s_ in sigs}
        tr7 = []
        for (T, tj, d, R, tx, _, tm, j) in tr:
            kk, pl, w = smap[j]
            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
            stop = pl - d * 0.25 * P["a"][kk]
            if (px - stop) * d < 0.5 * P["a"][kk]:
                stop = px - d * 0.5 * P["a"][kk]
            tr7.append((T, tj, d, R, tx, (px - stop) * d / px, tm))
        RD = R74.rand_copies(m, tr7, rng)
        T_ = np.array([np.datetime64(x[0], "ns") for x in tr7], "datetime64[ns]")
        R_ = np.array([x[3] for x in tr7])
        bm = (T_ >= np.datetime64(R77.PER["BUILD"][0])) & (T_ < np.datetime64(R77.PER["BUILD"][1]))
        draws = np.array([np.nanmean(RD[np.arange(len(RD)), rng.integers(0, R74.NR, len(RD))]) for _ in range(200)])
        beat = float((draws < R_[bm].mean()).mean())
        beats.append(beat)
        L.append(f"   {R77.name(k):78s}: real {R_[bm].mean():+.3f}R vs random {np.nanmean(draws):+.3f}R -> beat {beat:.0%}")
    mb = float(np.median(beats))
    L.append(f"   median beat {mb:.0%}")

    f = st[fk]
    c1 = all(f[p]["usd"] > 0 for p in R77.PM) and f["BUILD"]["t"] >= 2.0 and f["CHECK"]["t"] >= 1.0
    c2 = f["CHECK"]["pos"] > 0.5 and f["EXAM"]["pos"] > 0.5
    c3 = all(f[p]["pos"] > st["control: no filter (NONE)"][p]["pos"] for p in ("CHECK", "EXAM"))
    c4 = mb >= 0.90
    L.append("")
    L.append(f"C. Verdict: 1 (family $ > 0 all periods, t >= 2 / >= 1) {'yes' if c1 else 'NO'}; 2 (> half positive 2023-24 and 2025-26) "
             f"{'yes' if c2 else 'NO'}; 3 (filter beats no filter) {'yes' if c3 else 'NO'}; 4 (random timing >= 90%) {'yes' if c4 else 'NO'} "
             f"-> {'REAL FAMILY' if (c1 and c2 and c3 and c4) else 'not a real family'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
