"""Round 138: how fast the Breakout team passes a 1 Step $10K at more risk. python results/round138/speed.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round138 as X
MULT = (.5, 1, 1.5, 2, 3)
X.COL = [(k, m * v) for m in MULT for k, v in (("g", .0075), ("c", .002), ("b", .003))]


def job(slip):
    X.init(10, slip); S = [s for s in X.R.START if s + 730 <= X.ND]; L = []
    for n, m in enumerate(MULT):
        c = (3 * n, 3 * n + 1, 3 * n + 2); r = [X.exam(s, c, "1 Step", s + 730) for s in S]; t = np.array([(e - s) / 30.44 for s, (w, e) in zip(S, r) if w == "pass"]); q = lambda k: 100 * np.mean([w == k for w, _ in r])
        by = lambda k: 100 * (t <= k).sum() / len(S); b = X.A["cum"][list(c)].sum(0)[-1] * 1e4 / 119
        L.append(f"{'WORSE FILLS ' if slip else ''}{m:g}x (gold ${75 * m:g}, crypto ${20 * m:g}, index ${30 * m:g}): passed {q('pass'):.0f}%, failed {q('fail'):.0f}%, middle {np.median(t) if len(t) else 0:.1f} months, fastest {t.min() if len(t) else 0:.1f}, slowest {t.max() if len(t) else 0:.1f}; passed within 1 / 2 / 3 / 6 / 12 months {by(1):.0f} / {by(2):.0f} / {by(3):.0f} / {by(6):.0f} / {by(12):.0f}%; whole history ${b:.0f} a month")
    return L


if __name__ == "__main__":
    with Pool(2) as p: o = "\n".join(sum(p.map(job, (0.0, .15)), []))
    print(o); Path(__file__).with_suffix(".txt").write_text(o, encoding="utf-8")
