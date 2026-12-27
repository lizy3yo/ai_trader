"""Data of the dashboard's "Trade by hand" page -> dashboard/static/byhand.json.

Needs results/round136/page.py (gold 15m tab: example trades and account test), results/round142/page.py (its months from 2015, after tools/round142.py m1), results/round142/guide.py (its skip examples), results/round153/page.py (the Bitcoin 1h tab), results/round154/page.py (the gold 1h crossover tab), results/round157/page.py (the Nasdaq 5m day trade tab), results/round143/variants.py and pulltypes.py (its three pullback types), results/round132 (tools/round132.py, then results/round132/page.py), results/round130 (tools/round130.py, then results/round130/months.py and frames.py), results/round129/examples.json and results/round126/months.csv.
"""
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
RISK = {"GOLD": 750, "BTCUSD": 250, "ETHUSD": 250}
MARKET = {"GOLD": "Gold 1h", "BTCUSD": "Bitcoin 4h", "ETHUSD": "Ethereum 4h"}


def day(s):
    t = pd.Timestamp(s)
    return f"{t:%B} {t.day}, {t.year}, {t.hour % 12 or 12}{f':{t.minute:02d}' if t.minute else ''}{'am' if t.hour < 12 else 'pm'}"


def money(v):
    return f"{'-' if v < 0 else '+'}${abs(v):,.0f}"


def table(d):
    t = d.pivot_table(index="y", columns="m", values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13))
    return [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in t.to_numpy()]


def kpis(months, wins, trades, streak, drop, exam, note):
    z = np.array([v or 0 for r in months.get("Y", months.get("G")) for v in r[:12]][:119])
    return [["Average month", money(z.mean()), f"{(z > 0).sum()} months up, {(z < 0).sum()} down", "up" if z.mean() > 0 else "down"], ["Middle month", money(np.median(z)), "Half were better, half worse", "up" if np.median(z) > 0 else "down"],
            ["Winning trades", f"{wins}%", f"{trades} trades since 2017"], ["Losses in a row", str(streak), "The longest run"], ["Worst drop", f"${drop:,}", "Limit on a $100K account: $10,000", "down" if drop > 10000 else ""], ["$100K 2 Step passed", exam, note]]


def cross_trade(e, name, why, tf="1h"):
    p, sl, tp, r, d = (float(e[k]) for k in ("p", "sl", "tp", "R", "d"))
    out = tp if r > 4 else sl
    how = "Price reached the target" if r > 4 else "Price came back and hit the stop"
    return dict(name=name, d=int(d), entry=p, stop=sl, target=tp, exit=out, r=r, cross=int(e["cr"]), sig=int(e["s"]), ent=int(e["s"]) + 1, out=int(e["o"]), lines=["20 EMA", "50 EMA"], c=[[float(v) for v in q] for q in e["c"]],
                text=f"Gold {tf}, {'buy' if d > 0 else 'sell'} on {day(e['tin'])} Manila. {why} {how} on {day(e['tout'])}: {money(r * RISK['GOLD'])} at $750 risk.")


def rule_trade(e, name, skip=False):
    """A trade of the user's rule: marks the candles that closed past the 20 line before the signal."""
    c, d, s = e["c"], int(e["d"]), int(e["s"])
    past = []
    for g in range(s - 1, -1, -1):
        if min(d * c[g][0], d * c[g][3]) > d * c[g][4]:
            break
        if d * c[g][3] <= d * c[g][4]:
            past.insert(0, g)
    early = "The crossover came earlier, before the first candle drawn here. " if e["cr"] < 0 else ""
    n, side = len(past), "below" if d > 0 else "above"
    assert (n > 1) == skip, (name, n)
    t = cross_trade(e, name, f"{early}Only 1 candle closed {side} the 20 line, then the next one closed back. The line held, so you take it." if not skip else "")
    if skip:
        t["text"] = (f"Gold 1h, {'buy' if d > 0 else 'sell'} signal on {day(e['tin'])} Manila. {n} candles had already closed {side} the 20 line, so the line did not hold and you skip it. "
                     f"This one would have {'won' if e['R'] > 0 else 'lost'} ({money(e['R'] * RISK['GOLD'])} at $750 risk): the rule also skips some winners.")
    return {**t, "past": past, "skip": skip}


def quarter_trades(ex):
    """Example trades of the gold 15m tab, each checked against the rules, and two signals the checks throw out."""
    out = []
    for k, e in ex.items():
        c, d, s = e["c"], int(e["d"]), int(e["s"])
        a, z = c[s - 1], c[s]
        assert d * (z[4] - z[5]) > 0 and d * (a[3] - a[0]) < 0 < d * (z[3] - z[0]), k                       # lines in order, pullback candle, signal candle
        assert min(d * a[0], d * a[3]) <= d * a[4] and min(d * a[0], d * a[3]) > d * a[5], k                # body into the zone, not past the 50
        assert (z[3] > a[1] if d > 0 else z[3] < a[2]), k                                                   # closes beyond the pullback candle's high / low
        if e["R"] > 4:
            assert (max(q[1] for q in c[s + 1:e["o"] + 1]) >= e["tp"] - .3 if d > 0 else min(q[2] for q in c[s + 1:e["o"] + 1]) <= e["tp"] + .6), k
        t = pd.Timestamp(e["tin"])
        good = 16 <= t.hour <= 22 or (t.hour == 15 and 3 <= t.month <= 11)
        assert good == (k != "wrong hours"), (k, e["tin"])
        side, act = ("below", "buy") if d > 0 else ("above", "sell")
        why = f"{'A red' if d > 0 else 'A green'} body came back into the zone, then a {'green' if d > 0 else 'red'} candle closed {'above' if d > 0 else 'below'} it. Both checks were fine."
        skip = k in ("wrong hours", "4h disagrees")
        r = cross_trade(e, {"wrong hours": "Skip: wrong hours", "4h disagrees": "Skip: 4h disagrees"}.get(k, f"{act.capitalize()}, {k.split()[1]}"), why, "15m")
        if skip:
            reason = f"It closed at {t.hour % 12 or 12}:{t.minute:02d}{'am' if t.hour < 12 else 'pm'} Manila, outside the trading hours" if k == "wrong hours" else f"On the 4h chart the 20 EMA was still {side} the 50 EMA"
            r["text"] = f"Gold 15m, {act} signal on {day(e['tin'])} Manila. The 15m chart looked right, but you skip it. {reason}. This one would have lost ({money(e['R'] * RISK['GOLD'])} at $750 risk). The checks also skip some winners."
        out.append({**r, "skip": skip})
    return out


