"""Detailed numbers for the tracker's report cards (user request 2026-11-26: same layout as the Strategy Report Card).

Trading cards: dollar amounts for a $1,000 account at 2% risk (1R = $20); biggest win / loss, longest losing streak, worst
drawdown, best / worst month; lot size today and compounding at 2% for $1,000 - $25,000 starts (bot sizing rules where a
bot exists, otherwise equity x (1 + 2% x R) per trade). Investing cards: $1,000 lump sum and the same table without lots.

  python tools/yt_card_numbers.py   -> results/yt_hunt/cards/<id>.json gain the fields basis / meta / tiles / table
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.lot_check as LC              # noqa: E402
import tools.r24_lib as L                 # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch2_test as B2         # noqa: E402
import tools.yt_batch3_test as B3         # noqa: E402
import tools.yt_batch4_test as B4         # noqa: E402
import tools.yt_batch18_robust as B18R    # noqa: E402
from bot.backtest import load_csv_bars, load_econ, run_backtest   # noqa: E402
from bot.config import load_config        # noqa: E402
from tools.trade_extremes import summarize  # noqa: E402

CARDS = ROOT / "results/yt_hunt/cards"
STARTS = [1000, 2500, 5000, 10000, 25000]
RISK = 2.0
UNIT = 1000 * RISK / 100                   # $ per 1R on the $1,000 basis


def usd(x, sign=True):
    s = f"{abs(x):,.0f}"
    return (("+" if x >= 0 else "-") if sign else ("-" if x < 0 else "")) + "$" + s


def pct(x, sign=True, d=1):
    return (f"{x:+.{d}f}%" if sign else f"{x:.{d}f}%")


def r_tiles(s: dict, need: float | None):
    t = [{"k": f"Biggest win · {s['best_R']:+.2f}R", "v": f"{usd(s['best_R'] * UNIT)} ({pct(s['best_R'] * RISK)})", "tone": "win"},
         {"k": f"Biggest loss · {s['worst_R']:+.2f}R", "v": f"{usd(s['worst_R'] * UNIT)} ({pct(s['worst_R'] * RISK)})", "tone": "loss"},
         {"k": "Losses in a row (most)", "v": str(s["loss_streak"])},
         {"k": f"Worst drawdown · {s['max_dd_R']:.1f}R", "v": f"{usd(-s['max_dd_R'] * UNIT)} ({pct(-s['max_dd_R'] * RISK)})", "tone": "loss"},
         {"k": f"Best month · {s['best_month_R']:+.1f}R", "v": f"{usd(s['best_month_R'] * UNIT)} ({pct(s['best_month_R'] * RISK)})", "tone": "win"},
         {"k": f"Worst month · {s['worst_month_R']:+.1f}R", "v": f"{usd(s['worst_month_R'] * UNIT)} ({pct(s['worst_month_R'] * RISK)})", "tone": "loss"}]
    if need:
        t.insert(2, {"k": "Account needed at 2%", "v": f"~${need:,.0f}"})
    return t


def lot_today(m, tf, k, start):
    e = json.loads((ROOT / f"data/{m.lower()}_econ.json").read_text(encoding="utf-8"))
    a = LC.atr_now(m, tf)
    per_lot = k * a * e["tick_value"] / e["tick_size"]
    want = start * RISK / 100
    step = e.get("volume_step", e["volume_min"])
    lots = math.floor(want / per_lot / step + 1e-9) * step
    if lots < e["volume_min"]:
        if e["volume_min"] * per_lot <= 1.5 * want:
            return f"{e['volume_min']:g} (minimum)", e["volume_min"] * per_lot
        return "skips (min lot too big)", e["volume_min"] * per_lot
    return f"{lots:g}", lots * per_lot


def bot_compound(cfg_path, start):
    cfg = copy.deepcopy(load_config(str(ROOT / cfg_path)))
    cfg.capital.allocated = cfg.capital.hard_max = float(start)
    cfg.risk.base_risk_pct = cfg.risk.max_risk_pct = RISK
    cfg.risk.step_up_pct = 0.0
    cfg.risk.daily_loss_limit = 1e12
    cfg.risk.min_equity_stop = 0.0
    bars = load_csv_bars(str(ROOT / cfg.backtest.data_csv)) if getattr(cfg.backtest, "data_csv", None) else \
        load_csv_bars(str(ROOT / f"data/{cfg.symbol.lower()}_{cfg.strategy.timeframe.lower()}.csv"))
    res = run_backtest(cfg, bars, load_econ(cfg.symbol), verbose=False)
    tl = pd.DataFrame(res.trade_log)
    yrs = (bars.index[-1] - bars.index[0]).days / 365.25
    eq = np.r_[start, start + tl.pnl.cumsum().to_numpy()] if len(tl) else np.array([start])
    peak = np.maximum.accumulate(eq)
    return {"final": float(res.end_equity), "yrs": yrs, "dd": float(100 * ((peak - eq) / peak).max()), "trades": len(tl),
            "t0": bars.index[0], "t1": bars.index[-1], "tl": tl}


def r_compound(R, start):
    eq = start * np.cumprod(1 + RISK / 100 * np.asarray(R))
    e2 = np.r_[start, eq]
    peak = np.maximum.accumulate(e2)
    return float(eq[-1]), float(100 * ((peak - e2) / peak).max())


def table_trading(m, tf, k, comp_fn, yrs, span):
    rows = []
    for s in STARTS:
        lot, risk = lot_today(m, tf, k, s)
        final, dd = comp_fn(s)
        cagr = 100 * ((final / s) ** (1 / yrs) - 1) if final > 0 else -100
        rows.append([f"${s:,}", lot, f"${risk:,.0f}", f"${s:,} → ${final:,.0f}", pct(cagr, False), pct(-dd, True)])
    return {"cols": ["Start with", "Lot size today", "Risk per trade", f"Compounded {span}", "Per year", "Worst drop"], "rows": rows}


# ------------------------------------------------------------------ cards
def card_sp500():
    s = json.loads((ROOT / "results/trade_extremes.json").read_text(encoding="utf-8"))["sp500"]
    sc = json.loads((ROOT / "results/scaling.json").read_text(encoding="utf-8"))["sp500"]
    need = LC.need(LC.min_loss("US500Cash", "D1", 3.0), RISK)
    rows = []
    for r in sc["rows"]:
        lot, risk = lot_today("US500Cash", "D1", 3.0, r["start"])
        rows.append([f"${r['start']:,}", lot, f"${risk:,.0f}", f"${r['start']:,} → ${r['final']:,}", pct(r["cagr_pct"], False), pct(-r["max_dd_pct"])])
    return {"meta": "config_us500_rsi2.yaml · US500Cash · daily chart · longs only", "pace": "About 1-2 trades a month, held 1-10 days.",
            "tiles": [{"k": "Final exam (2023-09 → 2026-11)", "v": "PASS · t 3.05"}, {"k": "Exam trades / avg", "v": "65 · +0.108R"},
                      {"k": "2011-2026 trades", "v": str(s["trades"])}, {"k": "Win rate", "v": "73%"}, {"k": "Profit factor", "v": "1.88"}]
                     + r_tiles(s, need),
            "table": {**{"cols": ["Start with", "Lot size today", "Risk per trade", f"Compounded {sc['from'][:4]} → {sc['to'][:4]} ({sc['rows'][0]['years']} yrs)", "Per year", "Worst drop"]}, "rows": rows}}


def card_keltner():
    runs = {m: bot_compound(f"config_{m}_keltner.yaml", 100000) for m in ("eth", "btc")}
    R = pd.concat([r["tl"].assign(R=r["tl"].pnl / r["tl"].risk_amount)[["close_time", "R"]] for r in runs.values()]).sort_values("close_time")
    s = summarize(R.R, R.close_time)
    win = 100 * (R.R > 0).mean()
    gains, losses = R.R[R.R > 0].sum(), -R.R[R.R < 0].sum()
    need = LC.need(LC.min_loss("ETHUSD", "H4", 3.0), RISK)
    need_btc = LC.need(LC.min_loss("BTCUSD", "H4", 3.0), RISK)
    e = runs["eth"]
    span = f"{e['t0']:%Y} → {e['t1']:%Y} ({e['yrs']:.1f} yrs)"
    tab = table_trading("ETHUSD", "H4", 3.0, lambda st: (lambda r: (r["final"], r["dd"]))(bot_compound("config_eth_keltner.yaml", st)), e["yrs"], span)
    tiles = [{"k": "Bot backtest trades (ETH + BTC)", "v": str(s["trades"])}, {"k": "Win rate", "v": f"{win:.0f}%"},
             {"k": "Profit factor (in R)", "v": f"{gains / losses:.2f}"}, {"k": "Research test (412 trades)", "v": "+1.10R · t 4.9"}]
    return {"meta": "config_eth_keltner.yaml + config_btc_keltner.yaml · 4-hour chart · longs only", "pace": "About 20 trades a year per coin, held days to weeks.",
            "tiles": tiles + r_tiles(s, need), "table": tab,
            "table_note": f"Table: Ethereum only, the bot's own sizing (2% of equity, lots rounded down, 3 ATR stop). Bitcoin needs about ${need_btc:,.0f} before its minimum lot fits 2% risk. Since 2021 the edge is about half its long-run size."}


def card_bbforce():
    Rs = []
    for m in ("ETHUSD", "BTCUSD"):
        B = R23.load(m, "h4")
        sig, ex = B4.bb_force(B)
        for r in L.run_market(B, sig, lambda d: ex):
            Rs.append((r["ny"], r["R"]))
    df = pd.DataFrame(Rs, columns=["t", "R"]).sort_values("t")
    s = summarize(df.R, df.t)
    gains, losses = df.R[df.R > 0].sum(), -df.R[df.R < 0].sum()
    need = LC.need(LC.min_loss("ETHUSD", "H4", 2.0), RISK)
    import tools.yt_crypto_combo as CC
    data = {m: R23.load(m, "h4") for m in CC.COINS}
    eq = CC.equity({m: CC.trades(B, "A") for m, B in data.items()}, data, RISK / 100).resample("D").last().dropna()
    eq = eq[eq.index >= "2016-11-08"]
    eq = eq / eq.iloc[0]
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    dd = float(100 * (1 - (eq / eq.cummax()).min()))
    span = f"{eq.index[0]:%Y} → {eq.index[-1]:%Y} ({yrs:.1f} yrs)"
    tab = table_trading("ETHUSD", "H4", 2.0, lambda st: (st * float(eq.iloc[-1]), dd), yrs, span)
    tiles = [{"k": "Trades (ETH + BTC, 2013-26)", "v": str(s["trades"])}, {"k": "Win rate", "v": f"{100 * (df.R > 0).mean():.0f}%"},
             {"k": "Profit factor (in R)", "v": f"{gains / losses:.2f}"}, {"k": "Per trade · luck score", "v": "+1.47R · t 4.8"}]
    return {"meta": "Research rule (no bot yet) · BTCUSD / ETHUSD · 4-hour chart · longs only", "pace": "About 18 trades a year on the two coins, held days to weeks.",
            "tiles": tiles + r_tiles(s, need), "table": tab,
            "table_note": "Table: both coins in one account from Nov 2016 (when ETH data starts), 2% risk per trade, marked to market daily, no lot rounding. Most of the growth came in 2017; 2025-26 added only a few percent a year, so read the totals as the backtest's shape, not a forecast. 'Lot size today' is for Ethereum with a 2 ATR stop."}


def card_tlt():
    d = B1.etf("TLT")
    c = d.AClose
    me = c.groupby(c.index.to_period("M"))
    trades = []
    for per, g in me:
        if len(g) < 6:
            continue
        buy, sell = g.iloc[-5], g.iloc[-1]                 # close of the 4th-last day -> month's last close
        trades.append((g.index[-1], sell * (1 - 0.0003) / (buy * (1 + 0.0003)) - 1))
    tr = pd.DataFrame(trades, columns=["t", "r"])
    tr = tr[tr.t >= "2002-08-01"]
    eq = 1000 * (1 + tr.r).cumprod()
    peak = np.maximum.accumulate(np.r_[1000, eq.to_numpy()])
    dd = float(100 * ((peak - np.r_[1000, eq.to_numpy()]) / peak).max())
    streak = best = 0
    for x in tr.r:
        streak = streak + 1 if x < 0 else 0
        best = max(best, streak)
    yrs = (tr.t.iloc[-1] - tr.t.iloc[0]).days / 365.25
    cagr = 100 * ((eq.iloc[-1] / 1000) ** (1 / yrs) - 1)
    yr = tr.groupby(tr.t.dt.year).r.apply(lambda x: (1 + x).prod() - 1) * 100
    price = float(d.Close.iloc[-1])
    rows = []
    for s in STARTS:
        f = s * eq.iloc[-1] / 1000
        rows.append([f"${s:,}", f"{int(s // price)} shares", f"${s:,} → ${f:,.0f}", pct(cagr, False), pct(-dd)])
    tiles = [{"k": "Trades 2002-2026", "v": str(len(tr))}, {"k": "Win rate", "v": f"{100 * (tr.r > 0).mean():.0f}%"},
             {"k": "Average trade", "v": pct(100 * tr.r.mean(), True, 2)}, {"k": "Time in the market", "v": "~14%"},
             {"k": "Biggest win", "v": f"{usd(1000 * tr.r.max())} ({pct(100 * tr.r.max())})", "tone": "win"},
             {"k": "Biggest loss", "v": f"{usd(1000 * tr.r.min())} ({pct(100 * tr.r.min())})", "tone": "loss"},
             {"k": "Losses in a row (most)", "v": str(best)},
             {"k": "Worst drawdown", "v": f"{usd(-dd * 10)} ({pct(-dd)})", "tone": "loss"},
             {"k": f"Best year · {int(yr.idxmax())}", "v": pct(yr.max()), "tone": "win"},
             {"k": f"Worst year · {int(yr.idxmin())}", "v": pct(yr.min()), "tone": "loss"}]
    return {"meta": "TLT (20+ year Treasuries) · daily close · longs only · ETF broker", "pace": "One trade a month, held 4 trading days.", "table_note": "Worst drop here is measured trade by trade; marked daily it was about -13%.",
            "basis": "Dollar amounts are for $1,000 fully invested in each trade (no leverage). For another amount, scale them.",
            "tiles": tiles,
            "table": {"cols": ["Start with", "Size today", f"Compounded {tr.t.iloc[0]:%Y} → {tr.t.iloc[-1]:%Y} ({yrs:.1f} yrs)", "Per year", "Worst drop"], "rows": rows}}


def invest_card(eq: pd.Series, meta, pace, bench: pd.Series | None, bench_name):
    eq = eq / eq.iloc[0]
    cagr, dd, sh = B1.stats_equity(eq)
    mo = eq.resample("ME").last().pct_change().dropna() * 100
    yr = eq.resample("YE").last().pct_change().dropna() * 100
    first_y = eq.resample("YE").last()
    y0 = (first_y.iloc[0] / 1.0 - 1) * 100
    yr = pd.concat([pd.Series([y0], index=[first_y.index[0]]), yr])
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    tiles = [{"k": "Per year", "v": pct(cagr, False)}, {"k": "Sharpe", "v": f"{sh:.2f}"},
             {"k": "$1,000 grows to", "v": f"${1000 * eq.iloc[-1]:,.0f}", "tone": "win"},
             {"k": "Worst drawdown", "v": f"{usd(dd * 10)} ({pct(dd)})", "tone": "loss"},
             {"k": "Best month", "v": pct(mo.max()), "tone": "win"}, {"k": "Worst month", "v": pct(mo.min()), "tone": "loss"},
             {"k": f"Best year · {yr.idxmax():%Y}", "v": pct(yr.max()), "tone": "win"},
             {"k": f"Worst year · {yr.idxmin():%Y}", "v": pct(yr.min()), "tone": "loss"}]
    if bench is not None:
        b = bench[(bench.index >= eq.index[0]) & (bench.index <= eq.index[-1])]
        bc, bd, bs = B1.stats_equity(b / b.iloc[0])
        tiles += [{"k": f"{bench_name} same years", "v": f"{bc:.1f}%/yr · {bd:.0f}%"}, {"k": f"{bench_name} Sharpe", "v": f"{bs:.2f}"}]
    rows = [[f"${s:,}", f"${s:,} → ${s * eq.iloc[-1]:,.0f}", pct(cagr, False), usd(s * dd / 100)] for s in STARTS]
    return {"meta": meta, "pace": pace, "basis": "Dollar amounts are for $1,000 invested at the start, no further deposits. For another amount, scale them.",
            "tiles": tiles, "table": {"cols": ["Start with", f"Grows to {eq.index[0]:%Y} → {eq.index[-1]:%Y} ({yrs:.1f} yrs)", "Per year", "Worst drop"], "rows": rows}}


def card_index():
    spy = B2.adj("SPY")
    spy = spy[spy.index >= "2006-11-01"]
    c = invest_card(spy, "SPY (S&P 500 ETF, dividends reinvested) · bought monthly · never sold", "One purchase a month; nothing to watch.", None, "")
    mclose = spy.groupby(spy.index.to_period("M")).first()
    rows = []
    for amt in (100, 200, 500, 1000):
        units = (amt / mclose).sum()
        paid = amt * len(mclose)
        val = units * spy.iloc[-1]
        rows.append([f"${amt:,} a month", f"${paid:,.0f}", f"${val:,.0f}", f"{val / paid:.1f}x"])
    c["table2"] = {"cols": ["Invest", "Paid in 2006-26", "Worth in Nov 2026", "Multiple"], "rows": rows}
    return c


def card_risk_parity():
    eq, spy = B18R.rp()
    return invest_card(eq, "SPY + TLT + GLD · inverse-volatility weights · 10% volatility target, max 2x · monthly", "One rebalance a month.", spy, "SPY")


def card_max_sharpe():
    eq, _ = B3.walk_forward(["QQQ", "SPY", "GLD", "VNQ", "TLT"], 0.35)
    return invest_card(eq, "QQQ / SPY / GLD / VNQ / TLT · max-Sharpe weights from the past 3 years, max 35% each · yearly", "One rebalance a year (January).",
                       B2.adj("SPY"), "SPY")


def card_ninety_ten():
    eq = B2.portfolio({"SPY": .9, "SHY": .1}, "2007-06-01")
    return invest_card(eq, "90% SPY + 10% SHY (1-3 year Treasuries) · rebalanced yearly", "One rebalance a year.", B2.adj("SPY"), "SPY")


FUNCS = {"sp500_dip": card_sp500, "crypto_keltner": card_keltner, "crypto_bbforce": card_bbforce, "tlt_eom": card_tlt,
         "index_monthly": card_index, "risk_parity_vt": card_risk_parity, "max_sharpe": card_max_sharpe, "ninety_ten": card_ninety_ten}


def main() -> None:
    only = sys.argv[1:] or list(FUNCS)
    for k in only:
        p = CARDS / f"{k}.json"
        c = json.loads(p.read_text(encoding="utf-8"))
        extra = FUNCS[k]()
        extra.setdefault("basis", "Dollar amounts are for a $1,000 account at 2% risk, so 1R (one full stop-out) = $20. For another account size, scale them: $5,000 = 5x.")
        c.update(extra)
        p.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
        print(k, "ok", json.dumps(extra["tiles"][:3], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
