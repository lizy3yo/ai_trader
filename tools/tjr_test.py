"""TJR "My UPDATED Day Trading Strategy 2026" (video the user sent, transcribed to
videos/My UPDATED Day Trading Strategy 2026.txt) — rules coded as stated,
PRE-REGISTERED before any result was seen (2026-11-13):

  levels   draws on liquidity: Asia session high/low (19:00-03:00 NY), London
           session high/low (03:00-09:30 NY), and the high/low of every completed
           1-hour and 4-hour candle of the day (NY clock). A level counts while
           price has not traded through it since it formed.
  step 1   after the 09:30 NY open, price trades through an untaken level:
           above a high -> bearish setup; below a low -> bullish setup.
  step 2   5-min reversal: a 5-min close through the latest confirmed 5-min swing
           (break of structure) OR a 5-min close through a recent 5-min fair
           value gap of the old direction (inverse FVG).
  step 3   1-min retrace: a 1-min close through the latest 1-min swing AGAINST
           the new direction.
  step 4   entry: a 1-min close through the latest 1-min swing IN the new
           direction -> enter at the next 1-min open.
  stop     beyond the retrace extreme ("stop above the second high").
  target   T_LIQ: the nearest untaken opposite liquidity level that gives >= 1R
           (else 2R).  T_2R: fixed 2R.  T_MGD: half off at 1R, stop to
           break-even, rest at the nearest liquidity level / 3R.
  filter   US500 and US100 only: the other index must have its own step-2
           reversal in the SAME direction by entry time (SMT alignment).
  time     entries 09:30-11:00 NY; one trade per market per day; flat 16:00.
  setup is cancelled if price goes beyond the sweep extreme before entry.
  swings   fractal with 2 bars each side (confirmed only after those bars close).
  costs    exact bid/ask 1-min bars built from real XM ticks where available;
           otherwise MT5 M1 bars with recorded spread x 1.3. Stop first if a
           bar touches stop and target.
  null     same entries, coin-flip direction, same stop and target in R.

Usage: python tools/tjr_test.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

TICK_MARKETS = ["US500Cash", "US100Cash", "GOLD", "BTCUSD", "EURUSD", "GBPUSD", "USDJPY"]
BAR_MARKETS = ["USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
OUT = Path("results/tjr")


# ------------------------------------------------------------------ data
def m1_from_ticks(sym: str) -> pd.DataFrame | None:
    cp = Path(f"data/ticks1m/{sym.lower()}.pkl")
    files = sorted(Path("data/ticks").glob(f"{sym.lower()}_*.npz"))
    if not files:
        return None
    if cp.exists() and cp.stat().st_mtime > max(f.stat().st_mtime for f in files):
        return pd.read_pickle(cp)
    parts = []
    for f in files:
        z = np.load(f)
        tm, b, a = z["time_msc"], z["bid"], z["ask"]
        ok = (b > 0) & (a >= b)
        tm, b, a = tm[ok], b[ok], a[ok]
        if len(tm) < 50:
            continue
        k = tm // 60000
        idx = np.r_[0, np.flatnonzero(np.diff(k)) + 1]
        last = np.r_[idx[1:] - 1, len(k) - 1]
        parts.append(pd.DataFrame({
            "time": pd.to_datetime(k[idx] * 60, unit="s"),
            "open": b[idx], "high": np.maximum.reduceat(b, idx), "low": np.minimum.reduceat(b, idx), "close": b[last],
            "aopen": a[idx], "ahigh": np.maximum.reduceat(a, idx), "alow": np.minimum.reduceat(a, idx), "aclose": a[last]}))
    d = pd.concat(parts).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    cp.parent.mkdir(parents=True, exist_ok=True)
    d.to_pickle(cp)
    return d


def m1_from_csv(sym: str) -> pd.DataFrame | None:
    p = Path(f"data/{sym.lower()}_m1.csv")
    if not p.exists():
        return None
    d = pd.read_csv(p, parse_dates=["time"])
    pt = json.loads(Path(f"data/{sym.lower()}_econ.json").read_text())["point"]
    sp = d.spread * pt * 1.3
    for c in ("open", "high", "low", "close"):
        d["a" + c] = d[c] + sp
    return d


def to_ny(d: pd.DataFrame) -> pd.DataFrame:
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"]).reset_index(drop=True)
    d["day"] = d.ny.dt.normalize()
    d["mins"] = d.ny.dt.hour * 60 + d.ny.dt.minute
    return d


# ------------------------------------------------------------------ helpers
def swings(h, l, k=2):
    """Confirmed fractal swing highs/lows: value known only k bars later.
    Returns arrays sh_conf[i] / sl_conf[i] = latest swing high/low price
    confirmed by the close of bar i (nan if none)."""
    n = len(h)
    sh = np.full(n, np.nan)
    sl = np.full(n, np.nan)
    last_h = last_l = np.nan
    for i in range(n):
        j = i - k
        if j >= k:
            if h[j] == max(h[j - k:j + k + 1]):
                last_h = h[j]
            if l[j] == min(l[j - k:j + k + 1]):
                last_l = l[j]
        sh[i], sl[i] = last_h, last_l
    return sh, sl


def five_min(g: pd.DataFrame) -> pd.DataFrame:
    x = g.set_index("ny")[["open", "high", "low", "close"]].resample("5min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    x["end"] = x.index + pd.Timedelta(minutes=5)
    return x.reset_index()


def reversal_5m(f5: pd.DataFrame, after: pd.Timestamp, direction: int):
    """First 5-min bar closing after `after` (bar end > after) that confirms a
    reversal in `direction` (+1 up, -1 down): BOS or inverse FVG. Returns the
    bar END time or None."""
    h, l, c = f5.high.to_numpy(), f5.low.to_numpy(), f5.close.to_numpy()
    sh, sl = swings(h, l)
    ends = f5.end.to_numpy()
    for i in range(3, len(f5)):
        if ends[i] <= np.datetime64(after):
            continue
        if direction < 0:
            if np.isfinite(sl[i - 1]) and c[i] < sl[i - 1]:
                return pd.Timestamp(ends[i])
            for j in range(max(2, i - 12), i):           # bullish FVG in the last hour
                if l[j] > h[j - 2] and c[i] < h[j - 2] and c[i - 1] >= h[j - 2]:
                    return pd.Timestamp(ends[i])
        else:
            if np.isfinite(sh[i - 1]) and c[i] > sh[i - 1]:
                return pd.Timestamp(ends[i])
            for j in range(max(2, i - 12), i):
                if h[j] < l[j - 2] and c[i] > l[j - 2] and c[i - 1] <= l[j - 2]:
                    return pd.Timestamp(ends[i])
    return None


def day_levels(prev_eve: pd.DataFrame, g: pd.DataFrame):
    """(kind, price, formed_at) list of draws on liquidity known for the day."""
    lv = []
    asia = pd.concat([prev_eve[prev_eve.mins >= 19 * 60], g[g.mins < 3 * 60]])
    if len(asia) > 30:
        t = asia.ny.iloc[-1]
        lv += [("H", asia.high.max(), t), ("L", asia.low.min(), t)]
    ldn = g[(g.mins >= 3 * 60) & (g.mins < 9 * 60 + 30)]
    if len(ldn) > 30:
        t = ldn.ny.iloc[-1]
        lv += [("H", ldn.high.max(), t), ("L", ldn.low.min(), t)]
    for span in (60, 240):
        grp = g.groupby(g.mins // span)
        for _, x in grp:
            if len(x) < span * 0.5:
                continue
            t = x.ny.iloc[-1]
            lv += [("H", x.high.max(), t), ("L", x.low.min(), t)]
    return lv


# ------------------------------------------------------------------ one day
def setups_for_day(g: pd.DataFrame, prev_eve: pd.DataFrame):
    """Returns list of candidate setups (direction, step2_time, sweep_extreme, levels)."""
    levels = day_levels(prev_eve, g)
    rth = g[(g.mins >= 9 * 60 + 30) & (g.mins < 16 * 60)]
    if len(rth) < 60 or not levels:
        return None, None, None
    f5 = five_min(g[g.mins < 16 * 60])
    return levels, rth, f5


def run_market(d: pd.DataFrame, partner_step2: dict | None = None, collect_step2: bool = False):
    d = to_ny(d)
    days = sorted(d.day.unique())
    trades, step2_log = [], {}
    by_day = {k: v for k, v in d.groupby("day")}
    for di in range(1, len(days)):
        g, prev = by_day[days[di]], by_day[days[di - 1]]
        levels, rth, f5 = setups_for_day(g, prev)
        if levels is None:
            continue
        o, h, l, c = (rth[k].to_numpy() for k in ("open", "high", "low", "close"))
        ao, ah, al, ac = (rth[k].to_numpy() for k in ("aopen", "ahigh", "alow", "aclose"))
        t = rth.ny.to_numpy()
        mins = rth.mins.to_numpy()
        # step 1: first sweep of an untaken level after 09:30
        sweep = None
        for i in range(len(rth)):
            if mins[i] >= 11 * 60:
                break
            for kind, px, formed in levels:
                if formed >= pd.Timestamp(t[i]):
                    continue
                pre = g[(g.ny > formed) & (g.ny < pd.Timestamp(t[i]))]
                if kind == "H" and h[i] > px and (pre.high.max() if len(pre) else -np.inf) <= px:
                    sweep = (-1, i)
                    break
                if kind == "L" and l[i] < px and (pre.low.min() if len(pre) else np.inf) >= px:
                    sweep = (1, i)
                    break
            if sweep:
                break
        if not sweep:
            continue
        direction, si = sweep
        s2 = reversal_5m(f5, pd.Timestamp(t[si]), direction)
        if s2 is None or s2.hour * 60 + s2.minute >= 11 * 60:
            continue
        step2_log[days[di]] = (direction, s2)
        if collect_step2:
            continue
        if partner_step2 is not None:
            p = partner_step2.get(days[di])
            if p is None or p[0] != direction:
                continue
        # sweep extreme for invalidation
        start = int(np.searchsorted(t, np.datetime64(s2)))
        ext = h[si:start + 1].max() if direction < 0 else l[si:start + 1].min()
        sh, sl = swings(h, l)
        retrace, r_ext, entry_i = False, None, None
        for i in range(start, len(rth) - 1):
            if mins[i] >= 11 * 60:
                break
            if (direction < 0 and h[i] > ext) or (direction > 0 and l[i] < ext):
                break                                         # setup invalidated
            if not retrace:
                if direction < 0 and np.isfinite(sh[i - 1]) and c[i] > sh[i - 1]:
                    retrace, r_ext, r_from = True, h[i], i
                elif direction > 0 and np.isfinite(sl[i - 1]) and c[i] < sl[i - 1]:
                    retrace, r_ext, r_from = True, l[i], i
                continue
            r_ext = max(r_ext, h[i]) if direction < 0 else min(r_ext, l[i])
            if direction < 0 and np.isfinite(sl[i - 1]) and c[i] < sl[i - 1]:
                entry_i = i + 1
                break
            if direction > 0 and np.isfinite(sh[i - 1]) and c[i] > sh[i - 1]:
                entry_i = i + 1
                break
        if entry_i is None:
            continue
        if direction > 0:
            entry = ao[entry_i]
            stop = r_ext
            risk = entry - stop
        else:
            entry = o[entry_i]
            stop = r_ext
            risk = stop - entry
        if risk <= 0:
            continue
        # nearest untaken opposite liquidity >= 1R
        t_entry = pd.Timestamp(t[entry_i])
        pre = g[g.ny < t_entry]
        tgt_liq = None
        cands = []
        for kind, px, formed in levels:
            if formed >= t_entry:
                continue
            after = pre[pre.ny > formed]
            if direction > 0 and kind == "H" and px > entry + risk and (after.high.max() if len(after) else -np.inf) <= px:
                cands.append(px)
            if direction < 0 and kind == "L" and px < entry - risk and (after.low.min() if len(after) else np.inf) >= px:
                cands.append(px)
        if cands:
            tgt_liq = min(cands) if direction > 0 else max(cands)
        trades.append({"day": days[di], "dir": direction, "i": entry_i, "entry": entry, "risk": risk, "ny": t[entry_i],
                       "liq_R": (abs(tgt_liq - entry) / risk) if tgt_liq is not None else 2.0,
                       "arr": (o, h, l, c, ao, ah, al, ac), "spread_R": (ao[entry_i] - o[entry_i]) / risk})
    return trades, step2_log


def walk(tr, direction, target_R, managed=False, flip=None):
    o, h, l, c, ao, ah, al, ac = tr["arr"]
    i, entry, risk = tr["i"], tr["entry"], tr["risk"]
    if flip is not None:
        direction = flip
        entry = ao[i] if direction > 0 else o[i]
    stop = entry - direction * risk
    tgt = entry + direction * target_R * risk
    banked, size = 0.0, 1.0
    half = entry + direction * risk
    for j in range(i, len(o)):
        lo_x, hi_x = (l[j], h[j]) if direction > 0 else (al[j], ah[j])
        if (direction > 0 and lo_x <= stop) or (direction < 0 and hi_x >= stop):
            px = min(stop, o[j]) if direction > 0 else max(stop, ao[j])
            return banked + size * (px - entry) * direction / risk
        if managed and size == 1.0 and ((direction > 0 and hi_x >= half) or (direction < 0 and lo_x <= half)):
            banked, size, stop = 0.5, 0.5, entry
        if (direction > 0 and hi_x >= tgt) or (direction < 0 and lo_x <= tgt):
            return banked + size * target_R
    px = c[-1] if direction > 0 else ac[-1]
    return banked + size * (px - entry) * direction / risk


def stats(r):
    r = np.asarray(r, float)
    if len(r) < 2:
        return f"{len(r)} trades"
    t = r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))
    return f"{len(r):>3} trades  win {100*(r>0).mean():3.0f}%  avg {r.mean():+.3f}R  t {t:+.1f}  total {r.sum():+6.1f}R"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = {}
    for m in TICK_MARKETS:
        data[m] = m1_from_ticks(m)
    for m in BAR_MARKETS:
        data[m] = m1_from_csv(m)
    # SMT partner logs (step-2 directions per day) for the two indexes
    _, s2_es = run_market(data["US500Cash"], collect_step2=True)
    _, s2_nq = run_market(data["US100Cash"], collect_step2=True)
    lines = ["TJR strategy on XM 1-min data (exact bid/ask from real ticks where marked)\n"]
    pooled = {"T_LIQ": [], "T_2R": [], "T_MGD": []}
    rows = []
    for m, d in data.items():
        if d is None:
            lines.append(f"{m}: no data")
            continue
        variants = [("", None)]
        if m == "US500Cash":
            variants = [(" +SMT", s2_nq), (" no SMT", None)]
        elif m == "US100Cash":
            variants = [(" +SMT", s2_es), (" no SMT", None)]
        for tag, partner in variants:
            trades, _ = run_market(d, partner_step2=partner)
            src = "ticks" if m in TICK_MARKETS else "M1 bars"
            ndays = to_ny(d).day.nunique()
            lines.append(f"== {m}{tag}  ({src}, {ndays} days, {len(trades)} setups, median spread {np.median([x['spread_R'] for x in trades]) if trades else 0:.2f}R)")
            for name, fn in (("T_LIQ", lambda x, fl=None: walk(x, x["dir"], x["liq_R"], flip=fl)),
                             ("T_2R", lambda x, fl=None: walk(x, x["dir"], 2.0, flip=fl)),
                             ("T_MGD", lambda x, fl=None: walk(x, x["dir"], max(x["liq_R"], 1.0) if x["liq_R"] < 3 else 3.0, managed=True, flip=fl))):
                r = [fn(x) for x in trades]
                rng = np.random.default_rng(7)
                coin = [np.mean([fn(x, int(rng.choice([-1, 1]))) for x in trades]) for _ in range(20)] if trades else [0]
                lines.append(f"   {name:<6} {stats(r)}  | coin flip {np.mean(coin):+.3f}R")
                if tag != " no SMT":
                    pooled[name] += r
                rows.append({"market": m + tag, "variant": name, "n": len(r), "avgR": np.mean(r) if r else np.nan,
                             "win": 100 * np.mean(np.array(r) > 0) if r else np.nan})
    lines.append("\n== ALL MARKETS POOLED (indexes with SMT filter)")
    for k, v in pooled.items():
        lines.append(f"   {k:<6} {stats(v)}")
    txt = "\n".join(lines)
    print(txt)
    (OUT / "summary.txt").write_text(txt, encoding="utf-8")
    pd.DataFrame(rows).to_csv(OUT / "by_market.csv", index=False)


if __name__ == "__main__":
    main()