def line_tab():
    """The Bitcoin 1h tab (round 153): the same entry on one line, the 50 simple moving average. Every example is checked again from the candles that are drawn."""
    q = json.loads((RES / "round153/page.json").read_text(encoding="utf-8"))
    m = [v for r in q["months"] for v in r[:12]][7:-1]                                       # August 2017 to November 2026
    skips = {"early": ("Skip: closed inside the wick", "The {green} candle did not close {above} the {red} candle's {high}. A {green} candle alone is not a signal."),
             "wick": ("Skip: only the wick touched", "Only the {red} candle's wick touched the 50 line, its body did not. The body has to reach the line."),
             "deep": ("Skip: body too far past the line", "A candle body went more than half an ATR {below} the 50 line, so the line is broken. Wait until a whole body is {above} the line again."),
             "four": ("Skip: 4h trend not with you", "The 1h chart looks right, but the 4h chart does not agree with a {act}: price has to be {above} the 200 EMA and the 20 EMA {above} the 50 EMA.")}
    trades = []
    for e in q["ex"]:
        c, d, k, i, r = e["c"], e["d"], e["k"], e["s"], e["R"]
        w = dict(zip(("red", "green", "above", "below", "high", "act"), ("red", "green", "above", "below", "high", "buy") if d > 0 else ("green", "red", "below", "above", "low", "sell")))
        a, z, body = c[i - 1], c[i], lambda v: min(d * v[0], d * v[3])
        far, near = (a[1] if d > 0 else -a[2]), (a[2] if d > 0 else -a[1])
        broke = [g for g in range(i + 1) if body(c[g]) < d * c[g][5] - .11]
        clear = [g for g in range(i - 1) if body(c[g]) > d * c[g][4] + .11]
        assert d * (a[3] - a[0]) < 0 < d * (z[3] - z[0]), (k, "colours")
        assert (body(a) <= d * a[4] + .11) == (k != "wick") and near <= d * a[4] + .11, (k, "touch")
        assert (d * z[3] > far) == (k != "early"), (k, "close")
        assert e["four"] == (k != "four"), (k, "4h")
        held = bool(clear) and (not broke or broke[-1] < clear[-1])
        assert held == (k != "deep"), (k, "line")
        skip, name, why = k != "take", f"{w['act'].capitalize()}, {'won' if r > 0 else 'lost'}", "A {red} body came back to the 50 line, then the next candle closed {above} its {high}."
        if skip:
            name, why = skips[k]
        end = f"{'Price reached the target' if r > 4 else 'Price came back and hit the stop'} on {day(e['tout'])}: {money(r * 750)} at $750 risk."
        if skip:
            v = q["stat"][k]
            end = f"This one would have {'won' if r > 0 else 'lost'} ({money(r * 750)} at $750 risk). All {v['n']} signals like it: {v['win']}% won, {money(v['avg'])} a trade on average, against {money(q['stat']['take']['avg'])} when every rule is fine."
        trades.append(dict(name=name, d=d, entry=e["p"], stop=e["sl"], target=e["tp"], exit=e["tp"] if r > 0 else e["sl"], r=r, cross=-1, sig=i, ent=i + 1, out=e["o"], lines=["50 simple moving average", "Limit for candle bodies: half an ATR past the line"], c=c, skip=skip,
                           text=f"Bitcoin 1h, {w['act']} {'signal ' if skip else ''}on {day(e['tin'])} Manila. {why.format(**w)} {end}"))
    steps = lambda act, up, dn, red, green, top, bot: [act, [f"4h chart: the last closed candle is {up} the 200 EMA, and the 20 EMA is {up} the 50 EMA.", f"1h chart: at least one whole candle body is {up} the 50 line.", f"Pullback: a {red} candle's body comes back to the line. A wick alone is not enough.",  # noqa: E731
                                                          f"No candle body may go more than half an ATR {dn} the line. If one does, wait for a new whole body {up} it.", f"The very next candle is {green} and closes {up} the {top} of the {red} candle's wick. {act} when it has closed."]]
    years = [r[12] for r in q["months"]]
    return dict(key="btc1h", name="50 line, Bitcoin 1h", good=False, badge="Demo only, not proven",
                verdict=f"Your same entry on Bitcoin: the 1h chart and one line, the 50 simple moving average, instead of the 20 and 50. It made money in {sum(v > 0 for v in years)} of the {len(years)} years of the test, and about 7 in 10 trades lose. It was picked from a very large number of tested versions, so part of the result can be luck. "
                        "The same rule was weak on Ethereum and did not work on the 15m or 30m chart. Signals can come at any hour, also while you sleep, so the bot catches more of them than you can by hand. Past results, not a promise.",
                kpis=[["Average month", money(sum(v or 0 for v in m) / len(m)), f"{sum((v or 0) > 0 for v in m)} months up, {sum((v or 0) < 0 for v in m)} down", "up"], ["Trades a year", f"About {q['n'] / len(m) * 12:.0f}", f"{sum(v is None for v in m)} of {len(m)} months had no trade"],
                      ["Winning trades", f"{q['wins']}%", f"{q['n']} trades since August 2017"], ["Losses in a row", str(q["streak"]), "The longest run"], ["Worst drop", f"${q['drop']:,}", "At $750 risk"], ["Years up", f"{sum(v > 0 for v in years)} of {len(years)}", "2017 starts in August"]],
                rules=[steps("Buy", "above", "below", "red", "green", "top", "bottom"), steps("Sell", "below", "above", "green", "red", "bottom", "top"),
                       ["Stop, target and exit", ["Stop on a buy: the signal candle's low minus 1 ATR (14). On a sell: its high plus 1 ATR.", "Target: 5 times the distance from your entry to the stop.", "Get out early when a 4h candle closes on the other side of the 4h 200 EMA, or after 30 days.", "One trade at a time."]],
                       ["When", ["Any hour, every day, also at weekends. Look when a 1h candle has closed.", "Your 4pm to 10:45pm hours are for gold only."]]],
                lines=dict(title="One line: the 50 simple moving average (SMA, not EMA)", head=["Candle", "At the 50 line"],
                           rows=[["Buy: red pullback body", [1, "Must reach it, and may go up to half an ATR below it"]], ["Sell: green pullback body", [1, "Must reach it, and may go up to half an ATR above it"]], ["Only the wick", [0, "Not enough, skip"]]],
                           note="Half an ATR is half of the ATR (14) number on your 1h chart. On the drawing below it is the second line."),
                trades=trades, months={"B": q["months"]}, count={"B": q["count"]}, views={"B": "Bitcoin"}, notes={"B": f"{q['n']} trades, {q['wins']}% won, {money(q['total'])} in total."}, first=2017,
                foot=["Backtest dollars at $750 risk, before any prop firm limits or profit share. Wins are capped at 5 times the risk. Covers August 2017 to November 2026. A trade counts in the month it opened.", " A dot means no trade opened that month."])


