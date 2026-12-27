"""Round 142: the user's 20/50 on all gold data. Plan: results/ROUND142_PLAN.md
    python tools/round142.py m1|h1|d1   -> results/round142/<mode>.pkl (not for git)"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round140 as Z  # noqa: E402
import intraday_r6 as R6  # noqa: E402
import round27 as R27  # noqa: E402
U, ROOT = Z.U, Path(__file__).resolve().parents[1]
MODE = sys.argv[1]
FILE = {"m1": "data/m1/gold_m1.csv", "h1": "data/gold_h1.csv", "d1": "data/gold_d1.csv"}[MODE]
ROW = {"m1": 1, "h1": 60, "d1": 1440}[MODE]


def load(sym):
    """intraday_r6.load_min without the 2016-06 start, with round 27's spread rule (each year scaled down to today's level); rows are minutes, hours or days."""
    d = pd.read_csv(ROOT / FILE, parse_dates=["time"])
    if MODE == "h1":
        d = d[d.time >= "2013-05-10"]                                    # before that the file holds one candle a day
    econ = json.loads((ROOT / "data/gold_econ.json").read_text())
    if MODE == "d1":
        ny = d.time - pd.Timedelta(hours=7)
    else:
        ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d.assign(ny=ny).dropna(subset=["ny"]).sort_values("ny").drop_duplicates("ny").reset_index(drop=True)
    rec, c = d.spread.to_numpy(float) * float(econ["point"]), d.close.to_numpy(float)
    recent = (d.ny >= d.ny.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
    floor = np.median(rec[recent]) * c / np.median(c[recent])
    t = d.ny
    return {"sym": sym, "t": t.to_numpy(), "o": d.open.to_numpy(float), "h": d.high.to_numpy(float), "l": d.low.to_numpy(float), "c": c, "v": d.tick_volume.to_numpy(float),
            "sp": R27.rescale(np.maximum(rec, floor), c, t), "mins": (t.dt.hour * 60 + t.dt.minute).to_numpy(), "date": t.dt.normalize().to_numpy()}


R6.load_min = load
_bars = U.bars
U.bars = lambda m, mins, need: _bars(m, mins, max(1, need // ROW))
Z.R.PD = [np.datetime64("2001-01-01"), *Z.R.PD[1:]]
if MODE == "d1":
    U.CAP = np.timedelta64(1095, "D")
    U.TFS["1d"] = 1440

if __name__ == "__main__":
    keep = {}
    W0 = U.World

    class World(W0):
        def __init__(self, sym):
            super().__init__(sym)
            keep["W"] = self
    U.World = World
    _, res = Z.job(("GOLD", {"m1": ["10m", "15m", "20m", "30m", "1h"], "h1": ["1h"], "d1": ["1d"]}[MODE], 1.0))
    for tf, (t, _) in res.items():                                       # the F200 filter of round 140
        b, i, d = keep["W"].low(tf), t.i.to_numpy(), t.d.to_numpy()
        t["F200"] = d * (b["E"][50] - b["E"][200])[i] > 0
    pickle.dump(res, open(ROOT / f"results/round142/{MODE}.pkl", "wb"))
    print(MODE, {k: (len(v[0]), str(v[0].tin.min())[:10]) for k, v in res.items()})
