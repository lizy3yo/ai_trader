"""The bot sets the dashboard can run and analyse.

Each entry points at the bot's own config file (the bot code is not changed).
Only one set runs at a time: the sets share rules, so two of them would double the same bet.
Exception: a set marked "beside" shares no rules with the others and may run next to them.
min_capital: smallest account at which the broker's minimum lot still fits the bot's risk
(income set: tools/income_system.py; the others: tools/dashboard_set_backtests.py); below it the bot skips its trades.
"""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

# demo_only: the dashboard refuses to start the set on a real-money account.
SETS = [
    {"key": "team", "name": "Breakout team", "demo_only": True,
     "note": "Your breakout setup on gold, Bitcoin and Ethereum, with US100, US500 and the S&P dip-buyer beside it. 2% risk a trade."},
    {"key": "zone", "name": "20/50 Gold", "demo_only": True, "beside": True, "seen": True,      # seen: the rule was picked with all years known
     "note": "Your own 20/50 pullback on the gold 15-minute chart, on trial. 1 or 2 trades a month, 2% risk a trade. Can run beside the Breakout team."},
    {"key": "line", "name": "50 Line Bitcoin", "demo_only": True, "beside": True, "seen": True,
     "note": "Your entry on the 50 simple moving average of the Bitcoin 1-hour chart, on trial. 1 or 2 trades a month, 2% risk a trade. Can run beside the Breakout team and the 20/50 Gold."},
    {"key": "cross", "name": "Crossover Gold", "demo_only": True, "beside": True, "seen": True,
     "note": "The 20/50 crossover on the gold 1-hour chart with your 4-hour trend, on trial. 1 or 2 trades a month, 2% risk a trade. Can run beside the Breakout team, the 20/50 Gold and the 50 Line Bitcoin."},
    {"key": "push", "name": "First Push Nasdaq", "demo_only": True, "beside": True, "seen": True,
     "note": "A Nasdaq day trade on the 5-minute chart, on trial. At most one trade a night, about 17 a month, 2% risk a trade. Can run beside the other sets, but the US100 Breakout in the Breakout team often takes the same side on the same night, so the two can lose together."},
    {"key": "income", "name": "Income system", "demo_only": False,
     "note": "The seven original bots. 2% risk a trade."},
    {"key": "day20", "name": "$20 a day", "demo_only": True,
     "note": "Ten bots at 3.5% risk a trade. Expect deep falls: the backtest fell by more than $1,650 at one point."},
    {"key": "risk", "name": "Risk-taker", "demo_only": True,
     "note": "Five trend bots at 5% risk a trade. Expect a fall of about half the account at some point."},
    {"key": "bold", "name": "Bold", "demo_only": True,
     "note": "Six crypto bots with tight stops, 2% risk a trade. Loses about 3 of 4 trades; half the account can go in a normal year."},
    {"key": "analyst", "name": "Analyst", "demo_only": True,
     "note": "Two bots that re-check Bitcoin and Ethereum every 4 hours. 2% risk a trade."},
]
SET_BY_KEY = {s["key"]: s for s in SETS}