def gold_cross_tab():
    """The gold 1h crossover tab (round 154). Every example is checked again from the candles that are drawn."""
    q = json.loads((RES / "round154/page.json").read_text(encoding="utf-8"))
    a, b, trades = q["1.5"], q["2"], []
    m = [v for r in a["months"] for v in r[:12]][2:-1]                                       # March 2015 to November 2026
    for e in q["ex"]:
        c, d, i, r, k = e["c"], e["d"], e["s"], e["R"], e["k"]
        z, risk = e["c4"][-1], abs(e["p"] - e["sl"])
        assert d * (c[i][4] - c[i][5]) > -.11 and d * (c[i - 1][4] - c[i - 1][5]) < .11 and d * (c[i + 1][4] - c[i + 1][5]) > -.11, (k, "cross")
        agree = [d * (z[3] - z[6]) > 0, d * (z[4] - z[5]) > 0]
        assert sum(agree) == dict(take=2, mixed=1, against=0)[k], (k, agree)
        assert abs(abs(e["tp"] - e["p"]) - 1.5 * risk) < .2, (k, "target")
        past = c[i + 1:e["o"] + 1]
        assert (max(d * v[1 if d > 0 else 2] for v in past) >= d * e["tp"] - .7) if r > 0 else (min(d * v[2 if d > 0 else 1] for v in past) <= d * e["sl"] + .7), (k, "exit")
        act, up, trend = ("buy", "above", "down") if d > 0 else ("sell", "below", "up")
        skip = k != "take"
        name = {"against": "Skip: 4h says the opposite", "mixed": "Skip: 4h is mixed"}.get(k, f"{act.capitalize()}, {'won' if r > 0 else 'lost'}")
        text = f"Gold 1h, {act} {'signal ' if skip else ''}on {day(e['tin'])} Manila. The 20 EMA crossed {up} the 50 EMA"
        if skip:
            v = q["stat"][k]
            text += (f", but the 4h trend was {trend}. " if k == "against" else ", but on the 4h chart the price and the 20 and 50 lines did not agree. ")
            text += f"This one would have {'won' if r > 0 else 'lost'} ({money(r * 750)} at $750 risk). All {v['n']} signals like it: {v['win']}% won, {money(v['avg'])} a trade on average, against {money(q['stat']['take']['avg'])} when the 4h agrees."
        else:
            text += f" and the 4h trend agreed, so you {act} when the candle has closed. {'Price reached the target' if r > 0 else 'Price hit the stop'} on {day(e['tout'])}: {money(r * 750)} at $750 risk."
        trades.append(dict(name=name, d=d, entry=e["p"], stop=e["sl"], target=e["tp"], exit=e["tp"] if r > 0 else e["sl"], r=r, cross=None, tag="Crossover candle", sig=i, ent=i + 1, out=e["o"], lines=["20 EMA", "50 EMA"], c=c, c4=e["c4"], skip=skip, text=text))
    years = [r[12] for r in a["months"]]
    steps = lambda act, up: [act, [f"4h chart: the last closed candle is {up} the 200 EMA, and the 20 EMA is {up} the 50 EMA.", f"1h chart: the 20 EMA crosses {up} the 50 EMA.", f"Wait for that candle to close, then {act.lower()} right away. There is no pullback to wait for."]]  # noqa: E731
    note = lambda t, v: f"Target {t}: {v['n']} trades, {v['wins']}% won, {money(v['total'])} in total, worst drop ${v['drop']:,}."  # noqa: E731
    return dict(key="gold1hx", name="20/50 crossover, gold 1h", good=False, badge="Demo first, not proven",
                verdict=f"You enter on the crossover itself, not on a pullback. It wins more often than your 20/50 pullback ({a['wins']}% against 30%), but makes about half the money, because each win pays 1.5 times the risk instead of 5. It made money in {sum(v > 0 for v in years)} of the {len(years)} years of the test. "
                        "It was picked from about 19,000 tested versions, so part of the result can be luck, and it was weak on most other markets. Trade it with its own stop and target, not the ones of the pullback. Past results, not a promise.",
                kpis=[["Average month", money(sum(v or 0 for v in m) / len(m)), f"{sum((v or 0) > 0 for v in m)} months up, {sum((v or 0) < 0 for v in m)} down", "up"], ["Trades a year", f"About {a['n'] / len(m) * 12:.0f}", f"{sum(v is None for v in m)} of {len(m)} months had no trade"],
                      ["Winning trades", f"{a['wins']}%", f"{a['n']} trades since March 2015"], ["Losses in a row", str(a["streak"]), "The longest run"], ["Worst drop", f"${a['drop']:,}", "At $750 risk"], ["Years up", f"{sum(v > 0 for v in years)} of {len(years)}", "2015 starts in March"]],
                rules=[steps("Buy", "above"), steps("Sell", "below"),
                       ["Stop, target and exit", ["Stop: 3 ATR (14) of the 1h chart from your entry. Do not move it.", "Target: 1.5 times that distance.", "If neither is hit after 30 days, close the trade.", "One trade at a time."]],
                       ["Skip it when", ["The 4h trend points the other way.", "The 4h price and the 4h 20 and 50 lines do not agree.", "The 1h candle has not closed yet: the lines can still cross back.", "You are more than a few minutes late. An hour late, the worst drop in the test grew from about $6,700 to $12,300."]]],
                hours=dict(winter="7:00 AM to 11:00 PM", summer="6:00 AM to 10:00 PM", note="Look once an hour, when the 1h candle has just closed. The first look of the day is when gold opens again after its daily break. Trades that are already open keep running to their stop or target."),
                trades=trades, months={"T15": a["months"], "T2": b["months"]}, count={"T15": a["count"], "T2": b["count"]}, views={"T15": "Target 1:1.5", "T2": "Target 1:2"}, notes={"T15": note("1:1.5", a), "T2": note("1:2", b)}, first=2015,
                foot=["Backtest dollars at $750 risk, before any prop firm limits or profit share. The tiles above are for the 1:1.5 target. Covers March 2015 to November 2026. A trade counts in the month it opened.", " A dot means no trade opened that month."])


