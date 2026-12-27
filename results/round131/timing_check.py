"""On-time check of the team's live loop, second by second, against a pretend MT5 and a pretend clock (nothing real is touched).
python results/round131/timing_check.py"""
import datetime as dt, io, contextlib, re, sys, tempfile, time, os
import numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "results/round131")]
src = (ROOT / "results/round131/live_check.py").read_text(encoding="utf-8").rsplit("\nmain()", 1)[0]
exec(src.replace("__file__", repr(str(ROOT / "results/round131/live_check.py"))))
from bot.backtest import load_csv_bars, load_econ  # noqa: E402


class Clock(Fake):
    """Bars appear when their time comes; the clock moves only when the bot sleeps."""
    def sync(s): s.i = int(s.b.index.searchsorted(s.now, "right")) - 1; s.up = not any(a <= s.now < b for a, b in s.down) and not s.need
    def tick(s, sec):
        s.now += pd.Timedelta(seconds=sec)
        if any(a <= s.now < b for a, b in s.down): s.need = True                 # a lost link stays lost until initialize() is called again
        s.sync()
        if s.now > s.end: raise KeyboardInterrupt
    def initialize(s, **k):
        s.inits += 1; s.need = any(a <= s.now < b for a, b in s.down); s.sync(); return not s.need
    def symbol_info_tick(s, x): return N(bid=s.px(), ask=s.px() + s.sp, time=int(s.now.timestamp())) if s.up else None


def run(n, down=(), before=9, phase=3):
    sym = {"gold": "GOLD", "btc": "BTCUSD", "eth": "ETHUSD"}[n]
    c = load_config(ROOT / f"config_team_{n}.yaml"); tmp = tempfile.mkdtemp(); c.tracking.db_path, c.tracking.csv_path = f"{tmp}/a.db", f"{tmp}/a.csv"
    b, e = load_csv_bars(str(ROOT / c.backtest.data_csv)), load_econ(c.symbol); t = pd.Timestamp(D["C", sym].iloc[-1].tin)
    f = Clock("MetaTrader5"); sys.modules["MetaTrader5"] = f
    f.setup(b, 0, e, 0.5 * c.risk.max_spread_points * e.point); f.need = False
    f.down = [(t + pd.Timedelta(a), t + pd.Timedelta(z)) for a, z in down]
    f.now, f.end = t - pd.Timedelta(hours=before) + pd.Timedelta(seconds=phase), t + pd.Timedelta(hours=9); f.sync()
    time.sleep = f.tick; mc.terminal_running = lambda: True; hit = []
    old = f.order_send; f.order_send = lambda r: (hit.append((f.now - t).total_seconds()) if "position" not in r else None, old(r))[1]
    out = io.StringIO()
    with contextlib.redirect_stdout(out): M.cmd_live(c)
    return hit[:1], out.getvalue()


D = pd.read_pickle(ROOT / "results/round131/bot_check.pkl")
os.chdir(ROOT)
JOBS = [(n, (), p) for n in ("gold", "btc", "eth") for p in (0, 3, 7, 9)] + [("btc", ((a, z),), 3) for a, z in (("-90min", "-30min"), ("-60s", "40s"), ("-60min", "5h"))]


def job(a):
    n, down, p = a
    return run(n, down, before=2 if n == "gold" else 5, phase=p)


if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(5) as p:
        r = dict(zip(JOBS, p.map(job, JOBS, chunksize=1)))
    L = [f"{n}: seconds from candle close to order, four start moments: {[round(x) for q in (0, 3, 7, 9) for x in r[n, (), q][0]]}" for n in ("gold", "btc", "eth")]
    for (n, d, q), (h, o) in list(r.items())[12:]:
        L.append(f"{n}, link lost from {d[0][0]} to {d[0][1]} around the close: order after {h} s | {re.findall(r'.check. WARNING.*', o)[:1]}")
    L += re.findall(r"\[check\] H4.*", r["btc", (), 3][1])[:2]
    print("\n".join(L)); (ROOT / "results/round131/timing_check.txt").write_text("\n".join(L), encoding="utf-8")
