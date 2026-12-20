"""Replication of passed rules on new XM markets (plan: results/REPLICATION_PLAN.md, written before any result).

  python tools/replicate.py export   -> MT5 bars (read-only) for the new markets
  python tools/replicate.py run      -> results/replication.txt
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CRYPTO = ['1INCHUSD', 'AAVEUSD', 'ADAUSD', 'ALGOUSD', 'APEUSD', 'APTUSD', 'ARBUSD', 'ATOMUSD', 'AVAXUSD', 'AXSUSD', 'BATUSD',
          'BCHUSD', 'BTGUSD', 'CHZUSD', 'COMPUSD', 'CRVUSD', 'DASHUSD', 'DOGEUSD', 'DOTUSD', 'EGLDUSD', 'ENJUSD', 'EOSUSD',
          'ETCUSD', 'FETUSD', 'FILUSD', 'FLOWUSD', 'GRTUSD', 'ICPUSD', 'IMXUSD', 'LDOUSD', 'LINKUSD', 'LRCUSD', 'LTCUSD',
          'MANAUSD', 'MATICUSD', 'NEARUSD', 'OPUSD', 'SANDUSD', 'SHIBUSD', 'SNXUSD', 'SOLUSD', 'STORJUSD', 'STXUSD',
          'SUSHIUSD', 'UMAUSD', 'UNIUSD', 'XLMUSD', 'XRPUSD', 'XTZUSD', 'ZECUSD', 'ZRXUSD']
TREND = ["SILVER", "XPTUSD", "XPDUSD", "XAUEUR", "XAUJPY", "OILCash", "BRENTCash", "NGASCash"]


def export():
    for s in CRYPTO:
        subprocess.run([sys.executable, "tools/export_bars.py", "--symbol", s, "--tfs", "H4", "--bars", "30000"], cwd=ROOT,
                       capture_output=True)
        print(s, "H4", flush=True)
    for s in TREND:
        subprocess.run([sys.executable, "tools/export_bars.py", "--symbol", s, "--tfs", "H1", "--bars", "99000"], cwd=ROOT,
                       capture_output=True)
        print(s, "H1", flush=True)
    for s, tf in (("TLT", "D1"),):
        subprocess.run([sys.executable, "tools/export_bars.py", "--symbol", s, "--tfs", tf, "--bars", "6000"], cwd=ROOT,
                       capture_output=True)
        print(s, tf, flush=True)


def bt_trades(base_cfg_path, sym, tf):
    from bot.backtest import load_csv_bars, load_econ, run_backtest
    from bot.config import load_config
    f = ROOT / f"data/{sym.lower()}_{tf.lower()}.csv"
    if not f.exists() or not (ROOT / f"data/{sym.lower()}_econ.json").exists():
        return None
    bars = load_csv_bars(str(f))
    if len(bars) < 500:
        return None
    econ = load_econ(sym)
    e = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    cfg = copy.deepcopy(load_config(str(ROOT / base_cfg_path)))
    cfg.symbol = sym
    cfg.capital.allocated = 50000.0
    cfg.capital.hard_max = 50000.0
    cfg.risk.daily_loss_limit = 1e9
    cfg.risk.min_equity_stop = 0.0
    cfg.backtest.data_csv = str(f)
    sp = float(bars["spread"].median()) if "spread" in bars else 0.0
    cfg.backtest.spread_points = sp
    cfg.backtest.use_bar_spread = True
    px = float(bars["close"].iloc[-1])
    cfg.backtest.spread_ref_price = px
    cfg.backtest.swap_long_points = float(e.get("swap_long_points", 0.0))
    cfg.backtest.swap_short_points = float(e.get("swap_short_points", 0.0))
    cfg.backtest.swap_ref_price = px
    res = run_backtest(cfg, bars, econ, tracker=None, verbose=False)
    t = pd.DataFrame(res.trade_log)
    if t.empty:
        return t
    t["R"] = t.pnl / t.risk_amount
    t["ot"] = pd.to_datetime(t.open_time)
    return t


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0


def run():
    from tools.scalp_search import stats
    L = []
    # R1 crypto Keltner
    L.append("R1 Crypto Keltner breakout (unchanged) on other XM cryptos, 4-hour, XM costs + swaps")
    pooled, coins_pos, coins, joins = [], 0, 0, []
    for s in CRYPTO:
        t = bt_trades("config_eth_keltner.yaml", s, "H4")
        if t is None or t.empty:
            continue
        span = (t.ot.max() - t.ot.min()).days / 365.25
        if span < 2:
            continue
        coins += 1
        h = len(t) // 2
        h1, h2 = t.R.iloc[:h].mean(), t.R.iloc[h:].mean()
        coins_pos += int(t.R.mean() > 0)
        j = len(t) >= 30 and h1 > 0 and h2 > 0
        if j:
            joins.append(s)
        pooled.append(t.assign(sym=s))
        L.append(f"   {s:9s} {len(t):4d} trades {t.ot.min():%Y-%m}->{t.ot.max():%Y-%m}, avg {t.R.mean():+.2f}R, t {tstat(t.R):+.1f}, "
                 f"halves {h1:+.2f}/{h2:+.2f}{'  JOINS' if j else ''}")
    if pooled:
        P = pd.concat(pooled)
        st = stats(P.R.to_numpy(), P.ot.to_numpy())
        ok = st["td"] >= 3 and coins_pos > coins / 2
        L.append(f"   GROUP: {coins} coins, {coins_pos} positive, pooled {st['n']} trades avg {st['avg']:+.3f}R per-day t {st['td']:+.1f}"
                 f" -> {'PASS' if ok else 'fail'}; coins that join: {', '.join(joins) if joins else 'none'}")
    # R2 gold trend on metals / energies
    L.append("R2 Gold trend breakout (unchanged) on other metals and energies, 1-hour, XM costs + swaps")
    for s in TREND:
        t = bt_trades("config.yaml", s, "H1")
        if t is None or t.empty:
            L.append(f"   {s}: no data / no trades")
            continue
        h = len(t) // 2
        h1, h2 = t.R.iloc[:h].mean(), t.R.iloc[h:].mean()
        tt = tstat(t.R)
        j = len(t) >= 60 and t.R.mean() >= 0.10 and tt >= 2 and h1 > 0 and h2 > 0
        L.append(f"   {s:9s} {len(t):4d} trades {t.ot.min():%Y-%m}->{t.ot.max():%Y-%m}, avg {t.R.mean():+.3f}R, t {tt:+.1f}, "
                 f"win {100 * (t.R > 0).mean():.0f}%, halves {h1:+.3f}/{h2:+.3f} -> {'JOINS' if j else 'out'}")
    # R4 TLT month-end on the CFD
    L.append("R4 TLT end-of-month long on XM's TLT CFD")
    f = ROOT / "data/tlt_d1.csv"
    if f.exists():
        d = pd.read_csv(f, parse_dates=["time"]).set_index("time")
        e = json.loads((ROOT / "data/tlt_econ.json").read_text())
        pt = float(e["point"])
        d["m"] = d.index.to_period("M")
        out = []
        for m, g in d.groupby("m"):
            if len(g) < 8:
                continue
            i_in, i_out = g.index[-5], g.index[-1]          # close 4 trading days before the last close
            buy = g.loc[i_in, "close"] + g.loc[i_in, "spread"] * pt
            sell = g.loc[i_out, "close"]
            nights = (i_out - i_in).days
            swap = float(e.get("swap_long_points", 0.0)) * pt * nights      # points per unit per night
            out.append((i_out, (sell - buy + swap) / buy))
        r = pd.DataFrame(out, columns=["t", "ret"])
        etf = pd.read_csv(ROOT / "data/etf/tlt_d1.csv", parse_dates=["Date"]).set_index("Date")["Adj Close"]
        er = []
        for t_, _ in out:
            g = etf[(etf.index.to_period("M") == pd.Timestamp(t_).to_period("M"))]
            if len(g) >= 8:
                er.append(g.iloc[-1] / g.iloc[-5] - 1)
        L.append(f"   CFD {len(r)} months {r.t.min():%Y-%m}->{r.t.max():%Y-%m}: avg {100 * r.ret.mean():+.3f}% per trade, t {tstat(r.ret):+.1f}, "
                 f"win {100 * (r.ret > 0).mean():.0f}% | same months on the ETF: avg {100 * np.mean(er):+.3f}% (t {tstat(er):+.1f})")
    else:
        L.append("   no TLT CFD data")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/replication.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    {"export": export, "run": run}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
