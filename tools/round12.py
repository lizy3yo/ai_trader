"""Round 12: crypto funding-rate crowding, implied-volatility (DVOL) signals, and new-data filters on the Keltner bots.

Plan (written before any result): results/ROUND12_PLAN.md
Data: tools/fetch_crypto_ext.py -> data/crypto_ext/ (Binance funding, Deribit DVOL).
    python tools/round12.py   ->  results/round12/results.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round7 as R7  # noqa: E402
import round9 as R9  # noqa: E402

OUT = ROOT / "results/round12"
EXT = ROOT / "data/crypto_ext"
COINS = {"BTCUSD": ("btcusdt", "btc", "config_btc_keltner"), "ETHUSD": ("ethusdt", "eth", "config_eth_keltner")}
DOLLARS = 33.0
A_PER = {"BUILD": ("2020-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
C_PER = {"BUILD": ("2021-06-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}


# ------------------------------------------------------------------ data
def load_xm(sym):
    d = pd.read_csv(ROOT / f"data/{sym.lower()}_h1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    loc = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
    d = d.assign(utc=loc.dt.tz_convert("UTC").dt.tz_localize(None), ny=loc.dt.tz_convert("America/New_York").dt.tz_localize(None))
    d = d.dropna(subset=["utc"]).sort_values("utc").drop_duplicates("utc")
    d = d[d.utc >= "2019-01-01"].reset_index(drop=True)
    rec = d.spread.to_numpy(float) * econ["point"]
    ok = (d.utc >= d.utc.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
    floor = np.median(rec[ok]) * d.close.to_numpy() / np.median(d.close.to_numpy()[ok])
    d["sp"] = np.maximum(rec, floor)
    return d


def daily_xm(d):
    """UTC daily bars from 1-hour bars; ATR(14) and 30-day realised vol known at the START of each day (complete days)."""
    g = d.groupby(d.utc.dt.normalize())
    D = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(), "n": g.size()})
    pc = D.c.shift(1)
    tr = np.maximum(D.h - D.l, np.maximum((D.h - pc).abs(), (D.l - pc).abs()))
    D["atr"] = tr.rolling(14).mean().shift(1)
    D["rv30"] = np.log(D.c).diff().rolling(30).std().shift(1) * np.sqrt(365) * 100
    return D


def funding_daily(stem):
    f = pd.read_csv(EXT / f"funding_binance_{stem}.csv", parse_dates=["time_utc"]).set_index("time_utc").funding_rate
    m3 = f.rolling(3).mean()
    day = m3[m3.index.hour == 8]
    day.index = day.index.normalize()            # value known at 08:00 UTC of that day
    vals = day.to_numpy()
    rank = np.full(len(vals), np.nan)
    for i in range(90, len(vals)):
        rank[i] = np.mean(vals[i - 90:i] < vals[i])
    return pd.DataFrame({"f": vals, "rank": rank}, index=day.index)


def dvol_daily(cur):
    v = pd.read_csv(EXT / f"dvol_{cur}_h1.csv", parse_dates=["time_utc"]).set_index("time_utc").close
    day = v[v.index.hour == 10]                  # candle 10:00-11:00 UTC, closed by 11:00
    day.index = day.index.normalize()
    vals = day.to_numpy()
    z = np.full(len(vals), np.nan)
    rank = np.full(len(vals), np.nan)
    for i in range(60, len(vals)):
        w = vals[i - 60:i]
        z[i] = (vals[i] - w.mean()) / w.std(ddof=1)
        rank[i] = np.mean(w < vals[i])
    return pd.DataFrame({"dvol": vals, "z": z, "rank": rank}, index=day.index)


# ------------------------------------------------------------------ trade engine
def simulate(sym, d, D, signal, H):
    """signal: Series date -> +1 / -1 / 0 at the 12:00 UTC decision. Returns list of (entry_utc, exit_utc, dir, R)."""
    info = R7.swap_info(sym)
    o, h, l, sp = (d[k].to_numpy(float) for k in ("open", "high", "low", "sp"))
    utc, ny = d.utc.to_numpy(), d.ny.to_numpy()
    pos = {int(t): i for i, t in enumerate(utc.astype("datetime64[ns]").astype(np.int64))}
    rows, free_from = [], np.datetime64("1970-01-01")
    for day, s in signal.items():
        if s == 0 or day not in D.index:
            continue
        t0 = np.datetime64(day + pd.Timedelta(hours=12), "ns")
        if t0 < free_from or int(t0.astype(np.int64)) not in pos:
            continue
        atr = D.at[day, "atr"]
        if not (np.isfinite(atr) and atr > 0):
            continue
        e = pos[int(t0.astype(np.int64))]
        x = int(np.searchsorted(utc, np.datetime64(day + pd.Timedelta(days=H, hours=12))))
        if x >= len(utc):
            continue
        dist = 2.5 * atr
        px = o[e] + sp[e] if s > 0 else o[e]
        stop = px - dist if s > 0 else px + dist
        xp, xj = None, x
        for j in range(e, x):
            if s > 0 and l[j] <= stop:
                xp, xj = min(stop, o[j]), j
                break
            if s < 0 and h[j] + sp[j] >= stop:
                xp, xj = max(stop, o[j] + sp[j]), j
                break
        if xp is None:
            xp = o[x] if s > 0 else o[x] + sp[x]
        pnl = s * (xp - px) + R7.swap_cost(sym, info, s, ny[e], ny[xj], px)
        rows.append((utc[e], utc[xj], int(s), pnl / dist))
        free_from = utc[xj] if xj == x else utc[xj] + np.timedelta64(1, "h")
    return rows


def pstats(rows, a, b):
    sel = [r for r in rows if np.datetime64(a) <= r[0] < np.datetime64(b)]
    if not sel:
        return {"n": 0}
    R = np.array([r[3] for r in sel])
    s = pd.Series(R, index=pd.DatetimeIndex([r[0] for r in sel]))
    t = R.mean() / (R.std(ddof=1) / np.sqrt(len(R))) if len(R) > 2 and R.std(ddof=1) > 0 else 0.0
    yr = s.groupby(s.index.year).sum()
    mo = s.groupby(s.index.to_period("M")).sum()
    return {"n": len(R), "avg": R.mean(), "t": t, "win": (R > 0).mean(), "yrs_up": int((yr > 0).sum()), "yrs": len(yr),
            "mo_up": (mo > 0).mean(), "usd_mo": R.sum() * DOLLARS / max(1, len(pd.period_range(a, pd.Timestamp(b) - pd.Timedelta(days=1), freq="M")))}


def fmt(st):
    if st["n"] == 0:
        return "n    0"
    return (f"n {st['n']:4d} avg {st['avg']:+.3f}R t {st['t']:+5.2f} win {st['win']:.0%} yrs up {st['yrs_up']}/{st['yrs']} "
            f"months up {st['mo_up']:.0%} = ${st['avg'] * DOLLARS:+6.2f}/trade ${st['usd_mo']:+6.1f}/mo")


def gate(fam, per, st, by_coin):
    if st["n"] == 0:
        return False
    if per == "BUILD":
        if fam == "A":
            return (st["n"] >= 100 and st["avg"] >= 0.10 and st["t"] >= 2.5 and st["yrs_up"] >= 2
                    and all(c["n"] > 0 and c["avg"] > 0 for c in by_coin))
        return st["n"] >= 40 and st["avg"] >= 0.10 and st["t"] >= 2.0 and all(c["n"] > 0 and c["avg"] > 0 for c in by_coin)
    if per == "CHECK":
        return st["avg"] >= 0.05 and st["t"] >= 1.5
    return st["avg"] > 0.03 and st["t"] >= 1.5 and st["mo_up"] >= 0.5


def run_signal_family(L, fam, cfgs, PER, data):
    passes = []
    for name, make_sig, H in cfgs:
        rows = {sym: simulate(sym, data[sym]["xm"], data[sym]["D"], make_sig(sym), H) for sym in COINS}
        pooled = sorted(rows["BTCUSD"] + rows["ETHUSD"])
        ok_prev = True
        L.append(f"  {name}")
        for per, (a, b) in PER.items():
            st = pstats(pooled, a, b)
            by = [pstats(rows[s], a, b) for s in COINS]
            if per == "EXAM" and not ok_prev:
                L.append(f"    {per:5}: not shown (failed BUILD or CHECK)")
                break
            ok = gate(fam, per, st, by)
            ok_prev = ok_prev and ok
            L.append(f"    {per:5} pooled {fmt(st)} -> {'pass' if ok else 'fail'}")
            for s, c in zip(COINS, by):
                L.append(f"           {s[:3]}    {fmt(c)}")
        if ok_prev:
            passes.append(name)
    return passes


# ------------------------------------------------------------------ B. filters on the Keltner bots
def bot_rows(stem):
    t = pd.read_csv(ROOT / f"data/backtests/{stem}.csv", parse_dates=["open_time", "close_time"])
    t = t[(t["mode"] == "backtest") & (t.risk_amount > 0) & (t.open_time >= "2019-06-01")].copy()
    for k in ("open_time", "close_time"):
        t[k] = t[k].dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
    t["R"] = t.pnl / t.risk_amount
    return t.dropna(subset=["open_time"])


def latest(series_df, col, when, hour):
    """Value of a daily series (known at `hour` UTC of its date) last known at time `when`."""
    known = series_df.index + pd.Timedelta(hours=hour)
    i = np.searchsorted(known.to_numpy(), np.datetime64(when), side="right") - 1
    return series_df[col].iloc[i] if i >= 0 else np.nan


def run_B(L, data):
    L.append("B. NEW-DATA FILTERS ON THE CRYPTO KELTNER BOTS (portfolio BTC + ETH, $33 a trade)")
    trades = []
    for sym, (fst, dst, stem) in COINS.items():
        t = bot_rows(stem)
        t["frank"] = [latest(data[sym]["F"], "rank", w, 8) for w in t.open_time]
        t["vrank"] = [latest(data[sym]["V"], "rank", w, 11) for w in t.open_time]
        trades.append(t)
    T = pd.concat(trades).sort_values("close_time")
    cfgs = [("B1 skip if funding rank >= 0.90", "frank", 0.90, A_PER),
            ("B2 skip if funding rank >= 0.80", "frank", 0.80, A_PER),
            ("B3 skip if DVOL rank >= 0.80", "vrank", 0.80, C_PER)]
    passes = []
    for name, col, thr, PER in cfgs:
        F = T[~(T[col] >= thr)]
        L.append(f"  {name}")
        ok_all = True
        for per, (a, b) in PER.items():
            if per == "EXAM" and not ok_all:
                L.append(f"    {per:5}: not shown (failed BUILD or CHECK)")
                break
            u = T[(T.close_time >= a) & (T.close_time < b)]
            f = F[(F.close_time >= a) & (F.close_time < b)]
            um, us, udd = R9.monthly(u.close_time, u.R * DOLLARS, a, b)
            fm, fs, fdd = R9.monthly(f.close_time, f.R * DOLLARS, a, b)
            scaled = fm * (udd / fdd) if fdd < 0 else np.nan
            if per == "EXAM":
                ok = f.R.mean() > u.R.mean()
            else:
                ok = f.R.mean() > u.R.mean() and scaled > um
            ok_all = ok_all and ok
            L.append(f"    {per:5}: bots n {len(u):3d} avg {u.R.mean():+.2f}R ${um:6.1f}/mo drop ${udd:6.0f} | filtered n {len(f):3d} "
                     f"avg {f.R.mean():+.2f}R ${fm:6.1f}/mo drop ${fdd:6.0f} (at the bots' drop ${scaled:6.1f}/mo) "
                     f"-> {'better' if ok else 'not better'}")
        if ok_all:
            passes.append(name)
    L.append("")
    return passes


# ------------------------------------------------------------------ main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = {}
    for sym, (fst, dst, _) in COINS.items():
        xm = load_xm(sym)
        data[sym] = {"xm": xm, "D": daily_xm(xm), "F": funding_daily(fst), "V": dvol_daily(dst)}
    L = ["ROUND 12 - funding crowding, implied volatility, new-data filters (plan: results/ROUND12_PLAN.md)",
         f"$ = R x ${DOLLARS:.0f}. Trades on XM 1-hour bars with the XM spread floor and swaps.", ""]

    # A. funding contrarian
    def fund_sig(q):
        def make(sym):
            F = data[sym]["F"]
            return pd.Series(np.where(F["rank"] >= q, -1, np.where(F["rank"] <= 1 - q, 1, 0)), index=F.index)
        return make
    L.append("A. FUNDING CROWDING, CONTRARIAN (crowded longs -> short, crowded shorts -> long)")
    A_cfg = [(f"A q {q:.2f} hold {H}d", fund_sig(q), H) for q in (0.90, 0.95) for H in (3, 7)]
    pa = run_signal_family(L, "A", A_cfg, A_PER, data)
    L.append("")

    pb = run_B(L, data)

    # C. implied volatility
    def spike_sig(zk):
        def make(sym):
            V = data[sym]["V"]
            return pd.Series(np.where(V["z"] >= zk, 1, 0), index=V.index)
        return make

    def vrp_sig():
        def make(sym):
            V, D = data[sym]["V"], data[sym]["D"]
            vrp = V["dvol"] - D["rv30"].reindex(V.index)
            vals = vrp.to_numpy()
            rank = np.full(len(vals), np.nan)
            for i in range(60, len(vals)):
                w = vals[i - 60:i]
                w = w[np.isfinite(w)]
                if np.isfinite(vals[i]) and len(w) >= 40:
                    rank[i] = np.mean(w < vals[i])
            return pd.Series(np.where(rank >= 0.90, 1, 0), index=V.index)
        return make
    L.append("C. IMPLIED VOLATILITY (DVOL), LONGS ONLY")
    C_cfg = [(f"C1 DVOL z >= {zk} hold {H}d", spike_sig(zk), H) for zk in (1.5, 2.0) for H in (3, 7)]
    C_cfg += [(f"C2 VRP rank >= 0.90 hold {H}d", vrp_sig(), H) for H in (3, 7)]
    pc = run_signal_family(L, "C", C_cfg, C_PER, data)
    L.append("")

    allp = pa + pb + pc
    L.append(f"PASSES: {len(allp)} -> {', '.join(allp) if allp else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
