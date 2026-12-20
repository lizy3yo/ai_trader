"""Round 101 follow-up: do the 4 crypto structure finalists add money on top of the crypto Keltner bots?
Same test as tools/round99b.py.   python tools/round101b.py -> results/round101/overlap.txt"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99b as K  # noqa: E402

R = K.R
FINAL = [("1h", "S1", "C5", "2R"), ("4h", "S1", "C1", "RIDE"), ("4h", "S2", "C1", "3R"), ("4h", "S2", "C1", "RIDE")]
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def kelt(sym):
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, "4h")
    return [(sym, *r[:3], m.t[r[3]], m.t[r[4]]) for r in K.keltner(m, B)]


def main():
    with Pool(2) as p:
        Kt = K.frame([r for part in p.map(kelt, K.COINS) for r in part])
    df = pd.read_pickle(R.ROOT / "results/round101/trades.pkl")
    kw = {p: K.curve(Kt, p) for p in R.PER}
    say("Round 101 follow-up: crypto structure finalists vs the live crypto Keltner rule ($33 a trade at the stop)")
    say("KELTNER alone  " + " | ".join(f"{p[:1]} ${kw[p][0]:+6.1f}/wk drop ${kw[p][1]:+6.0f}" for p in R.PER))
    say()
    for tf, e, c, x in FINAL:
        g = df[(df.sym.isin(K.COINS)) & (df.tf == tf) & (df.entry == e) & (df.conf == c) & (df.exit == x)]
        F = K.frame(list(zip(g.sym, g.t, g.d, g.R1, g.tin, g.tout)))
        say(f"== {tf} {e} {c} {x}")
        mk, mf = K.monthly(Kt), K.monthly(F)
        idx = mk.index.union(mf.index)
        mk, mf = mk.reindex(idx, fill_value=0), mf.reindex(idx, fill_value=0)
        cors = [np.corrcoef(mk[(idx >= pd.Period(a[:7], "M")) & (idx < pd.Period(b[:7], "M"))],
                            mf[(idx >= pd.Period(a[:7], "M")) & (idx < pd.Period(b[:7], "M"))])[0, 1]
                for a, b in R.PER.values()]
        ov = K.overlap_mask(F, Kt)
        lng = (F.d > 0).to_numpy()
        say(f"   monthly corr with Keltner B / C / E {cors[0]:+.2f} / {cors[1]:+.2f} / {cors[2]:+.2f}; "
            f"long trades alongside a Keltner trade {100 * ov[lng].mean():.0f}%; shorts {100 * (~lng).mean():.0f}% of trades")
        adds = True
        for p in R.PER:
            sel = (F.per == p).to_numpy()
            fw, cw = K.curve(F, p), K.curve(pd.concat([Kt, F]), p)
            eq = cw[0] * (kw[p][1] / cw[1]) if cw[1] < 0 else np.nan
            adds &= bool(eq > kw[p][0])
            new = F.R[sel & ~ov]
            say(f"   {p:5} alone ${fw[0]:+6.1f}/wk drop ${fw[1]:+6.0f} | not-overlapping {len(new):4d} trades "
                f"{new.mean():+.3f}R (${new.mean() * R.DOL:+.2f}) | together ${cw[0]:+6.1f}/wk drop ${cw[1]:+6.0f} -> at "
                f"Keltner's drop ${eq:+6.1f}/wk vs ${kw[p][0]:+6.1f} {'MORE' if eq > kw[p][0] else 'less'}")
        say(f"   -> {'ADDS MONEY in all 3 periods' if adds else 'does NOT add money in all 3 periods'}")
        say()
    (R.ROOT / "results/round101/overlap.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
