"""'Learn How to Claude AI trading' EA (video the user sent, 2026-11-13) on REAL ticks.

The video has no voice: an MT5 EA in the Strategy Tester on XAUUSD M5 turns $50
into ~$5,493 in one week (29 Jun - 6 Jul 2026). Its on-screen panel shows the
settings, which define the rules tested here (pre-registered):
  ENTRY GAP 300 pts  a pending BUY STOP 300 points above the lowest ask since the
                     last trade and a SELL STOP 300 points below the highest bid
                     (both trail price; the first one hit opens the trade, the
                     other is cancelled). Matches the chart: pending orders sit
                     <= 300 pts away and switch between buy stop / sell stop.
  STOP INIT/TRAIL    initial stop 500 pts, trailing stop 50 pts behind the best
  500/50 pts         price.  TRAIL_NOW: trailing from the first tick.
                     TRAIL_AFTER: trailing starts once 50 pts in profit.
  LOT SIZE           0.01 lot per $100 of balance (panel: $62 -> 0.01,
                     $653 -> 0.07, $5,425 -> 0.54) = ~41x leverage on gold.
  SPREAD 5-10 pts    the video's tester spread. REAL: the ticks' own bid/ask.
                     VIDEO: ask forced to bid + 5 points (gold only), to see if
                     the video's result comes from that spread.
Other markets: the same distances as a % of price (gold 300 pts = 0.073%,
50 pts = 0.012%, 500 pts = 0.122% at ~$4,100) and the same 41x leverage.
Every fill is at the real tick price that triggers it (bid for sells/long
exits, ask for buys/short exits), so slippage through a level is included.
Start balance $50, compounding, like the video.

Usage: python tools/tick_scalper_test.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

GOLD_REF = 4100.0
GAP_F, TRAIL_F, SL_F = 3.00 / GOLD_REF, 0.50 / GOLD_REF, 5.00 / GOLD_REF
LEVER = 41.0
MARKETS = ["GOLD", "BTCUSD", "US500Cash", "EURUSD", "GBPUSD", "USDJPY", "USDCHF",
           "USDCAD", "AUDUSD", "NZDUSD"]


def load_ticks(sym: str, days: list[str] | None = None):
    files = sorted(Path("data/ticks").glob(f"{sym.lower()}_*.npz"))
    if days:
        files = [f for f in files if f.stem.split("_")[-1] in days]
    if not files:
        return None
    parts = [np.load(f) for f in files]
    bid = np.concatenate([p["bid"] for p in parts])
    ask = np.concatenate([p["ask"] for p in parts])
    ok = (bid > 0) & (ask >= bid)
    return bid[ok], ask[ok], len(files)


def simulate(bid, ask, trail_after: bool, start=50.0):
    """Returns per-trade gross move fraction and cost fraction, plus the
    compounding balance path at 41x leverage."""
    px = float(bid[0])
    gap, trail, sl0 = GAP_F * px, TRAIL_F * px, SL_F * px
    low_ask, high_bid = ask[0], bid[0]
    pos, entry, best, sl = 0, 0.0, 0.0, 0.0
    trades = []                                   # (net return fraction, spread fraction)
    bal = start
    path = [bal]
    for i in range(1, len(bid)):
        b, a = bid[i], ask[i]
        if pos == 0:
            if a < low_ask:
                low_ask = a
            if b > high_bid:
                high_bid = b
            if a >= low_ask + gap:                # buy stop hit
                pos, entry, best = 1, a, b
                sl = entry - sl0
                sp_cost = a - b
            elif b <= high_bid - gap:             # sell stop hit
                pos, entry, best = -1, b, a
                sl = entry + sl0
                sp_cost = a - b
            continue
        if pos == 1:
            if b > best:
                best = b
            if not trail_after or best - entry >= trail:
                sl = max(sl, best - trail)
            if b <= sl:
                r = (b - entry) / entry
                trades.append((r, sp_cost / entry))
                bal = max(bal * (1 + LEVER * r), 0.0)
                path.append(bal)
                pos, low_ask, high_bid = 0, a, b
                gap, trail, sl0 = GAP_F * b, TRAIL_F * b, SL_F * b
        else:
            if a < best:
                best = a
            if not trail_after or entry - best >= trail:
                sl = min(sl, best + trail)
            if a >= sl:
                r = (entry - a) / entry
                trades.append((r, sp_cost / entry))
                bal = max(bal * (1 + LEVER * r), 0.0)
                path.append(bal)
                pos, low_ask, high_bid = 0, a, b
                gap, trail, sl0 = GAP_F * a, TRAIL_F * a, SL_F * a
        if bal <= 0:
            break
    return np.array(trades).reshape(-1, 2), np.array(path)


def synthetic_from_m1(path: str, start: str, end: str, step_pts: float = 0.10):
    """Fake ticks built from M1 bars the way a tester's generated-tick mode
    does: open -> (high, low in the likelier order) -> close, a smooth line of
    small steps inside each minute. Real markets jump and flicker; this path
    never does."""
    import pandas as pd
    d = pd.read_csv(path, parse_dates=["time"])
    d = d[(d.time >= start) & (d.time < end)]
    out = []
    for o, h, l, c in d[["open", "high", "low", "close"]].to_numpy():
        pts = [o, l, h, c] if c >= o else [o, h, l, c]
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(int(abs(b - a) / step_pts), 1)
            out.append(np.linspace(a, b, n, endpoint=False))
        out.append(np.array([c]))
    return np.concatenate(out)


def line(name, tr, path, ndays):
    if len(tr) == 0:
        return f"   {name:<34} no trades"
    r = tr[:, 0]
    peak = np.maximum.accumulate(path)
    dd = float(((peak - path) / peak).max()) * 100
    return (f"   {name:<34} {len(tr):>5} trades ({len(tr)/max(ndays,1):.0f}/day)  win {100*(r>0).mean():3.0f}%  "
            f"avg {1e4*r.mean():+6.2f} bp/trade (spread {1e4*tr[:,1].mean():.2f} bp)  "
            f"$50 -> ${path[-1]:,.2f}  max DD {dd:.0f}%")


def main() -> None:
    out = ["VIDEO EA on REAL MT5 ticks (bid/ask), $50 start, 0.01 lot per $100 (41x)\n"]
    video_days = ["20260629", "20260630", "20260701", "20260702", "20260703", "20260706"]
    g = load_ticks("GOLD", video_days)
    if g is not None:
        bid, ask, nd = g
        out.append(f"== GOLD, the video's own week ({nd} days, real median spread {np.median(ask-bid)/0.01:.0f} pts)")
        for ta in (False, True):
            tag = "trail after +50" if ta else "trail from entry"
            tr, path = simulate(bid, ask, ta)
            out.append(line(f"REAL spread, {tag}", tr, path, nd))
            tr, path = simulate(bid, bid + 0.05, ta)
            out.append(line(f"VIDEO 5-pt spread, {tag}", tr, path, nd))
            tr, path = simulate(bid, bid + 0.20, ta)
            out.append(line(f"BEST-CASE ECN ~20 pts, {tag}", tr, path, nd))
        out.append("")
    # fake tester ticks vs real ticks on the SAME recent gold days
    syn = synthetic_from_m1("data/gold_m1.csv", "2026-10-26", "2026-11-07")
    real = load_ticks("GOLD", [f"202610{d:02d}" for d in range(26, 32)] + [f"202611{d:02d}" for d in range(1, 8)])
    if real is not None:
        out.append("== GOLD 26 Oct - 6 Nov: tester-style FAKE ticks vs REAL ticks (trail from entry)")
        tr, pth = simulate(syn, syn + 0.05, False)
        out.append(line("FAKE ticks from M1 bars, 5-pt spread", tr, pth, real[2]))
        tr, pth = simulate(syn, syn + 0.55, False)
        out.append(line("FAKE ticks, real 55-pt spread", tr, pth, real[2]))
        tr, pth = simulate(real[0], real[0] + 0.05, False)
        out.append(line("REAL ticks, 5-pt spread", tr, pth, real[2]))
        tr, pth = simulate(real[0], real[1], False)
        out.append(line("REAL ticks, real spread", tr, pth, real[2]))
        out.append("")
    recent = [f"202610{d:02d}" for d in range(26, 32)] + [f"202611{d:02d}" for d in range(1, 8)]
    out.append("== All markets, last 2 weeks (26 Oct - 6 Nov 2026), real spread")
    for m in MARKETS:
        t = load_ticks(m, recent)
        if t is None:
            out.append(f"   {m}: no tick data")
            continue
        bid, ask, nd = t
        med = float(np.median((ask - bid) / bid)) * 1e4
        out.append(f" {m} ({nd} days, {len(bid):,} ticks, median spread {med:.2f} bp vs trail {TRAIL_F*1e4:.2f} bp)")
        for ta in (False, True):
            tr, path = simulate(bid, ask, ta)
            out.append(line("trail after +50" if ta else "trail from entry", tr, path, nd))
    txt = "\n".join(out)
    print(txt)
    Path("results/tick_scalper.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
