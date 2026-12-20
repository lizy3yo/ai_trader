"""Round 27: engine audit - re-run research rounds (or the scalping search) under different cost settings.

Report: results/ROUND27_AUDIT.md. Nothing in results/roundN is overwritten; output goes to results/round27/<mode>/.
    python tools/round27.py rounds <mode> round22 round23 ...
    python tools/round27.py scalp  <mode> 5,15        (or 60,240)   GOLD / BTCUSD / ETHUSD only
modes:
    net    = the research engine as it is (each year's recorded XM spread, floored at today's spread; swaps fixed in
             round 27: scaled by price, rollovers on the right days)
    today  = each year's spreads scaled down to today's level (today's median spread / price), keeping the within-year
             shape (rollover and news spikes); never raises a spread. Swaps as in net.
    noswap = net without swaps
    gross  = no spread, no swaps
"""
from __future__ import annotations

import importlib
import multiprocessing as mp
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
MODE = os.environ.get("R27_MODE", "net")


def rescale(sp, c, t):
    """Scale each calendar year's spreads to today's spread / price, keeping the shape inside the year."""
    t = pd.DatetimeIndex(t)
    sp, c = np.asarray(sp, float), np.asarray(c, float)
    m = np.asarray(t >= t[-1] - pd.Timedelta(days=365)) & (sp > 0)
    k = np.median(sp[m] / c[m])
    ky = pd.Series(sp / c)[sp > 0].groupby(np.asarray(t.year)[sp > 0]).median()
    fac = np.minimum(1.0, k / ky).reindex(t.year).fillna(1.0).to_numpy()
    return sp * fac


def apply(mode):
    import intraday_r6 as R6
    import round7 as R7
    import round9 as R9
    import round20 as R20
    if getattr(R7, "_r27_mode", None) == mode:
        return
    R7._r27_mode = mode
    if mode in ("gross", "noswap"):
        R7.swap_cost = lambda *a, **k: 0.0
    if mode in ("today", "gross"):
        o_min, o_h1, o_h4 = R6.load_min, R9.load_h1, R20.load_h4
        f = (lambda sp, c, t: np.zeros_like(np.asarray(sp, float))) if mode == "gross" else rescale

        def lm(sym):
            M = o_min(sym)
            M["sp"] = f(M["sp"], M["c"], M["t"])
            return M

        def l1(sym):
            d = o_h1(sym)
            d["sp"] = f(d.sp, d.close, d.index)
            return d

        def l4(sym):
            d = o_h4(sym)
            d["sp"] = f(d.sp, d.close, d.time)
            return d
        R6.load_min, R9.load_h1, R20.load_h4 = lm, l1, l4


class PoolR27:
    """multiprocessing.Pool whose workers carry the same cost patches (Windows spawns fresh interpreters)."""

    def __init__(self, n):
        self.p = mp.Pool(n, initializer=apply, initargs=(MODE,))

    def __enter__(self):
        return self.p.__enter__()

    def __exit__(self, *a):
        return self.p.__exit__(*a)


def scalp(mode, tfs):
    os.environ["SCALP_OUT"] = str(ROOT / f"results/round27/{mode}/scalp_{tfs.replace(',', '_')}")
    os.environ["SCALP_TFS"] = tfs
    import tools.scalp_search as S
    import tools.scalp_search3 as S3
    orig = S.load

    def load(sym, tf=5):
        M = orig(sym, tf)
        if mode == "today":
            t = pd.DatetimeIndex(M["t"])
            new = rescale(M["sp"], M["c"], t)
            fac = pd.Series(np.where(M["sp"] > 0, new / np.where(M["sp"] > 0, M["sp"], 1), 1.0)).groupby(
                np.asarray(t.year)).median()
            M["sp"] = new
            M["sp_bar"] = M["sp_bar"] * fac.reindex(pd.DatetimeIndex(M["t5"]).year).fillna(1.0).to_numpy()
        elif mode == "gross":
            M["sp"] = np.zeros_like(M["sp"])
            M["sp_bar"] = np.zeros_like(M["sp_bar"])
        return M
    S.load = load
    for argv in (["x", "trades", "GOLD", "BTCUSD", "ETHUSD"], ["x", "score"]):
        sys.argv = argv
        S3.main()


if __name__ == "__main__":
    kind, MODE = sys.argv[1], sys.argv[2]
    os.environ["R27_MODE"] = MODE
    if kind == "scalp":
        scalp(MODE, sys.argv[3])
    else:
        apply(MODE)
        for rnd in sys.argv[3:]:
            m = importlib.import_module(rnd)
            if hasattr(m, "Pool"):
                m.Pool = PoolR27
            m.OUT = ROOT / f"results/round27/{MODE}/{rnd}"
            print(f"===== {rnd} [{MODE}]", flush=True)
            m.main()
else:
    apply(MODE)
