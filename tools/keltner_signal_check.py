"""Read-only check of the crypto Keltner demo bots: today's signal state and the trade size the bot would use.

Places NO orders. Uses the same strategy, config and sizing code as `python main.py live`.

  python tools/keltner_signal_check.py                      (ETH + BTC configs)
  python tools/keltner_signal_check.py config_eth_keltner.yaml
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bot import mt5_client as mc            # noqa: E402
from bot.config import load_config          # noqa: E402
from bot.risk import RiskManager            # noqa: E402
from bot.strategies import get_strategy     # noqa: E402


def check(path: str) -> None:
    cfg = load_config(str(ROOT / path))
    s = cfg.strategy
    strat = get_strategy(s.name)
    mc.ensure_symbol(cfg.symbol)
    import time
    for _ in range(6):                       # MT5 may first return stale cached history; wait for the sync
        bars = mc.closed_bars(cfg.symbol, s.timeframe, max(strat.warmup(s) * 3, 400))
        if (mc.server_now(cfg.symbol) - bars.index[-1]).total_seconds() <= 3 * 4 * 3600:
            break
        time.sleep(3)
    ind = strat.add_indicators(bars.rename(columns=str.lower), s)
    last = ind.iloc[-1]
    p = {**strat.DEFAULTS, **s.params}
    from bot.strategy import ema
    mid = ema(ind["close"], int(p["n"])).iloc[-1]
    upper = mid + float(p["k"]) * float(last["atr"])
    sig = strat.evaluate(ind, s)
    print(f"\n== {cfg.symbol} {s.timeframe}  (config {path}, magic {cfg.magic})")
    print(f"   last closed bar : {ind.index[-1]}  close {last['close']:.2f}")
    print(f"   middle EMA{p['n']}    : {mid:.2f}   upper band: {upper:.2f}   ATR{s.atr_period}: {last['atr']:.2f}")
    if sig.direction:
        econ = mc.economics(cfg.symbol)
        risk = RiskManager(cfg.risk, cfg.capital)
        eq = risk.bot_equity(0.0, mc.account_equity())
        sized = risk.size_position(eq, sig.sl_distance, econ)
        print(f"   SIGNAL NOW      : BUY at the next 4h open ({sig.reason}); stop {sig.sl_distance:.2f} below entry")
        print(f"   sizing          : {sized}")
    else:
        state = "above the middle line (a long would be held)" if last["close"] > mid else "below the middle line"
        print(f"   signal          : none ({sig.reason}); price is {state}")
    econ = mc.economics(cfg.symbol)
    per_lot = econ.money_per_price_unit_per_lot()
    min_risk = econ.volume_min * s.atr_sl_mult * float(last["atr"]) * per_lot
    want = cfg.capital.allocated * cfg.risk.base_risk_pct / 100
    verdict = "OK" if min_risk <= 1.5 * want else "TOO SMALL - the bot will skip trades"
    print(f"   min lot {econ.volume_min} risks ${min_risk:.2f} at the 3-ATR stop vs ${want:.2f} wanted (2% of ${cfg.capital.allocated:.0f}) -> {verdict}")
    print(f"   spread now      : {mc.spread_points(cfg.symbol):.0f} points (max {cfg.risk.max_spread_points:.0f})")


def main() -> None:
    paths = sys.argv[1:] or ["config_eth_keltner.yaml", "config_btc_keltner.yaml"]
    cfg0 = load_config(str(ROOT / paths[0]))
    mc.connect(cfg0.mt5)
    try:
        for p in paths:
            check(p)
    finally:
        mc.shutdown()


if __name__ == "__main__":
    main()