def push_tab():
    """The Nasdaq 5m day trade (round 157), with the numbers MT5 shows by hand. Every example is checked again from the candles that are drawn."""
    q = json.loads((RES / "round157/page.json").read_text(encoding="utf-8"))
    a, b, st, trades = q["hand"], q["bot"], q["stat"], []
    m = [v or 0 for r in a["months"] for v in r[:12]][10:-1]                                 # November 2016 to November 2026
    for e in q["ex"]:
        c, d, i, r, k = e["c"], e["d"], e["s"], e["R"], e["k"]
        line, far = e["day_open"] + d * e["push"], lambda v: d * (v[1] if d > 0 else v[2])  # noqa: E731
        assert abs(c[i][4] - line) < .3 and abs(c[e["open"]][0] - e["day_open"]) < .11 and abs(abs(e["p"] - e["sl"]) - 2 * e["atr5"]) < .3, (k, e["tin"], "numbers")
        assert (d * c[i][3] >= d * line - .11) == (k != "wick") and far(c[i]) >= d * line - .11, (k, e["tin"], "push candle")
        assert all(abs(v[3] - e["day_open"]) < e["push"] + .11 for v in c[e["open"]:i]), (k, e["tin"], "first one")
        t = pd.Timestamp(e["tin"])
        assert (t.hour * 60 + t.minute > (150 if 3 < t.month < 11 else 210) and t.hour < 5) == (k == "late"), (k, t)
        skip, act, side = k != "take", "buy" if d > 0 else "sell", "above" if d > 0 else "below"
        name = {"wick": "Skip: only the wick", "late": "Skip: too late"}.get(k, f"{act.capitalize()}, {'target hit' if r >= 5 else 'stopped' if r < -.99 else 'closed at the end'}")
        text = f"Nasdaq 5m, {act} {'signal ' if skip else ''}on {day(e['tin'])} Manila. "
        if not skip:
            text += (f"The market opened at {e['day_open']:,.0f}. The daily ATR was {e['atr1']:,.0f}, so the push line was {e['push']:,.0f} points {side} the open. This candle closed past it. Stop: 2 x {e['atr5']:,.0f} points. "
                     f"{'Price reached the target' if r >= 5 else 'Price came back and hit the stop' if r < -.99 else 'Neither the stop nor the target was hit, so it was closed at the end of the session'} on {day(e['tout'])}: {money(r * 750)} at $750 risk.")
        else:
            text += "Only the candle's wick went past the push line, it closed back inside. Wait for a close. " if k == "wick" else "The first close past the push line came after the last entry time. "
            v = st[k]
            text += f"This one would have {'won' if r > 0 else 'lost'} ({money(r * 750)} at $750 risk). All {v['n']:,} signals like it: {v['win']}% won, {money(v['avg'])} a trade on average, against {money(st['take']['avg'])} when every rule is fine."
        trades.append(dict(name=name, d=d, entry=e["p"], stop=e["sl"], target=e["tp"], exit=e["out"], r=r, cross=None, tag="Push candle", sig=i, ent=i + 1, out=e["o"], lines=["Push line", "Price when New York opened"], c=c, skip=skip, text=text))
    late = [v or 0 for r in a["months"][9:] for v in r[:12]][:-1]
    years = [r[12] for r in a["months"]]
    note = lambda t, v: f"{t}: {v['n']:,} trades, {v['wins']}% won, {money(v['total'])} in total, worst drop ${v['drop']:,}."  # noqa: E731
    steps = lambda act, up: [act, [f"Wait for the first 5m candle that closes {up} the {'upper' if up == 'above' else 'lower'} line. A wick past the line is not enough.", f"{act} as soon as it has closed. There is no pullback to wait for.", "Only the first candle that closes past either line counts. One trade a night."]]  # noqa: E731
    return dict(key="push5m", name="First push, Nasdaq 5m", good=False, badge="Demo first",
                verdict=f"A day trade: join the first strong push after New York opens and close it the same night. It made money in all {sum(v > 0 for v in years)} calendar years of the test, but it has earned less lately, and about 6 in 10 trades lose. "
                        "It only worked on the Nasdaq (US100). You have to sit there from 10:30 PM and close the trade before 5 AM, so it suits the bot better. It is close to your US100 Breakout bot: both often take the same side on the same night. Past results, not a promise.",
                kpis=[["Average month since 2025", money(sum(late) / len(late)), f"{money(sum(m) / len(m))} over the whole test", "up"], ["Trades a month", f"About {a['n'] / len(m):.0f}", f"{sum(v > 0 for v in m)} months up, {sum(v < 0 for v in m)} down"],
                      ["Winning trades", f"{a['wins']}%", f"{a['n']:,} trades since November 2016"], ["Losses in a row", str(a["streak"]), "The longest run"], ["Worst drop", f"${a['drop']:,}", "At $750 risk. Limit on a $100K account: $10,000", "down"], ["Years up", f"{sum(v > 0 for v in years)} of {len(years)}", "2016 is only two months"]],
                rules=[["Before you trade (US100, 5m chart)", ["Open the daily chart (D1) and read ATR (14) on yesterday's candle. Take 30% of it: that is your push distance.", "Write down the price when New York opens: 10:30 PM Manila, 9:30 PM in the US summer.", "Draw two lines: the open plus the push distance, and the open minus the push distance."]],
                       steps("Buy", "above"), steps("Sell", "below"),
                       ["Stop, target and exit", ["Stop: 2 ATR (14) of the 5m chart from your entry. Do not move it.", "Target: 5 times that distance.", "If neither is hit, close it 5 minutes before New York closes: 4:55 AM Manila, 3:55 AM in the US summer. Never hold it over the day.", "No trades on US stock market holidays and half days."]]],
                hours=dict(winter="10:35 PM to 3:30 AM", summer="9:35 PM to 2:30 AM", market="First push", night=True, closed=q["closed"],
                           note="The push candle must close inside these hours. The dates are the evening the session starts. Close the trade at 4:55 AM (3:55 AM in the US summer) if it is still open."),
                trades=trades, months={"H": a["months"], "B": b["months"]}, count={"H": a["count"], "B": b["count"]}, views={"H": "By hand", "B": "The bot"}, notes={"H": note("The rules above", a), "B": note("The bot", b)}, first=2016,
                foot=["Backtest dollars at $750 risk, before any prop firm limits or profit share. The tiles above are for the rules by hand. The bot measures the push from the New York session only (35% of its average range), so its trades differ a little. Covers November 2016 to November 2026.", " A dot means no trade that month."])


