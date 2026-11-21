"""VIDEO ENTRY + USUAL EXITS (user request 2026-11-14): every video strategy has two
versions. (A) the video's own stop/target, already in results/video_batch,
results/tjr and results/first_candle_exact. (B) THIS FILE: the video's exact
entry signal (same bar, same price, same direction), but the user's usual
framework for everything else.

PRE-REGISTERED before any result was seen:
  trend   trade only in the direction of the 1-hour 200 EMA (last COMPLETED H1
          bar: close above EMA200 = longs only, below = shorts only).
  stop    entry -/+ k x ATR(14) of COMPLETED 15-min bars,  k in {1.0, 1.5, 2.0}.
  target  RR x stop distance,  RR in {1.5, 2, 3}  (user's rule: RR >= 1:1.5).
  exit    stop or target, stop first when both are inside one bar; otherwise flat
          16:00 NY (the videos are day trades). Longs exit on the bid, shorts on
          the ask; the entry price is the one the video rule got (spread included).
  null    the same entries with the side chosen by a coin: the exact expectation
          is the average of the long and the short result at that bar's open.
  pass    pooled t >= 3.0 (9 settings x 9 entry rules tested) AND beats the coin
          by a clear margin AND positive in most markets. Anything that passes is
          only a candidate for a held-out test, not a finished strategy.
Entries: SB_LDN, SB_9AM, GOLD_SCALP, MS_PULLBACK (tools/video_batch_test.py),
TJR without SMT (tools/tjr_test.py), First Candle RETEST5 / FVG15 / FVG5M1 /
ORB30 (tools/first_candle_exact.py). Data = each test's own data (1-min bid/ask
from real ticks for 7 markets + MT5 M1 for 4 FX pairs; First Candle on its own
M5/M1 files with recorded spread x1.3).

  python tools/video_usual_test.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tools.first_candle_exact as fc          # noqa: E402
import tools.tjr_test as tj                    # noqa: E402
import tools.video_batch_test as vb            # noqa: E402

OUT = Path("results/video_usual")
KS = (1.0, 1.5, 2.0)
RRS = (1.5, 2.0, 3.0)


# ------------------------------------------------------------------ frame tools
def prep(F: pd.DataFrame) -> dict:
    """F: ny, open/high/low/close (bid), aopen/ahigh/alow/aclose (ask)."""
    F = F.sort_values("ny").reset_index(drop=True)
    x = F.set_index("ny")
    m15 = x[["open", "high", "low", "close"]].resample("15min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    pc = m15.close.shift()
    tr = np.maximum(m15.high - m15.low, np.maximum((m15.high - pc).abs(), (m15.low - pc).abs()))
    m15["atr"] = tr.rolling(14).mean()
    h1 = x[["close"]].resample("60min", label="left", closed="left").agg({"close": "last"}).dropna()
    h1["ema"] = h1.close.ewm(span=200, adjust=False).mean()
    h1["tr"] = np.sign(h1.close - h1.ema)
    h1.loc[h1.index[:200], "tr"] = 0             # EMA not warmed up yet
    return {"t": F.ny.to_numpy(), "o": F.open.to_numpy(), "h": F.high.to_numpy(), "l": F.low.to_numpy(),
            "c": F.close.to_numpy(), "ao": F.aopen.to_numpy(), "ah": F.ahigh.to_numpy(),
            "al": F.alow.to_numpy(), "ac": F.aclose.to_numpy(),
            "m15_end": (m15.index + pd.Timedelta("15min")).to_numpy(), "atr": m15.atr.to_numpy(),
            "h1_end": (h1.index + pd.Timedelta("60min")).to_numpy(), "trend": h1.tr.to_numpy()}


def walk(P, i, end, d, entry, risk, rr):
    """R of one trade from bar i (inclusive) to bar end (exclusive, flat at end-1 close)."""
    if d > 0:
        lo, hi = P["l"][i:end], P["h"][i:end]
    else:
        lo, hi = P["al"][i:end], P["ah"][i:end]
    stop, tgt = entry - d * risk, entry + d * rr * risk
    s_hit = (lo <= stop) if d > 0 else (hi >= stop)
    t_hit = (hi >= tgt) if d > 0 else (lo <= tgt)
    js = int(np.argmax(s_hit)) if s_hit.any() else 10**9
    jt = int(np.argmax(t_hit)) if t_hit.any() else 10**9
    if js <= jt and js < 10**9:                   # stop first (also when same bar)
        px = min(stop, P["o"][i + js]) if d > 0 else max(stop, P["ao"][i + js])
        return (px - entry) * d / risk
    if jt < 10**9:
        return rr
    px = P["c"][end - 1] if d > 0 else P["ac"][end - 1]
    return (px - entry) * d / risk


def simulate(P, entries, trend_on=True):
    """entries: list of (ny_time, dir, entry_price). Returns rows per entry x setting."""
    rows = []
    t = P["t"]
    for te, d, entry in entries:
        te = np.datetime64(pd.Timestamp(te))
        i = int(np.searchsorted(t, te))
        if i >= len(t) or t[i] != te:
            continue
        k15 = int(np.searchsorted(P["m15_end"], te, side="right")) - 1
        k1 = int(np.searchsorted(P["h1_end"], te, side="right")) - 1
        if k15 < 0 or k1 < 0 or not np.isfinite(P["atr"][k15]) or P["trend"][k1] == 0:
            continue
        if trend_on and P["trend"][k1] != d:
            continue
        flat = pd.Timestamp(te).normalize() + pd.Timedelta(hours=16)
        if pd.Timestamp(te) >= flat:
            flat += pd.Timedelta(days=1)
        end = max(int(np.searchsorted(t, np.datetime64(flat))), i + 1)
        atr = P["atr"][k15]
        for k in KS:
            risk = k * atr
            for rr in RRS:
                r = walk(P, i, end, d, entry, risk, rr)
                rl = walk(P, i, end, 1, P["ao"][i], risk, rr)
                rs = walk(P, i, end, -1, P["o"][i], risk, rr)
                rows.append({"k": k, "rr": rr, "R": r, "coin": 0.5 * (rl + rs),
                             "cost": (P["ao"][i] - P["o"][i]) / risk, "ny": pd.Timestamp(te)})
    return rows


# ------------------------------------------------------------------ entry collectors
def m1_data():
    data = {m: tj.m1_from_ticks(m) for m in tj.TICK_MARKETS}
    data.update({m: tj.m1_from_csv(m) for m in tj.BAR_MARKETS})
    return {m: tj.to_ny(d) for m, d in data.items() if d is not None}


def sb_entries(dn, mode):
    out = []
    for _, g in dn.groupby("day"):
        g = g.reset_index(drop=True)
        r = vb.sb_day(g, mode)
        if r:
            _a, t = r
            out.append((g.ny.iloc[t["e_i"]], t["dir"], t["entry"]))
    return out


def rec_entries(fn, d):
    vb.REC = []
    fn(d)
    out, vb.REC = vb.REC, None
    return out


def fc_frame(d):
    F = d[["ny", "open", "high", "low", "close"]].copy()
    for k in ("open", "high", "low", "close"):
        F["a" + k] = d[k] + d.sp
    return F


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = m1_data()
    P1 = {m: prep(dn) for m, dn in m1.items()}
    rules = {}
    print("[usual] collecting video entries ...", flush=True)
    for m, dn in m1.items():
        rules.setdefault("SB_LDN (Silver Bullet, London)", {})[m] = sb_entries(dn, "SB_LDN")
        rules.setdefault("SB_9AM (Silver Bullet, 9am NY)", {})[m] = sb_entries(dn, "SB_9AM")
        raw = m1[m].drop(columns=["ny", "day", "mins"])
        rules.setdefault("GOLD_SCALP (Gold Scalping / Liquidity)", {})[m] = rec_entries(lambda x: vb.gold_scalp_market(x), raw)
        rules.setdefault("MS_PULLBACK (Market Structure course)", {})[m] = rec_entries(vb.ms_pullback_market, raw)
        trades, _ = tj.run_market(raw)
        rules.setdefault("TJR (no SMT)", {})[m] = [(x["ny"], x["dir"], x["entry"]) for x in trades]
    frames = {}
    fc_rules = {"FC_RETEST5 (First Candle 5m retest)": ("m5", lambda d: fc.retest5_rule(d)),
                "FC_FVG15 (First Candle 15m + M5 gap)": ("m5", lambda d: fc.fvg_rule(d, 15, 5, "limit")),
                "FC_FVG5M1 (First Candle 5m + M1 gap)": ("m1", lambda d: fc.fvg_rule(d, 5, 1, "close")),
                "FC_ORB30 (First Candle 30m break+retest)": ("m5", lambda d: fc.orb30_rule(d, "2r"))}
    for name, (tf, fn) in fc_rules.items():
        for m in fc.MARKETS:
            d = fc.load(m, tf)
            if d is None:
                continue
            frames.setdefault((m, tf), prep(fc_frame(d)))
            rules.setdefault(name, {})[(m, tf)] = [(x["ny"], x["side"], x["entry"]) for x in fn(d)]
    print("[usual] simulating ...", flush=True)
    lines = ["VIDEO ENTRY + USUAL EXITS (trend = H1 EMA200, stop = k x ATR15, target = RR x stop, flat 16:00 NY)",
             "Each line: trades, win %, avg R per trade, t, total R, coin-flip avg R on the same entries, markets positive.\n"]
    allrows = []
    for name, per in rules.items():
        lines.append(f"== {name}")
        R = []
        for key, ents in per.items():
            P = frames[key] if isinstance(key, tuple) else P1[key]
            mk = key[0] if isinstance(key, tuple) else key
            for row in simulate(P, ents):
                row.update(rule=name, market=mk)
                R.append(row)
            for row in simulate(P, ents, trend_on=False):
                row.update(rule=name + " [no trend filter]", market=mk)
                allrows.append(row)
        if not R:
            lines.append("   no trades\n")
            continue
        df = pd.DataFrame(R)
        allrows += R
        for (k, rr), g in df.groupby(["k", "rr"]):
            r = g.R.to_numpy()
            tt = r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 2 and r.std() > 0 else 0.0
            mp = g.groupby("market").R.mean()
            lines.append(f"   stop {k:.1f}xATR  RR {rr:.1f}  {len(r):>5} trades  win {100*(r>0).mean():3.0f}%  "
                         f"avg {r.mean():+.3f}R  t {tt:+5.1f}  total {r.sum():+7.1f}R  | coin {g.coin.mean():+.3f}R  "
                         f"| spread {g.cost.median():.2f}R | markets + {int((mp > 0).sum())}/{len(mp)}")
        lines.append("")
    full = pd.DataFrame(allrows)
    full.to_csv(OUT / "trades.csv", index=False)
    # best market x setting per rule (what a cherry-picker would see)
    lines.append("== best single market per rule (trend on; cherry-picked, so expect luck)")
    tr_on = full[~full.rule.str.contains("no trend")]
    for name, g in tr_on.groupby("rule"):
        s = g.groupby(["market", "k", "rr"]).R.agg(["count", "mean", "std"])
        s = s[s["count"] >= 20]
        if s.empty:
            continue
        s["t"] = s["mean"] / (s["std"] / np.sqrt(s["count"]))
        b = s.sort_values("t").iloc[-1]
        mk, k, rr = s.sort_values("t").index[-1]
        lines.append(f"   {name:<42} {mk:<10} stop {k}xATR RR {rr}: {int(b['count'])} trades avg {b['mean']:+.3f}R t {b['t']:+.1f}")
    # trend filter on vs off, pooled over all settings
    lines.append("\n== does the trend filter help? (all rules and settings pooled)")
    for lab, g in (("trend filter ON ", tr_on), ("trend filter OFF", full[full.rule.str.contains("no trend")])):
        lines.append(f"   {lab}: {len(g):>6} trade-settings  avg {g.R.mean():+.3f}R  coin {g.coin.mean():+.3f}R")
    txt = "\n".join(lines)
    print(txt)
    (OUT / "summary.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
