"""Best and worst months of the user's own setup (15m 20/50 cross, 4h 20/50 + structure, ride), $33 a trade, booked in the month a trade closes."""
import sys
from multiprocessing import Pool
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round119 as U
K = ("15m", U.ENT.index((20, 50)), "E1", "LS", "RIDE")
if __name__ == "__main__":
    with Pool(3) as p: p.map(U.task, ["GOLD", "BTCUSD", "ETHUSD"], chunksize=1)
    out = []
    for nm, ss in (("GOLD", ["GOLD"]), ("CRYPTO", ["BTCUSD", "ETHUSD"])):
        t = pd.concat([U.trades(s, [K]) for s in ss])
        m = (t.R * 33).groupby(pd.DatetimeIndex(t.tout).to_period("M")).sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0)
        out.append(f"{nm}: total {m.sum():,.0f} | best " + ", ".join(f"{k} {v:+,.0f}" for k, v in m.nlargest(5).items()) + " | worst " + ", ".join(f"{k} {v:+,.0f}" for k, v in m.nsmallest(3).items())
                   + f" | since 2023 best " + ", ".join(f"{k} {v:+,.0f}" for k, v in m["2023":].nlargest(2).items()) + f" | middle month {m.median():+.0f} | up {(m > 0).sum()} of {len(m)}, zero {(m == 0).sum()}")
    print("\n".join(out)); Path(__file__).with_name("months.txt").write_text("\n".join(out), encoding="utf-8")
    for s in ("GOLD", "BTCUSD", "ETHUSD"): (U.OUT / f"{s}.npz").unlink()
