"""Round 127: how fast the exams pass, at the usable risk and at higher risk."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round127 as Q
R = Q.R
SET = [("1 Step", (.006, .0015)), ("1 Step", (.0075, .002)), ("1 Step", (.01, .003)), ("1 Step", (.015, .005)), ("2 Step", (.0075, .002)), ("2 Step", (.01, .003)), ("2 Step", (.015, .005))]


def one(d0):
    o = [(d0, k) + Q.exam(d0, c, Q.RULE[n]) for k, (n, c) in enumerate(SET)]; R.TR["c"].clear(); return o


if __name__ == "__main__":
    t = R.prep(0.0); L = [f"{len(t)} trades in 119 months = {len(t)/119:.1f} a month"]
    with Pool(4, R.init, (t,)) as p: w = sum(p.map(one, [s for s in R.START if s + 730 <= R.ND], chunksize=4), [])
    for k, (n, c) in enumerate(SET):
        q = [x for x in w if x[1] == k]; mo = np.array([(x[3] - x[0]) / 30.44 if x[2] == "pass" else 99 for x in q]); ok = mo[mo < 99]
        L.append(f"{n} gold ${c[0]*1e5:,.0f} crypto ${c[1]*1e5:,.0f} ({len(q)} starts): passed within 3 / 6 / 12 / 24 months {' / '.join(f'{100*(mo<=m).mean():.0f}' for m in (3, 6, 12, 24.1))}%, failed {100*np.mean([x[2][:4]=='fail' for x in q]):.0f}%, middle {np.median(ok):.1f}, fastest {ok.min():.1f}, slowest {ok.max():.1f} months")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
