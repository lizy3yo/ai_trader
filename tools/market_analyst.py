"""Market analyst: watches gold, 7 FX majors, Bitcoin and Ethereum every few seconds and says in plain words what it sees.

READ-ONLY: it never places, changes or closes an order. Each check asks the 10 trend questions of bot/strategies/lt_analyst.py on
the 4-hour and daily chart at the live price, measures how busy the market is, and reports what the tested rules say (their own
configs and code). The rules themselves decide on finished candles only, exactly like the bots: deciding faster made less money (round 112).

    python tools/market_analyst.py                 check now, then every 10 seconds (needs MT5 open)
    python tools/market_analyst.py --every 3600    once an hour instead (seconds)
    python tools/market_analyst.py --once          one check
    python tools/market_analyst.py --csv --once    one check on the saved price files (no MT5)
Writes results/analyst/latest.html (refreshes itself in the browser). results/analyst/log.csv gets a line per market every hour
and whenever a rule's verdict changes.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import html
import io
import json
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bot import mt5_client as mc                     # noqa: E402
from bot.config import load_config                   # noqa: E402
from bot.strategies import get_strategy              # noqa: E402
from bot.strategies.lt_analyst import votes          # noqa: E402
from bot.strategy import ema                         # noqa: E402
from main import in_session                          # noqa: E402

OUT = ROOT / "results/analyst"
MARKETS = ("GOLD", "BTCUSD", "ETHUSD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD")
NAMES = {"GOLD": "Gold", "BTCUSD": "Bitcoin", "ETHUSD": "Ethereum"}
RULES = {"GOLD": (("Gold trend bot", "config.yaml"),),
         "BTCUSD": (("Analyst rule", "config_analyst_btc.yaml"), ("Keltner bot", "config_btc_keltner.yaml")),
         "ETHUSD": (("Analyst rule", "config_analyst_eth.yaml"), ("Keltner bot", "config_eth_keltner.yaml"))}
HOURS = {"M30": 0.5, "H1": 1, "H4": 4, "D1": 24}
BARS = {"H1": 3000, "H4": 1500, "D1": 900}


def get_bars(sym: str, tf: str, offline: bool) -> pd.DataFrame:
    if offline:
        df = pd.read_csv(ROOT / f"data/{sym.lower()}_{tf.lower()}.csv", parse_dates=["time"], index_col="time")
        return df[["open", "high", "low", "close", "tick_volume"]].tail(BARS[tf])
    limit = 3 * HOURS[tf] + (0 if sym in ("BTCUSD", "ETHUSD") else 72)          # weekend gap for gold / FX
    for _ in range(5):                                                           # MT5 may first hand out old cached bars
        df = mc.closed_bars(sym, tf, BARS[tf])
        if (mc.server_now(sym) - df.index[-1]).total_seconds() <= 3600 * limit:
            break
        time.sleep(3)
    return df


CACHE: dict = {}


def forming(sym: str, tf: str) -> pd.Series | None:
    """The unfinished candle at the live price (None when reading saved files)."""
    x = mc.mt5.copy_rates_from_pos(sym, mc._tf_const(tf), 0, 1)
    if x is None or len(x) == 0:
        raise mc.MT5Error(f"no live candle for {sym}: {mc.mt5.last_error()}")
    return pd.Series({k: float(x[0][k]) for k in ("open", "high", "low", "close", "tick_volume")},
                     name=pd.Timestamp(int(x[0]["time"]), unit="s"))


def finished(sym: str, tf: str, offline: bool, live: pd.Series | None) -> pd.DataFrame:
    """Finished candles; read again from MT5 only when a new candle has started."""
    tag = None if offline else live.name
    if CACHE.get((sym, tf), (0,))[0] != tag:
        CACHE[sym, tf] = (tag, get_bars(sym, tf, offline))
    return CACHE[sym, tf][1]


def digits(px: float) -> int:
    return 2 if px > 500 else 3 if px > 20 else 5


def mood(score: float) -> str:
    side = "up" if score > 0 else "down"
    return f"strong {side}" if abs(score) >= 0.8 else f"leaning {side}" if abs(score) >= 0.4 else "mixed"


def activity(d1: pd.DataFrame) -> str:
    r = (d1["high"] - d1["low"]).rolling(5).mean() / d1["close"]
    rank = (r.tail(250) < r.iloc[-1]).mean()
    return "very busy" if rank > 0.85 else "quiet" if rank < 0.25 else "normal"


def holding(f: pd.DataFrame, sl: float, tp: float) -> bool:
    """Would this rule be in a trade after the last closed bar? Buy at the next open, out on its stop, target or exit signal."""
    o, h, lo, a = (f[c].to_numpy() for c in ("open", "high", "low", "atr"))
    sig, out = f["lt_sig"].to_numpy() > 0, f["lt_xl"].to_numpy().astype(bool)
    on, ordered, stop, target = False, 0.0, 0.0, 0.0
    for i in range(len(f)):
        if ordered:
            on, stop, target, ordered = True, o[i] - sl * ordered, o[i] + tp * ordered, 0.0
        if on and (lo[i] <= stop or h[i] >= target):
            on = False
        if on and out[i]:
            on = False
        elif not on and sig[i] and a[i] > 0:
            ordered = a[i]
    return on


def rule_state(path: str, offline: bool) -> dict:
    """What a tested rule says on its last finished candle. Worked out once per candle."""
    if ("cfg", path) not in CACHE:
        with contextlib.redirect_stdout(io.StringIO()):
            CACHE["cfg", path] = load_config(str(ROOT / path))
    cfg = CACHE["cfg", path]
    s, strat = cfg.strategy, get_strategy(cfg.strategy.name)
    bars = finished(cfg.symbol, s.timeframe, offline, None if offline else forming(cfg.symbol, s.timeframe))
    tag = (bars.index[0], bars.index[-1], float(bars["close"].iloc[-1]))
    if CACHE.get(("rule", path), (0,))[0] == tag:
        return CACHE["rule", path][1]
    f = strat.add_indicators(bars, s)
    res = {"level": None, "need": None}
    if s.name == "trend_donchian":
        c, hi = f["close"], f["dc_hi"]
        f["lt_sig"] = ((c.shift(1) <= hi.shift(1)) & (c > hi) & (c > f["ema_trend"])).astype(int)
        f["lt_xl"] = False
        res.update(level=float(hi.iloc[-1]), need="1-hour")
    elif s.name == "lt_keltner":
        res.update(level=float((ema(f["close"], int(s.params["n"])) + float(s.params["k"]) * f["atr"]).iloc[-1]), need="4-hour")
    sig = f["lt_sig"].copy()                         # the bot ignores signals outside its trading hours
    for i in f.index[sig > 0]:
        if not in_session(cfg, (i + pd.Timedelta(hours=HOURS[s.timeframe])).to_pydatetime())[0]:
            sig[i] = 0
    f["lt_sig"] = sig
    if sig.iloc[-1] > 0 and not holding(f.iloc[:-1], s.atr_sl_mult, s.atr_tp_mult):
        res["state"] = "BUY"
    else:
        res["state"] = "HOLD" if holding(f, s.atr_sl_mult, s.atr_tp_mult) else "WAIT"
    CACHE["rule", path] = (tag, res)
    return res


def rule_text(r: dict, px: float, d: int, up4: int) -> str:
    if r["state"] == "BUY":
        return "buy signal on the last finished candle"
    if r["state"] == "HOLD":
        return "the rule would be in a buy now"
    if r["level"] is None:
        return f"needs 10 of 10 votes up when a 4-hour candle ends, has {up4} now"
    if r["level"] <= px:
        return f"price is past its buy line ({r['level']:,.{d}f}); waits for a {r['need']} candle to finish there"
    return f"needs a {r['need']} candle to finish above {r['level']:,.{d}f}, {100 * (r['level'] / px - 1):.1f}% higher"


def analyse(sym: str, offline: bool) -> dict:
    if not offline:
        mc.ensure_symbol(sym)
    bars = {}
    for tf in ("H4", "D1"):
        live = None if offline else forming(sym, tf)
        done = finished(sym, tf, offline, live)
        bars[tf] = done if live is None else pd.concat([done, live.to_frame().T]).astype(float)
    v4, vd = votes(bars["H4"]).iloc[-1], votes(bars["D1"]).iloc[-1]
    px = float(bars["H4"]["close"].iloc[-1])
    up4 = int((v4 > 0).sum())
    rules = []
    for name, path in RULES.get(sym, ()):
        r = rule_state(path, offline)
        rules.append({"rule": name, "state": r["state"], "text": rule_text(r, px, digits(px), up4)})
    old = 0.0 if offline else (mc.server_now(sym) - bars["H4"].index[-1]).total_seconds() / 3600
    return {"sym": sym, "name": NAMES.get(sym, sym), "price": f"{px:,.{digits(px)}f}", "bar": str(bars["H4"].index[-1])[:16],
            "up4": up4, "upd": int((vd > 0).sum()), "mood4": mood(v4.mean()), "moodd": mood(vd.mean()), "activity": activity(bars["D1"]),
            "day": f"{100 * (px / float(bars['H4']['close'].iloc[-7]) - 1):+.1f}%", "rules": rules,
            "stale": old > 8 + (0 if sym in ("BTCUSD", "ETHUSD") else 72)}


def headline(r: dict) -> str:
    states = {x["state"] for x in r["rules"]}
    if not r["rules"]:
        return "Watch only (no tested rule makes money here)"
    return "BUY signal" if "BUY" in states else "In a buy" if "HOLD" in states else "Wait"


def page(rows: list[dict], when: str, source: str, changes: list[str], every: int) -> str:
    e = html.escape
    body = []
    for r in rows:
        h = headline(r)
        cls = "buy" if h == "BUY signal" else "hold" if h == "In a buy" else "wait"
        rules = "".join(f"<li><b>{e(x['rule'])}:</b> {e(x['text'])}</li>" for x in r["rules"])
        body.append(f"""<tr><td><b>{e(r['name'])}</b><br><span>{e(r['price'])} ({e(r['day'])} in a day)</span>{'<br><em>old prices</em>' if r['stale'] else ''}</td>