INCOME = [
    {
        "key": "gold_trend", "config": "config.yaml", "name": "Gold Trend Breakout",
        "symbol": "GOLD", "timeframe": "H1", "style": "Trend following", "status": "Strong",
        "min_capital": 1617,
        "rule": "Buys when gold breaks its highest high of the last 360 hours while above the 400-hour EMA "
                "(09:00-23:00 server time). Stop 3 x ATR, target 5 x ATR. Longs only.",
        "evidence": "Luck score 3.17, beats random entries; profit factor 1.6-2.15 over 25 years. "
                    "Profits come mostly from big gold rallies; no clean final exam.",
    },
    {
        "key": "spx_dip", "config": "config_us500_rsi2.yaml", "name": "S&P 500 Dip Buyer",
        "symbol": "US500Cash", "timeframe": "D1", "style": "Mean reversion", "status": "Proven",
        "min_capital": 828,
        "rule": "Buys when RSI(2) < 15. Exits on a close above the 3-day average, RSI(2) > 70 or after 10 days. "
                "3 x ATR disaster stop. Longs only.",
        "evidence": "Passed the one-try final exam on hidden 2023-09 to 2026-11 data (luck score 3.05). "
                    "73% winners.",
    },
    {
        "key": "jp225_pullback", "config": "config_jp225_pullback.yaml", "name": "Japan 225 Pullback",
        "symbol": "JP225Cash", "timeframe": "D1", "style": "Mean reversion", "status": "Passed",
        "min_capital": 99,
        "rule": "Buys when RSI(3) < 10 and price is above the 200-day EMA. Exits on a close above the 5-day "
                "average or after 20 days. 3 x ATR disaster stop.",
        "evidence": "Passed the final exam but on very few trades (11, luck score 1.27).",
    },
    {
        "key": "eth_keltner", "config": "config_eth_keltner.yaml", "name": "ETH Keltner Breakout",
        "symbol": "ETHUSD", "timeframe": "H4", "style": "Trend following", "status": "Passed",
        "min_capital": 75,
        "rule": "Buys at the next 4-hour open after a close above EMA(24) + 2 x ATR(24). Exits after a close "
                "below EMA(24). 3 x ATR backup stop. Longs only.",
        "evidence": "BTC + ETH: luck score 4.9, beats all random entries, survives double spread. "
                    "Weaker since 2021.",
    },
    {
        "key": "btc_keltner", "config": "config_btc_keltner.yaml", "name": "BTC Keltner Breakout",
        "symbol": "BTCUSD", "timeframe": "H4", "style": "Trend following", "status": "Passed",
        "min_capital": 841,
        "rule": "Buys at the next 4-hour open after a close above EMA(24) + 2 x ATR(24). Exits after a close "
                "below EMA(24). 3 x ATR backup stop. Longs only.",
        "evidence": "Same rule and evidence as ETH Keltner. Half the profit comes from the 10 best trades.",
    },
    {
        "key": "us100_vbo", "config": "config_nq_vbo.yaml", "name": "US100 Volatility Breakout",
        "symbol": "US100Cash", "timeframe": "M1", "style": "Intraday breakout", "status": "Passed",
        "min_capital": 400,
        "rule": "New York cash session: trades the first touch of 09:30 open +/- 0.5 x yesterday's session range. "
                "Stop at the 09:30 open, no target, flat at 15:55 NY. One trade a day.",
        "evidence": "XM 1-minute data 2017-2026: every year positive, luck score 4.4, survives double spread; "
                    "2025-26 exam (never tuned on) positive.",
    },
    {
        "key": "us500_vbo", "config": "config_spx_vbo.yaml", "name": "US500 Volatility Breakout",
        "symbol": "US500Cash", "timeframe": "M1", "style": "Intraday breakout", "status": "Passed",
        "min_capital": 250,
        "rule": "Same rule as the US100 breakout on the S&P 500 cash index.",
        "evidence": "Confirms the US100 result (luck score 3.1).",
    },
]

_I = {s["key"]: s for s in INCOME}
_TREND, _MEAN, _INTRA = "Trend following", "Mean reversion", "Intraday breakout"


def _like(base: str, set_key: str, key: str, config: str, name: str, min_capital: int, **over) -> dict:
    """The same bot as in the income system, in another set."""
    return {**_I[base], "set": set_key, "key": key, "config": config, "name": name, "min_capital": min_capital, **over}


def _bot(set_key: str, key: str, config: str, name: str, symbol: str, timeframe: str, style: str, min_capital: int,
         rule: str, evidence: str, status: str = "Passed") -> dict:
    return dict(set=set_key, key=key, config=config, name=name, symbol=symbol, timeframe=timeframe, style=style,
                status=status, min_capital=min_capital, rule=rule, evidence=evidence)


def _tight(base: str) -> dict:
    return {"rule": _I[base]["rule"].replace("3 x ATR backup stop", "2 x ATR stop").replace("Stop 3 x ATR", "Stop 2 x ATR"),
            "evidence": "Part of the breakout setup, about $135 a month at $33 a trade with gold, Bitcoin and Ethereum together (rounds 124 and 131)."}


_ADD = ("Waits until a Keltner breakout trade is 2 x ATR in profit, then buys one more unit with its own 3 x ATR stop. "
        "Exits after a close below EMA(24).")
_PLAYBOOK = ("Trades pullbacks with the 4-hour trend (EMA 8, 13, 21) on the 30-minute chart, buys and sells. "
             "Stop just past the pullback, moved up behind each new one, at most 5 days.")
_BOLD = {"kelt": ("Momentum Push", "a close above EMA(24) + 2 x ATR"), "brk": ("20-Day Breakout", "a close above the 20-day high"),
         "spike": ("Spike Chase", "one candle that closes more than 2 x ATR higher")}

