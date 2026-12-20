"""Round 36: small stop, big target at last week's / last month's high and low (round 28 engine and gates).

Plan (written before any result): results/ROUND36_PLAN.md
    python tools/round36.py run          (R27_MODE / R28_SPX / R28_RAND as round 28)
    python tools/round36.py report       -> results/round36/results.txt
"""
from __future__ import annotations

import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round28 as R28  # noqa: E402


def levels(m, kind):
    D = m.D.astype("datetime64[D]")
    if kind == "W":
        key = (D.astype(np.int64) + 3) // 7                       # Monday-based weeks
    else:
        key = D.astype("datetime64[M]").astype(np.int64)
    s = pd.DataFrame({"k": key, "h": m.DH, "l": m.DL})
    g = s.groupby("k").agg(h=("h", "max"), l=("l", "min"))
    prev_h = g["h"].shift(1).reindex(key).to_numpy()
    prev_l = g["l"].shift(1).reindex(key).to_numpy()
    return prev_h, prev_l


def gen_L(m, kind):
    PH, PL = levels(m, kind)
    for k in range(len(m.cut)):
        a, H, L = m.atr[k], PH[k], PL[k]
        if not (np.isfinite(a) and np.isfinite(H) and np.isfinite(L)):
            continue
        r0, r1 = m.cut[k], m.ends[k]
        out = []
        if L < m.o[r0] < H:
            up = m.h[r0:r1] > H
            if up.any():
                j = r0 + int(np.argmax(up))
                out.append((j, j, 1, max(H, m.o[j]) + m.sp[j], H - 0.25 * a - m.sp[j], m.idx_at(m.t[j] + 28 * R28.DAY)))
            dn = m.l[r0:r1] < L
            if dn.any():
                j = r0 + int(np.argmax(dn))
                out.append((j, j, -1, min(L, m.o[j]), L + 0.25 * a + 2 * m.sp[j], m.idx_at(m.t[j] + 28 * R28.DAY)))
        yield from sorted(out)


R28.OUT = ROOT / "results/round36"
R28.GENS = {"W1": lambda m: gen_L(m, "W"), "M1": lambda m: gen_L(m, "M")}
R28.VARIANTS = ("W1", "M1")
R28.NAMES = {"W1": "last week's high/low, tight stop", "M1": "last month's high/low, tight stop"}


def task(sym):
    return R28.task(sym)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        t0 = time.time()
        with Pool(3) as p:
            for _ in p.imap_unordered(task, R28.MARKETS):
                pass
        print(f"[{R28.TAG}] all done in {time.time() - t0:.0f}s", flush=True)
    else:
        R28.report()
        p = R28.OUT / "results.txt"
        txt = p.read_text(encoding="utf-8")
        txt = txt.replace("Round 28: high reward-to-risk setups (plan: results/ROUND28_PLAN.md)",
                          "Round 36: small stop, big target at last week's / last month's high and low "
                          "(plan: results/ROUND36_PLAN.md; round 28 engine)")
        txt = txt.replace("(8 entries x 4 exits x 3 groups = 96)", "(2 entries x 4 exits x 3 groups = 24)")
        p.write_text(txt, encoding="utf-8")