def break_trade(e, name):
    s, win = e["sym"], e["R"] > 0
    exit_ = e["entry"] + e["R"] * (e["entry"] - e["stop"])
    why = "The candle closed above the highest price of the last 360 candles." if s == "GOLD" else "The candle closed above the breakout line."
    how = "Price hit the stop" if not win else "Price reached the target" if e["target"] else "It was held until a 4h candle closed under the 24 EMA,"
    return dict(name=name, d=1, entry=e["entry"], stop=e["stop"], target=e["target"], exit=exit_, r=e["R"], cross=None, sig=e["sig"], ent=e["ent"], out=e["out"], lines=["Highest price of the last 360 candles", "400 EMA (can be off the chart)"] if s == "GOLD" else ["Breakout line: 24 EMA + 2 ATR", "24 EMA"],
                c=e["c"], text=f"{MARKET[s]}, buy on {day(e['manila'])} Manila. {why} {how} on {day(e['manila_out'])}: {money(e['R'] * RISK[s])} at ${RISK[s]} risk.")


def frame(tf, f):
    """One chart size of the crossover: tiles, example trades, months and its row in the comparison."""
    why = {1: "A red body touched the zone, then a green candle closed above it.", -1: "A green body touched the zone, then a red candle closed below it."}
    k = kpis(f["months"], f["wins"], f"{f['n']:,}", f["streak"], f["drop"], " to ".join(str(v) for v in sorted(set(f["passed"]))) + "%", "At this risk, within 24 months")
    ts = [cross_trade(e, f"{'Buy' if e['d'] > 0 else 'Sell'}, {'won' if e['R'] > 0 else 'lost'}", why[e["d"]], tf) for e in f["ex"] if e]
    return dict(kpis=k, trades=ts, months=f["months"], row=[f"{f['n'] / 119:.0f}", k[2][1], k[0][1], k[1][1], k[4][1], k[5][1]])


# "Take it or skip it" of the gold 15m tab: chip, why (the words in {} differ for buys and sells), label on the chart, broken line of the checklist
SKIPS = {
    "zone": ("Only the wick touched", "The {red} candle's wick touched the 20 line, but its body stayed {above} it. The body has to come into the zone between the two lines.", "Only the wick", 3),
    "hold": ("Body went past the 50", "Before the signal, a candle body went {below} the 50 line. The zone is broken, so this crossover is finished. Wait for a new crossover.", "Body past the 50", 4),
    "early": ("No close {above}", "The {green} candle did not close {above} the {red} candle's {high}. A {green} candle alone is not a signal.", "Did not close {above}", 5),
    "late": ("One candle too late", "The candle right after the pullback did not close {above} its {high}. The second one did, but only the very next candle counts.", "Second candle", 5),
    "cross": ("No crossover yet", "The 20 line was still {below} the 50 line on the 15m chart. Wait for the crossover first, then for a new pullback.", "Lines not crossed", 2),
    "hours": ("Wrong hours", "The 15m chart looks right, but the entry candle closed at {time} Manila. That is outside 4pm to 10:45pm (3pm to 9:45pm in US summer time).", None, 6),
    "four": ("4h 20/50 disagree", "The 15m chart looks right, but on the 4h chart the 20 line was {below} the 50 line. Look at the 4h chart below.", None, 1),
    "trend": ("Wrong side of the 4h 200", "The 15m chart looks right, but the last closed 4h candle was {below} the 4h 200 EMA, so you may not {act}. Look at the 4h chart below.", None, 0),
}


# the three places where the pullback candle may land (round 143): short name, what the chart shows
TYPES = {
    "cross20": ("Crosses the 20", "The {red} candle's body crossed the 20 line."),
    "between": ("Between the lines", "The {red} candle's whole body is between the two lines, and its wick did not reach the 50. That is still a good pullback."),
    "wick50": ("Wick at the 50", "The {red} candle's wick reached the 50 line, but its body held. A wick may go past the 50, a body may not."),
}