<td>{e(r['mood4'])}<br><span>{r['up4']} of 10 say up</span></td><td>{e(r['moodd'])}<br><span>{r['upd']} of 10 say up</span></td>
<td>{e(r['activity'])}</td><td><strong class="{cls}">{e(h)}</strong><ul>{rules}</ul></td></tr>""")
    ch = "".join(f"<li>{e(c)}</li>" for c in changes) or "<li>No change yet.</li>"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="{min(max(every, 5), 60)}"><title>Market analyst</title><style>
:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui,sans-serif;max-width:1080px;margin:0 auto;padding:24px 16px;background:Canvas;color:CanvasText}}
h1{{font-size:1.5rem;margin:0}}h2{{font-size:1.1rem;margin:28px 0 8px}}p{{margin:4px 0}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%}}
th,td{{text-align:left;vertical-align:top;padding:10px 12px 10px 0;border-bottom:1px solid color-mix(in srgb,CanvasText 18%,transparent)}}
span,th{{color:color-mix(in srgb,CanvasText 68%,transparent);font-size:.875rem}}ul{{margin:4px 0 0;padding-left:18px;font-size:.9rem}}
.buy{{color:light-dark(#11713a,#5fd38d)}}.hold{{color:light-dark(#1f5fa8,#84b8f5)}}em{{color:light-dark(#a33b12,#f0a37f);font-size:.875rem}}</style></head><body>
<h1>Market analyst</h1><p>Last check {e(when)}, {e(source)}. {f'Checks again every {every} seconds while its window is open.' if every else 'Single check.'}</p>
<p>It only reports. It never places an order, and a signal is a tested rule, not a promise.</p>
<h2>What changed</h2><ul>{ch}</ul><h2>Markets</h2><div class="scroll"><table><thead><tr><th>Market</th><th>4-hour trend</th><th>Daily trend</th>
<th>Activity</th><th>What the tested rules say</th></tr></thead><tbody>{''.join(body)}</tbody></table></div></body></html>"""


