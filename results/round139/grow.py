"""Round 139: Instant Premium $5K / $10K, its payouts buy a 2 Step GOAT $100K at list price ($521). 24 months. python results/round139/grow.py"""
import pickle, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import I, X, PICK, walk


def job(a):
    size, slip = a; X.init(size, slip); c = tuple(I.COL.index((k, v)) for k, v in zip("gcb", PICK[size])); LF = pickle.load(open(I.X.OUT / "lives.pkl", "rb"))[1][100, "2 Step", slip]
    S = [s for s in X.R.START if s + 730 <= I.ND]; fee = I.FEE["Premium"][I.SIZES.index(size)]; K, T = [], []
    for s in S:
        p, _ = walk(s, c); run, t = 0.0, None
        for m, v in p:
            run += v
            if run >= 521: t = s + round(m * 30.44) + 3; break
        T.append((t - s) / 30.44 if t else 99); K.append(sum(v for _, v in p) - fee + (sum(v for d, v in LF[t][2] if d < s + 730) - 521 if t and t in LF else 0))
    K, T = np.array(K), np.array(T); ok = T < 99
    return f"Premium ${size}K > 2 Step $100K{' WORSE FILLS' if slip else ''}: could buy it in {100 * ok.mean():.0f}% of starts, after {np.median(T[ok]):.1f} months; kept after 24 months average ${K.mean():,.0f}, middle ${np.median(K):,.0f}, worst 10% ${np.percentile(K, 10):,.0f}, lost money {100 * (K < 0).mean():.0f}%"


if __name__ == "__main__":
    with Pool(4) as p: t = "\n".join(p.map(job, [(s, sl) for s in (5, 10) for sl in (0.0, .15)], chunksize=1))
    print(t); Path(__file__).with_suffix(".txt").write_text(t, encoding="utf-8")