def guide():
    """Real signals to take and to skip, for buys and sells. Each is checked again here from the candles that are drawn."""
    g = json.loads((RES / "round142/guide.json").read_text(encoding="utf-8"))
    good = json.loads((RES / "round143/types.json").read_text(encoding="utf-8"))
    out = {}
    for side, ex in g["ex"].items():
        ex = {**ex, "take": good[side]}
        d = 1 if side == "buy" else -1
        w = dict(zip(("red", "green", "above", "below", "high", "act"), ("red", "green", "above", "below", "high", "buy") if d > 0 else ("green", "red", "below", "above", "low", "sell")))
        items = []
        for k, es in ex.items():
            for e in es:
                c, s, t, q = e["c"], e["s"], pd.Timestamp(e["tin"]), e["c4"][-1]
                win, skip = e["R"] > 0, k != "take"
                a, z = c[s - 1], c[s]
                near = lambda x, y: abs(x - y) < .11  # noqa: E731                      # prices are rounded to 0.1
                body = lambda r: min(d * r[0], d * r[3])  # noqa: E731
                far = lambda r: d * (r[1] if d > 0 else r[2])  # noqa: E731
                same = lambda got, x, y, want: near(x, y) or got == want  # noqa: E731
                assert same(d * q[3] > d * q[6], q[3], q[6], k != "trend") and same(d * q[4] > d * q[5], q[4], q[5], k != "four"), (side, k, "4h")
                assert same(d * z[4] > d * z[5], z[4], z[5], k != "cross"), (side, k, "lines")
                clock = t.hour * 60 + t.minute
                assert ((960 <= clock <= 1365) or (900 <= clock <= 1305 and 3 <= t.month <= 11)) == (k != "hours"), (side, k, t)
                if k != "late":
                    assert same(body(a) <= d * a[4], body(a), d * a[4], k != "zone") and same(d * z[3] > far(a), d * z[3], far(a), k != "early"), (side, k, "pullback")
                else:
                    assert d * a[3] <= far(c[s - 2]) + .11 and d * z[3] > far(c[s - 2]) - .11 and body(c[s - 2]) <= d * c[s - 2][4] + .11, (side, k)
                if k != "cross":
                    broke = [i for i in range(max(e["cr"] + 1, 0), s) if body(c[i]) < d * c[i][5] - .11]
                    assert bool(broke) == (k == "hold"), (side, k, broke)
                if not skip:
                    top, low = max(d * a[0], d * a[3]), d * (a[2] if d > 0 else a[1])
                    kind = e["type"]
                    assert same(low <= d * a[5], low, d * a[5], kind == "wick50") and (kind == "wick50" or same(top >= d * a[4], top, d * a[4], kind == "cross20")), (side, kind, e["tin"])
                    assert body(a) >= d * a[5] - .11, (side, kind)
                name, why, label, bad = SKIPS.get(k, (f"{TYPES[e['type']][0]}, {'won' if win else 'lost'}", TYPES[e["type"]][1] + " No body went past the 50, and the very next candle closed {above} the {red} candle's {high}.", None, None) if not skip else None)
                fill = {**w, "time": f"{t.hour % 12 or 12}:{t.minute:02d}{'am' if t.hour < 12 else 'pm'}"}
                marks = [None if k == "cross" and i in (3, 4) else i != bad for i in range(7)]
                end = f"{'It reached the target' if win else 'It hit the stop'} on {day(e['tout'])}: {money(e['R'] * RISK['GOLD'])} at $750 risk."
                if skip:
                    end = f"If you had taken it anyway: {'it would have won' if win else 'it would have lost'} ({money(e['R'] * RISK['GOLD'])} at $750 risk). " + ("Skipped signals sometimes win. You skip them because as a group they earn much less." if win else "")
                items.append(dict(name=name.format(**fill), take=not skip, why=why.format(**fill), text=f"Gold 15m, {w['act']} signal on {day(e['tin'])} Manila. {end}".strip(), checks=marks, label=label and label.format(**fill), mark=e["mark"], back=2 if k == "late" else 1, c4=e["c4"],
                                  d=d, entry=e["p"], stop=e["sl"], target=e["tp"], exit=e["tp"] if win else e["sl"], r=e["R"], cross=e["cr"], sig=s, ent=s + 1, out=e["o"], lines=["20 EMA", "50 EMA"], c=c, skip=skip))
        rules = ["The last closed 4h candle is {above} the 4h 200 EMA", "On the 4h chart the 20 line is {above} the 50 line", "On the 15m chart the 20 line has crossed {above} the 50 line", "A {red} candle's body came into the zone (a wick is not enough)", "No candle body went {below} the 50 line",
                 "The very next candle is {green} and closed {above} the {red} candle's {high}", "The entry candle closed inside the trading hours"]
        out[side] = dict(items=sorted(items, key=lambda i: not i["take"]), rules=[r.format(**w) for r in rules])
    v = json.loads((RES / "round143/variants.json").read_text(encoding="utf-8"))
    out["types"] = [[n, v[k]["n"], v[k]["wins"], v[k]["avg"], v[k]["total"]] for k, n in [("all", "All together")] + [(k, t[0]) for k, t in TYPES.items()]]
    st = g["stat"]
    out["stats"] = [["Every rule is fine", st["take"]["n"], st["take"]["win"], st["take"]["avg"]]] + [[SKIPS[k][0].format(above="above / below"), st[k]["n"], st[k]["win"], st[k]["avg"]] for k in SKIPS]
    return out


