"""The team's live loop against a pretend MT5 (no real terminal is touched): reconnect, demo-only, orders and exits.  python results/round131/live_check.py"""
import sys, time, types, tempfile, os
from collections import namedtuple
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import main as M  # noqa: E402
from bot import mt5_client as mc  # noqa: E402
from bot.config import load_config  # noqa: E402
P = namedtuple("P", "ticket symbol magic type volume price_open sl tp profit swap time")
N = types.SimpleNamespace


class Fake(types.ModuleType):
    ACCOUNT_TRADE_MODE_DEMO, ACCOUNT_TRADE_MODE_CONTEST, ACCOUNT_TRADE_MODE_REAL = 0, 1, 2
    POSITION_TYPE_BUY, POSITION_TYPE_SELL, ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1, 0, 1
    TRADE_ACTION_DEAL, TRADE_ACTION_SLTP, ORDER_TIME_GTC, ORDER_FILLING_IOC, ORDER_FILLING_FOK, ORDER_FILLING_RETURN = 1, 6, 0, 1, 0, 2
    TRADE_RETCODE_DONE, TRADE_RETCODE_DONE_PARTIAL, TRADE_RETCODE_INVALID_FILL = 10009, 10010, 10030
    DEAL_ENTRY_IN, DEAL_ENTRY_OUT, DEAL_ENTRY_INOUT, DEAL_ENTRY_OUT_BY = 0, 1, 2, 3
    TIMEFRAME_M1, TIMEFRAME_H1, TIMEFRAME_H4, TIMEFRAME_D1 = 1, 16385, 16388, 16408

    def setup(s, bars, i, e, sp):
        s.b, s.i, s.e, s.sp, s.up, s.mode, s.pos, s.sent, s.inits = bars, i, e, sp, True, 0, [], [], 0

    def initialize(s, **k): s.inits += 1; s.up = True; return True
    def shutdown(s): pass
    def last_error(s): return (-10004, "No IPC connection")
    def account_info(s): return N(login=0, trade_mode=s.mode, balance=1650.0, equity=1650.0, currency="USD", leverage=500) if s.up else None
    def symbol_info(s, x): return N(visible=True, trade_tick_size=s.e.tick_size, trade_tick_value=s.e.tick_value, volume_min=s.e.volume_min, volume_max=s.e.volume_max, volume_step=s.e.volume_step, point=s.e.point, digits=2, bid=s.px(), last=0) if s.up else None
    def px(s): return float(s.b.open.iloc[s.i])
    def symbol_info_tick(s, x): return N(bid=s.px(), ask=s.px() + s.sp, time=int(s.b.index[s.i].timestamp()) + 5) if s.up else None
    def order_calc_profit(s, t, x, l, a, b): return (b - a) / s.e.tick_size * s.e.tick_value * l
    def positions_get(s, symbol=None): return tuple(s.pos) if s.up else None
    def history_deals_get(s, *a, **k): return () if s.up else None

    def copy_rates_from_pos(s, x, tf, start, n):
        if not s.up: return None
        g = s.b.iloc[max(0, s.i - n):s.i]                                        # bar i is still forming
        return np.rec.fromarrays([g.index.as_unit("s").asi8, g.open, g.high, g.low, g.close, g.tick_volume], names="time,open,high,low,close,tick_volume")

    def order_send(s, r):
        s.sent.append(r)
        if "position" in r: s.pos = []
        else: s.pos = [P(7, r["symbol"], r["magic"], r["type"], r["volume"], r["price"], r["sl"], r["tp"], 0.0, 0.0, int(s.b.index[s.i].timestamp()) + 5)]
        return N(retcode=10009, order=7, price=r["price"], volume=r["volume"], comment="ok")


def main():
    from bot.backtest import load_csv_bars, load_econ
    os.chdir(ROOT)
    f = Fake("MetaTrader5"); sys.modules["MetaTrader5"] = f
    time.sleep = lambda s: None
    D = pd.read_pickle(ROOT / "results/round131/bot_check.pkl")
    tmp = tempfile.mkdtemp()
    for s, n in (("GOLD", "gold"), ("BTCUSD", "btc"), ("ETHUSD", "eth")):
        c = load_config(f"config_team_{n}.yaml"); c.tracking.db_path, c.tracking.csv_path = f"{tmp}/{n}.db", f"{tmp}/{n}.csv"
        b, t = load_csv_bars(c.backtest.data_csv), (D["C", s].iloc[-1] if n == "gold" else D["C", s].iloc[:-1].query("R > 0.5").iloc[-1])   # crypto: a winner, so the middle-line rule sold it
        i0, i1 = b.index.searchsorted(t.tin), b.index.searchsorted(t.tout.floor("h" if n == "gold" else "4h"))
        e = load_econ(c.symbol); f.setup(b, i0 - 1, e, 0.5 * c.risk.max_spread_points * e.point)
        real, steps = M._live_tick, iter(range(i0 - 1, i1 + 1))
        log = []

        def tick(*a):
            real(*a)
            k = next(steps, None)
            if k is None: raise KeyboardInterrupt
            if k == i0 - 1 and "drop" not in log:                                # lose the connection once before the signal
                log.append("drop"); f.up = False
            else: f.i = k
        M._live_tick = tick; mc.terminal_running = lambda: True
        M.cmd_live(c); M._live_tick = real
        o = [r for r in f.sent if "position" not in r]; x = [r for r in f.sent if "position" in r]
        d = o[0]["price"] - o[0]["sl"]; a = (o[0]["tp"] - o[0]["price"]) / c.strategy.atr_tp_mult
        print(f">>> {n}: connected {f.inits} times (1 start + 1 reconnect), buys {len(o)} at bar {t.tin}, stop {d / a:.2f} ATR, {o[0]['volume']:.2f} lots = ${d * o[0]['volume'] * e.money_per_price_unit_per_lot():.0f} risk, magic {o[0]['magic']}, rule exits {len(x)}\n")
    c = load_config("config_team_btc.yaml"); f.mode = 2; f.sent = []
    try: mc.connect(c.mt5); print(">>> real account: NOT refused - BAD")
    except mc.MT5Error as e: print(">>> real account refused:", e)
    f.mode = 0; mc.connect(c.mt5); f.mode = 2
    try: mc.require_demo(); print(">>> switch to real while running: NOT refused - BAD")
    except mc.MT5Error: print(">>> switch to a real account while running: refused before any trade")
    mc.terminal_running = lambda: False; k = f.inits
    print(">>> MT5 closed: reconnect returns", mc.reconnect(c.mt5), "- opened MT5:", f.inits != k)


main()