TEAM = [
    _like("gold_trend", "team", "team_gold", "config_team_gold.yaml", "Breakout Gold", 0, **_tight("gold_trend")),
    _like("btc_keltner", "team", "team_btc", "config_team_btc.yaml", "Breakout Bitcoin", 0, **_tight("btc_keltner")),
    _like("eth_keltner", "team", "team_eth", "config_team_eth.yaml", "Breakout Ethereum", 0, **_tight("eth_keltner")),
    _like("us100_vbo", "team", "team_us100", "config_team_us100.yaml", "US100 Breakout", 0),
    _like("us500_vbo", "team", "team_us500", "config_team_us500.yaml", "US500 Breakout", 0),
    _like("spx_dip", "team", "team_us500_dip", "config_team_us500_dip.yaml", "S&P 500 Dip Buyer", 0),
]
ZONE = [_bot("zone", "zone_gold", "config_zone_gold.yaml", "20/50 Gold Pullback", "GOLD", "M15", _TREND, 0,
             "4-hour price on the right side of the 200 EMA, and the 4-hour 20 and 50 EMAs agree. On the 15-minute chart the 20 crosses the 50, price moves away, a candle's body comes back to the 20, "
             "and the next candle closes beyond it. Buys and sells, 4pm to 10:45pm Manila (3pm to 9:45pm in the US summer). Stop 1 ATR past the entry candle, target 5 x the risk. "
             "Out early when a 4-hour candle closes on the other side of the 200 EMA, or after 30 days.",
             "Round 136: about 152 trades in 10 years, 29% won, about $30 a month at $33 a trade. Picked from many tested versions, so part of it can be luck.", status="On trial")]
LINE = [_bot("line", "zone_btc", "config_zone_btc.yaml", "50 Line Bitcoin Pullback", "BTCUSD", "H1", _TREND, 0,
             "4-hour price on the right side of the 200 EMA, and the 4-hour 20 and 50 EMAs agree. On the 1-hour chart a whole candle body clears the 50 simple moving average, a candle's body comes back to the line, "
             "and the next candle closes beyond that candle's wick. Buys and sells, all day and at weekends. Stop 1 ATR past the entry candle, target 5 x the risk. "
             "Out early when a 4-hour candle closes on the other side of the 200 EMA, or after 30 days.",
             "Round 153: 151 trades since August 2017, 30% won. Picked from very many tested versions and weak on Ethereum, so part of it can be luck.", status="On trial")]
CROSS = [_bot("cross", "cross_gold", "config_cross_gold.yaml", "20/50 Crossover Gold", "GOLD", "H1", _TREND, 0,
              "4-hour price on the right side of the 200 EMA, and the 4-hour 20 and 50 EMAs agree. On the 1-hour chart the 20 EMA crosses the 50 EMA the same way: enter when that candle has closed, no pullback. "
              "Buys and sells, candles that close 6am to 11pm Manila (5am to 10pm in the US summer). Stop 3 x ATR, target 1.5 x the risk, out after 30 days at the latest.",
              "Round 154: 239 trades since March 2015, 52% won. Picked from about 19,000 tested versions and only good on gold, so part of it can be luck.", status="On trial")]
PUSH = [_bot("push", "push_us100", "config_push_us100.yaml", "First Push Nasdaq", "US100Cash", "M5", "Day trade", 0,
             "Waits for the first 5-minute candle that closes 35% of the average daily range away from the New York open (9:30), then trades that way. The candle must close by 2:30pm New York. "
             "Stop 2 x ATR, target 5 x the risk, everything closed at 3:55pm New York (4:55am Manila, 3:55am in the US summer). No trades on US holidays and half days.",
             "Round 157: 2,084 trades since October 2016, 35% won, up in every year, but it earned much less in 2025 and 2026. The worst drop was March to September 2026.", status="On trial")]
