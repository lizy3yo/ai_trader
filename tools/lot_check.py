"""STANDING TEST (user request 2026-11-19): can this account size actually take the trade?

The broker has a minimum lot (0.01 for FX / gold / BTC, 0.1 for US500). The smallest possible
position on a stop of D price units loses  D x (tick_value / tick_size) x volume_min  dollars.
bot/risk.py SKIPS a trade when that minimum loss is more than 1.5 x the intended risk
(account x risk%). So every market x timeframe x stop size has a minimum account below which
the bot cannot trade it at the chosen risk.

Universe (always tested): EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD,
BTCUSD, US500Cash. Volatility = median ATR(14) of the most recent 250 bars of each timeframe
(today's prices, today's contract specs from data/<market>_econ.json).

Outputs (results/LOT_CHECK.md):
  1 the live bot configs (their own market, timeframe, stop) at the chosen account and risk
  2 minimum account per market x timeframe x stop (1.5 / 2 / 3 x ATR) at the chosen risk
  3 trades / skipped grid for common account sizes

  python tools/lot_check.py                      # 2% risk, $500 account
  python tools/lot_check.py --risk 1 --account 2000
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
UNIVERSE = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "US500Cash"]
TFS = ["M5", "M15", "H1", "H4", "D1"]
STOPS = [1.5, 2.0, 3.0]
SIZES = [300, 500, 1000, 2500, 5000, 10000, 25000]
SKIP_MULT = 1.5          # bot/risk.py: min lot allowed up to 1.5 x the intended risk


def spec(m: str) -> dict:
    e = json.loads((ROOT / f"data/{m.lower()}_econ.json").read_text(encoding="utf-8"))
    return {"per_unit": e["tick_value"] / e["tick_size"], "vmin": e["volume_min"]}


def atr_now(m: str, tf: str) -> float | None:
    p = ROOT / f"data/{m.lower()}_{tf.lower()}.csv"
    if not p.exists():
        return None
    d = pd.read_csv(p).tail(264)
    pc = d.close.shift()
    tr = np.maximum(d.high - d.low, np.maximum((d.high - pc).abs(), (d.low - pc).abs()))
    a = tr.rolling(14).mean().dropna()
    return float(a.median()) if len(a) else None


def min_loss(m: str, tf: str, k: float) -> float | None:
    a = atr_now(m, tf)
    if a is None:
        return None
    s = spec(m)
    return k * a * s["per_unit"] * s["vmin"]


def need(loss: float, risk_pct: float) -> float:
    """Smallest account where the minimum lot is allowed (loss <= 1.5 x risk)."""
    return loss / (SKIP_MULT * risk_pct / 100)


def fmt(x: float) -> str:
    return f"${x:,.0f}" if x >= 10 else f"${x:,.2f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--risk", type=float, default=2.0, help="risk per trade, %%")
    ap.add_argument("--account", type=float, default=500.0, help="account size for section 1")
    a = ap.parse_args()
    R, ACC = a.risk, a.account
    allowed = ACC * R / 100 * SKIP_MULT
    L = [f"# Lot-size check: {R:g}% risk (updated by `tools/lot_check.py`)", "",
         f"A trade is **skipped** when the broker's smallest position would lose more than "
         f"{SKIP_MULT:g} x the intended risk. At {R:g}% of {fmt(ACC)} the intended risk is "
         f"{fmt(ACC * R / 100)}, so anything above {fmt(allowed)} is skipped.", ""]

    # 1 live bot configs
    L += ["## 1. Live bot configs", "", f"| Bot | Market | Smallest position risks about | At {R:g}% of {fmt(ACC)} | Account needed |",
          "|---|---|---|---|---|"]
    for f in sorted(ROOT.glob("config*.yaml")):
        c = yaml.safe_load(f.read_text(encoding="utf-8"))
        st = c.get("strategy", {})
        m, tf, k = c.get("symbol"), st.get("timeframe"), st.get("atr_sl_mult")
        if not (m and tf and k) or not (ROOT / f"data/{m.lower()}_econ.json").exists():
            continue
        loss = min_loss(m, tf, float(k))
        if loss is None:
            continue
        ok = "✅ Trades" if loss <= allowed else ("⚠️ Sometimes" if loss <= 1.5 * allowed else "❌ Skipped")
        L.append(f"| {f.name} ({st.get('name')}, {tf}) | {m} | {fmt(loss)} | {ok} | {fmt(need(loss, R))}+ |")

    # 2 minimum account per market x timeframe x stop
    L += ["", f"## 2. Minimum account to trade at {R:g}% risk", "",
          "Rows = market, columns = timeframe x stop size (ATR multiples).", "",
          "| Market | " + " | ".join(f"{tf} {k:g}xATR" for tf in TFS for k in STOPS) + " |",
          "|---|" + "---|" * (len(TFS) * len(STOPS))]
    grid = []
    for m in UNIVERSE:
        cells = []
        for tf in TFS:
            for k in STOPS:
                loss = min_loss(m, tf, k)
                cells.append("n/a" if loss is None else fmt(need(loss, R)))
                if loss is not None:
                    grid.append((m, tf, k, loss))
        L.append(f"| {m} | " + " | ".join(cells) + " |")

    # 3 trades / skipped by account size (2 x ATR stop, the user's usual)
    L += ["", f"## 3. Does it trade? ({R:g}% risk, stop = 2 x ATR)", "",
          "| Market | TF | Smallest position risks | " + " | ".join(fmt(s) for s in SIZES) + " |",
          "|---|---|---|" + "---|" * len(SIZES)]
    for m, tf, k, loss in grid:
        if k != 2.0:
            continue
        cells = ["✅" if loss <= s * R / 100 * SKIP_MULT else "❌" for s in SIZES]
        L.append(f"| {m} | {tf} | {fmt(loss)} | " + " | ".join(cells) + " |")
    L += ["", "Volatility = median ATR(14) of the latest 250 bars; specs from data/<market>_econ.json. "
          "Re-run after exporting new data: `python tools/lot_check.py --risk 2 --account 500`."]
    txt = "\n".join(L)
    (ROOT / "results/LOT_CHECK.md").write_text(txt, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