def check(offline: bool, every: int, st: dict) -> None:
    rows = []
    for s in MARKETS:
        try:
            rows.append(analyse(s, offline))
        except (mc.MT5Error, OSError) as err:
            if st.get("err", {}).get(s) != str(err):
                print(f"  {s}: skipped ({err})")
            st.setdefault("err", {})[s] = str(err)
    if not rows:
        raise mc.MT5Error("no market could be read")
    now = datetime.now()
    when = now.strftime("%Y-%m-%d %H:%M:%S")
    source = "saved price files, not live" if offline else "live MT5 prices"
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / ("last_csv.json" if offline else "last.json")
    if "old" not in st:
        try:
            st["old"] = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            st["old"] = {}
    old, new = st["old"], {r["sym"]: headline(r) for r in rows}
    changes = [f"{r['name']}: {old[r['sym']]} -> {new[r['sym']]}" for r in rows if r["sym"] in old and old[r["sym"]] != new[r["sym"]]]
    st["seen"] = ([f"{when[5:16]}  {c}" for c in changes] + st.get("seen", []))[:15]
    if any(old.get(k) != v for k, v in new.items()):
        st["old"] = {**old, **new}
        f.write_text(json.dumps(st["old"]), encoding="utf-8")
    full = changes or st.get("hour") != when[:13]                 # whole table once an hour or when a verdict changes
    st["hour"] = when[:13]
    if full:
        print(f"\n=== Market check {when} ({source}) ===")
        for r in rows:
            print(f"  {r['name']:9} {r['price']:>10} | 4-hour {r['mood4']:13} {r['up4']:2d}/10 up | daily {r['moodd']:13} {r['upd']:2d}/10 up | {r['activity']:9} | {headline(r)}"
                  f"{'  (OLD PRICES)' if r['stale'] else ''}")
            for x in r["rules"]:
                print(f"            {x['rule']}: {x['text']}")
        print("  Changed: " + ("; ".join(changes) if changes else "nothing"))
        if any("-> BUY" in c for c in changes):
            print("\a", end="")
    tmp = OUT / "latest.tmp"
    tmp.write_text(page(rows, when, source, st["seen"], every), encoding="utf-8")
    try:
        tmp.replace(OUT / "latest.html")
    except PermissionError:                                        # the browser is reading it right now; the next check writes it
        pass
    if full and not offline:
        log = OUT / "log.csv"
        head = not log.exists()
        with open(log, "a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if head:
                w.writerow(["checked", "market", "bar", "price", "votes_up_4h", "votes_up_daily", "activity", "verdict"])
            w.writerows([when, r["sym"], r["bar"], r["price"], r["up4"], r["upd"], r["activity"], headline(r)] for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser(description="Read-only market analyst")
    ap.add_argument("--every", type=int, default=10, help="seconds between checks (at least 2)")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--csv", action="store_true", help="use the saved price files instead of MT5")
    ap.add_argument("--open", action="store_true", help="open the report in the browser")
    a = ap.parse_args()
    every, st = (0 if a.once else max(a.every, 2)), {}
    if not a.csv:
        with contextlib.redirect_stdout(io.StringIO()):
            cfg = load_config(str(ROOT / "config.yaml"))
        mc.connect(cfg.mt5)
    opened = False
    try:
        while True:
            t0 = time.time()
            try:
                check(a.csv, every, st)
                if a.open and not opened:
                    webbrowser.open((OUT / "latest.html").as_uri())
                    opened = True
            except mc.MT5Error as err:
                print(f"  MT5 hiccup: {err} - trying again at the next check")
            if not every:
                break
            time.sleep(max(1.0, every - (time.time() - t0)))
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        if not a.csv:
            mc.shutdown()


if __name__ == "__main__":
    main()