DAY20 = [
    _like("gold_trend", "day20", "day20_gold", "config_day20_gold_trend.yaml", "Gold Trend Breakout", 0),
    _bot("day20", "day20_playbook", "config_day20_gold_playbook.yaml", "Gold Playbook", "GOLD", "M30", _TREND, 0, _PLAYBOOK,
         "Passed round 90, but it nearly doubled the worst drop of the breakout team in round 131."),
    _like("btc_keltner", "day20", "day20_btc", "config_day20_btc.yaml", "BTC Keltner Breakout", 0),
    _like("eth_keltner", "day20", "day20_eth", "config_day20_eth.yaml", "ETH Keltner Breakout", 0),
    _bot("day20", "day20_btc_add", "config_day20_btc_add.yaml", "BTC Add to Winner", "BTCUSD", "H4", _TREND, 0, _ADD, "Passed rounds 20 to 26 and 110. Mostly the same bet as the BTC breakout."),
    _bot("day20", "day20_eth_add", "config_day20_eth_add.yaml", "ETH Add to Winner", "ETHUSD", "H4", _TREND, 0, _ADD, "Passed rounds 20 to 26 and 110. Mostly the same bet as the ETH breakout."),
    _like("us100_vbo", "day20", "day20_us100", "config_day20_us100.yaml", "US100 Volatility Breakout", 0),
    _like("us500_vbo", "day20", "day20_us500", "config_day20_us500.yaml", "US500 Volatility Breakout", 0),
    _like("spx_dip", "day20", "day20_us500_dip", "config_day20_us500_dip.yaml", "S&P 500 Dip Buyer", 0),
    _like("jp225_pullback", "day20", "day20_jp225", "config_day20_jp225.yaml", "Japan 225 Pullback", 0),
]
RISK = [
    _like("btc_keltner", "risk", "risk_btc", "config_risk_btc.yaml", "BTC Keltner Breakout", 0),
    _like("eth_keltner", "risk", "risk_eth", "config_risk_eth.yaml", "ETH Keltner Breakout", 0),
    _bot("risk", "risk_btc_add", "config_risk_btc_add.yaml", "BTC Add to Winner", "BTCUSD", "H4", _TREND, 0, _ADD, "Round 110. Mostly the same bet as the BTC breakout."),
    _bot("risk", "risk_eth_add", "config_risk_eth_add.yaml", "ETH Add to Winner", "ETHUSD", "H4", _TREND, 0, _ADD, "Round 110. Mostly the same bet as the ETH breakout."),
    _like("gold_trend", "risk", "risk_gold", "config_risk_gold.yaml", "Gold Trend Breakout", 0),
]
BOLD = [_bot("bold", f"bold_{c}_{k}", f"config_bold_{c}_{k}.yaml", f"{c.upper()} {n}", f"{c.upper()}USD", "H4", _TREND, 0,
             f"Buys {what} while above EMA(24), with a tight 1 x ATR stop. Buys again after a stop-out, up to 5 times. Exits after a close below EMA(24).",
             "Round 111, demo only. Many small losses, a few big wins.")
        for c in ("btc", "eth") for k, (n, what) in _BOLD.items()]
ANALYST = [_bot("analyst", f"analyst_{c}", f"config_analyst_{c}.yaml", f"{c.upper()} Analyst", f"{c.upper()}USD", "H4", _TREND, 0,
                "Asks 10 trend questions every 4 hours. Buys when all 10 say up, sells when no more than half do. 3 x ATR backup stop.",
                "Round 112, demo only.") for c in ("btc", "eth")]

# middle of the last year's trades, smallest lot, up to 1.5x the bot's risk allowed (tools/dashboard_set_backtests.py, 2026-12-24)
_MIN = {
    "zone_gold": 500, "zone_btc": 310, "cross_gold": 1720, "push_us100": 290, "team_gold": 1210, "team_btc": 610, "team_eth": 50, "team_us100": 540, "team_us500": 100, "team_us500_dip": 870,
    "day20_gold": 1040, "day20_playbook": 420, "day20_btc": 530, "day20_eth": 50, "day20_btc_add": 510, "day20_eth_add": 40,
    "day20_us100": 310, "day20_us500": 60, "day20_us500_dip": 500, "day20_jp225": 60,
    "risk_btc": 370, "risk_eth": 30, "risk_btc_add": 350, "risk_eth_add": 30, "risk_gold": 730,
    "bold_btc_kelt": 310, "bold_btc_brk": 310, "bold_btc_spike": 300, "bold_eth_kelt": 30, "bold_eth_brk": 30, "bold_eth_spike": 30,
    "analyst_btc": 790, "analyst_eth": 60,
}
for _s in INCOME:
    _s["set"] = "income"
STRATEGIES = [*TEAM, *ZONE, *LINE, *CROSS, *PUSH, *INCOME, *DAY20, *RISK, *BOLD, *ANALYST]
for _s in STRATEGIES:
    _s["min_capital"] = _MIN.get(_s["key"], _s["min_capital"])
    _s["set_name"] = SET_BY_KEY[_s["set"]]["name"]
BY_KEY = {s["key"]: s for s in STRATEGIES}

_cfg_cache: dict[str, tuple[float, dict]] = {}


def in_set(set_key: str) -> list[dict]:
    return [s for s in STRATEGIES if s["set"] == set_key]


def load_base_config(key: str) -> dict:
    path = ROOT / BY_KEY[key]["config"]
    mtime = path.stat().st_mtime
    hit = _cfg_cache.get(key)
    if not hit or hit[0] != mtime:
        hit = _cfg_cache[key] = (mtime, yaml.safe_load(path.read_text(encoding="utf-8")))
    return copy.deepcopy(hit[1])


def base_settings(key: str) -> dict:
    raw = load_base_config(key)
    return {
        "magic": int(raw["magic"]),
        "risk_pct": float(raw["risk"]["base_risk_pct"]),
        "allocated": float(raw["capital"]["allocated"]),
        "daily_loss_limit": float(raw["risk"]["daily_loss_limit"]),
        "whole_account": raw["capital"].get("compound") == "account",
    }


def backtest_csv(key: str) -> Path:
    return ROOT / "data" / "backtests" / (Path(BY_KEY[key]["config"]).stem + ".csv")