def main():
    m = pd.read_csv(RES / "round126/months.csv")
    m["usd"] = m["sum"] * m.sym.map(RISK)
    brk = {"Y": table(m), **{s[0]: table(g) for s, g in m.groupby("sym")}}
    crs = json.loads((RES / "round130/months750.json").read_text())
    ex = pickle.load(open(RES / "round130/examples.pkl", "rb"))
    ex = {e["tin"]: e for e in ex}
    b = json.loads((RES / "round129/examples.json").read_text())
    fr = json.loads((RES / "round130/frames.json").read_text())
    assert fr["1h"]["months"] == crs
    you = json.loads((RES / "round132/page.json").read_text())
    ye = {e["tin"]: e for e in you["ex"]}
    sell = next(e for e in you["ex"][::-1] if e["d"] < 0 and e["R"] > 4)
    ps = sorted(v[0] for k, v in you["exam"].items() if k.startswith("750"))
    q15 = json.loads((RES / "round136/page.json").read_text(encoding="utf-8"))
    assert all(f == 0 for _, f in q15["exam"])
    pq = sorted(v for v, _ in q15["exam"])
    all15 = json.loads((RES / "round142/page.json").read_text(encoding="utf-8"))         # March 2015 to November 2026
    kinds = json.loads((RES / "round143/variants.json").read_text(encoding="utf-8"))
    assert kinds["all"]["months"] == all15["months"] and kinds["all"]["count"] == all15["count"]
    m15 = [v for r in all15["months"] for v in r[:12]][2:-1]
    up, dn, quiet15 = sum((v or 0) > 0 for v in m15), sum((v or 0) < 0 for v in m15), sum(v is None for v in m15)
    k15 = kpis({"G": q15["months"]}, all15["wins"], all15["n"], all15["streak"], all15["drop"], f"{pq[0]} to {pq[1]}%", "Accounts started since 2017. None broke the limits, most of the rest were too slow")
    k15[0] = ["Average month", money(sum(v or 0 for v in m15) / len(m15)), f"{up} months up, {dn} down", "up"]
    k15[1] = ["Trades a year", f"About {all15['n'] / len(m15) * 12:.0f}", f"{quiet15} of {len(m15)} months had no trade"]
    k15[2][2] = f"{all15['n']} trades since March 2015"
    data = [
        dict(key="m15", name="20/50, gold 15m + 2 checks", good=False, badge="Try on demo first",
             verdict="Your 20/50 pullback on the gold 15m chart, taken only between 4pm and 10:45pm Manila and only when the 4h 20 and 50 EMAs agree. The entry candle only has to close above (or below) the last candle, it does not have to cover it. It made money in 11 of the 12 years of the test and lost a little in 2023, and about 7 in 10 trades lose. The rule was picked on 2017 to 2026, "
                     "and it also made money on 2015 and 2016, which it had never seen. That is a good sign, not proof: it was only 30 trades. It did not work on Bitcoin. Past results, not a promise.",
             kpis=k15,
             rules=[["The two checks (both must be yes)", ["Hours: the 15m entry candle closes inside the hours in the table below (Philippine time).", "4h chart: for a buy the 20 EMA is above the 50 EMA. For a sell it is below."]],
                    ["Buy", ["The last closed 4h candle is above the 4h 200 EMA.", "On the 15m chart the 20 EMA has crossed above the 50 EMA.", "Price moves away first: at least one whole candle body is above the 20 line.", "Pullback: a red candle closes at or below the 20 line. Its body must reach the line, a wick alone is not enough.", "No candle body since the crossover may go below the 50 line, not even partly. A wick may.",
                             "The very next candle closes above the top of the red candle's wick, not just its body. Buy when it has closed."]],
                    ["Sell", ["The last closed 4h candle is below the 4h 200 EMA.", "On the 15m chart the 20 EMA has crossed below the 50 EMA.", "Price moves away first: at least one whole candle body is below the 20 line.", "Pullback: a green candle closes at or above the 20 line. Its body must reach the line, a wick alone is not enough.", "No candle body since the crossover may go above the 50 line, not even partly. A wick may.",
                              "The very next candle closes below the bottom of the green candle's wick, not just its body. Sell when it has closed."]],
                    ["Stop, target and exit", ["Stop on a buy: the signal candle's low minus 1 ATR (14). On a sell: its high plus 1 ATR.", "Target: 5 times the distance from your entry to the stop.", "Get out early when a 4h candle closes on the other side of the 4h 200 EMA, or after 30 days.", "One trade at a time."]]],
             lines=dict(title="The 20 is the door, the 50 is the wall", head=["Candle", "At the 20 line", "At the 50 line"],
                        rows=[["Buy: red pullback body", [1, "Must reach it, and may close below it"], [0, "May not go below it, not even partly"]], ["Sell: green pullback body", [1, "Must reach it, and may close above it"], [0, "May not go above it, not even partly"]],
                              ["Only the wick", [0, "Not enough, skip"], [1, "May go past it"]]],
                        note="The 50 line counts for every candle since the crossover. Once a body has gone past it, the setup is finished: wait for a new crossover."),
             trades=quarter_trades(q15["ex"]), months={"G": all15["months"], **{k: kinds[k]["months"] for k in TYPES}}, count={"G": all15["count"], **{k: kinds[k]["count"] for k in TYPES}},
             views={"G": "All", **{k: t[0] for k, t in TYPES.items()}}, notes={k: f"{kinds[q]['n']} trades, {kinds[q]['wins']}% won, {money(kinds[q]['total'])} in total." for k, q in [("G", "all")] + [(k, k) for k in TYPES]}, first=all15["first"], covers="March 2015 to November 2026", guide=guide()),
        dict(key="yours", name="20/50, your rule (gold 1h)", good=False, badge="Promising, few trades",
             verdict="Your 20/50 crossover with your extra rule: skip the trade when the 20 line did not hold. Gold on the 1h chart only, because the rule made Bitcoin and Ethereum worse. In the test it won more often and had smaller drops than the old rule on gold, but it gives only "
                     "about 7 trades a year and more than half of the profit came from 2020. Past results, not a promise.",
             kpis=kpis({"Y": you["months"]}, you["wins"], you["n"], you["streak"], you["drop"], f"{ps[0]} to {ps[1]}%", "None broke the limits, most were too slow"),
             rules=[["Sell", ["The last closed 4h candle is below the 4h 200 EMA.", "On the 1h chart the 20 EMA has crossed below the 50 EMA.", "Price moves away first: at least one whole candle body is below the 20 line.", "A green candle comes back up and closes above the 20 line. No body may go above the 50 line.",
                             "The very next candle is red, covers the green body, closes below the green candle's low and closes back below the 20 line. Sell when it has closed."]],
                    ["Buy", ["The last closed 4h candle is above the 4h 200 EMA.", "On the 1h chart the 20 EMA has crossed above the 50 EMA.", "Price moves away first: at least one whole candle body is above the 20 line.", "A red candle comes back down and closes below the 20 line. No body may go below the 50 line.",
                            "The very next candle is green, covers the red body, closes above the red candle's high and closes back above the 20 line. Buy when it has closed."]],
                    ["Your rule: when to skip", ["Before the signal, count the candles that closed on the wrong side of the 20 line in this pullback.", "One is fine. Two or more: the line did not hold, so skip it.", "Skip it too if the signal candle does not close back on the right side of the 20 line."]],
                    ["Stop, target and exit", ["Stop on a sell: the signal candle's high plus 1 ATR (14). On a buy: its low minus 1 ATR.", "Target: 5 times the distance from your entry to the stop.", "Get out early when a 4h candle closes on the other side of the 4h 200 EMA, or after 30 days.", "One trade at a time."]]],
             trades=[rule_trade(ye["2026-01-20 10:00"], "Buy, won"), rule_trade(sell, "Sell, won"), rule_trade(ye["2026-09-04 16:00"], "Buy, lost"), rule_trade(ye["2026-04-13 17:00"], "Sell, lost"), rule_trade(ex["2026-11-11 18:00"], "Skipped", True)],
             months={"G": you["months"]}),
        dict(key="cross", name="20/50, old rule", good=False, badge="Did not pass",
             verdict="Your crossover idea without the skip rule. On the 1h chart it made money in the backtest, but most of it came from a few big crypto winners. At this risk, 83 to 99% of the tested $100K accounts broke the firm's limits. At the best size found inside the limits ($500 gold, $100 crypto) only 4 to 33% passed. The 5m, 15m and 30m charts had much bigger drops.",
             kpis=kpis(crs, 15, 492, 30, 20894, "1 to 12%", "At this risk, within 24 months"),
             rules=[["Sell (gold, Bitcoin, Ethereum)", ["The last closed 4h candle is below the 4h 200 EMA.", "On your entry chart (1h, or the size picked below) the 20 EMA has crossed below the 50 EMA.", "Price first moves away: at least one whole candle body is below the 20 EMA.",
                                                              "Then it pulls back: a green candle's body reaches the zone between the two lines. No body may go above the 50 EMA.", "The very next candle is red, covers the green body and closes below the green candle's low. Sell when it has closed."]],
                    ["Buy", ["The same, upside down: 4h price above the 4h 200 EMA, and the 20 EMA crosses above the 50.", "A red candle's body dips into the zone, and no body goes below the 50 EMA.", "The very next candle is green, covers the red body and closes above the red candle's high. Buy when it has closed."]],
                    ["Stop and exit", ["Stop on a sell: the signal candle's high plus 1 ATR (14). On a buy: its low minus 1 ATR.", "Gold target: 5 times the risk.", "Bitcoin and Ethereum: no target.", "Get out of any trade when a 4h candle closes on the other side of the 4h 200 EMA, or after 30 days."]]],
             trades=[cross_trade(ex["2026-09-11 16:00"], "Sell, lost", "A green body in the zone, then a red candle that closed below it. This one looks most like the chart you sent."),
                     cross_trade(ex["2026-11-11 18:00"], "Sell, won", "The pullback body sat in the zone, then a red candle closed below it."),
                     cross_trade(ex["2026-01-20 10:00"], "Buy, won", "A red body touched the zone, then a green candle closed above it.")], months=crs, frames={tf: frame(tf, f) for tf, f in fr.items()}),
        dict(key="breakout", name="Breakout setups", good=True, badge="Best by-hand test",
             verdict="The strongest of the three, and where the earlier $100K month tables came from. It only buys. In the test 79 to 97% of the $100K accounts passed and none broke the limits, but the worst drop came close to the $10,000 limit. These are past results, not a promise.",
             kpis=kpis(brk, 41, 588, 12, 9401, "79 to 97%", "At this risk, within 24 months"),
             rules=[["Gold (1h chart)", ["The 1h candle closes above the highest price of the last 360 candles.", "It also closes above the 400 EMA.", "Buy when it has closed. Check each hour from 3pm to 11pm Manila (from 2pm in the US summer).", "Stop: 2 ATR (14) below the entry.", "Target: 5 ATR above the entry."]],
                    ["Bitcoin and Ethereum (4h chart)", ["The 4h candle closes above the 24 EMA plus 2 ATR (24), and the candle before it did not.", "Buy when it has closed. Check at 6am, 10am, 2pm, 6pm and 10pm Manila (9am, 1pm, 5pm and 9pm in the US summer).", "Stop: 2 ATR below the entry.", "No target. Get out when a 4h candle closes below the 24 EMA."]]],
             trades=[break_trade(b["GOLD win 2026-08-05 03:00"], "Gold, won"), break_trade(b["GOLD loss 2026-03-02 03:00"], "Gold, lost"), break_trade(b["BTCUSD win 2025-07-09 21:00"], "Bitcoin, won"), break_trade(b["BTCUSD loss 2026-07-21 05:00"], "Bitcoin, lost")], months=brk),
    ]
    quiet = sum(v is None for r in you["months"] for v in r[:12]) - 1                                # December 2026 is not in the test
    yours, old, brk_tab = data[1:]
    yours["kpis"][1] = ["Trades a year", f"About {you['n'] / 9.9:.0f}", f"{quiet} of 119 months had no trade"]
    old["frames"]["1h"]["trades"] = old["trades"]
    for k in ("kpis", "trades", "months"):
        del old[k]                                                      # the page reads them per chart size
    data.insert(1, btc := line_tab())
    data.insert(1, gx := gold_cross_tab())
    data.insert(3, psh := push_tab())
    out = ROOT / "dashboard/static/byhand.json"
    out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(out.stat().st_size // 1024, "KB")
    for s in [{"name": f"crossover {tf}", **f} for tf, f in old["frames"].items()] + [data[0], gx, btc, psh, yours, brk_tab]:
        print(s["name"], [k[:3] for k in s["kpis"]], "total", sum(r[12] for r in next(iter(s["months"].values()))))
        for t in s["trades"]:
            print("  ", t["text"])


if __name__ == "__main__":
    main()
