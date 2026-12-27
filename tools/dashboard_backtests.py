"""Re-create the dashboard's backtest trade lists (data/backtests/<config>.csv).

Runs `main.py backtest` for each of the 7 strategy configs, unchanged except: no daily loss stop
(the dashboard re-scales every trade to a fixed 2% of the chosen capital, so the stop would
distort the per-trade results) and the trade journal written to data/backtests/.

    python tools/dashboard_backtests.py        (~10 minutes; the 1-minute index bots are slow)
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dashboard.registry import INCOME as STRATEGIES  # noqa: E402  (the other sets: tools/dashboard_set_backtests.py)

OUT = ROOT / "data" / "backtests"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="dash_bt_"))
    procs = []
    for s in STRATEGIES:
        raw = yaml.safe_load((ROOT / s["config"]).read_text(encoding="utf-8"))
        stem = Path(s["config"]).stem
        raw["risk"]["daily_loss_limit"] = 1_000_000.0
        raw["tracking"]["db_path"] = str(OUT / f"{stem}.db")
        raw["tracking"]["csv_path"] = str(OUT / f"{stem}.csv")
        cfg = tmp / f"{stem}.yaml"
        cfg.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
        log = open(tmp / f"{stem}.out", "w", encoding="utf-8")
        procs.append((s["name"], subprocess.Popen([sys.executable, "main.py", "backtest", "--config", str(cfg)],
                                                  cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)))
    for name, p in procs:
        p.wait()
        print(f"{name}: {'done' if p.returncode == 0 else f'FAILED (code {p.returncode})'}")
    print(f"Trade lists in {OUT}; logs in {tmp}")


if __name__ == "__main__":
    main()
