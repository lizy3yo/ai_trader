"""Tick-level scalping search — follows results/TICK_SEARCH_PROTOCOL.md exactly.

  python tools/tick_search.py            # train+validation search, finalists
  python tools/tick_search.py --test     # ONE look at the locked test for finalists
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MARKETS = ["GOLD", "US500Cash", "US100Cash", "EURUSD", "GBPUSD", "USDJPY", "BTCUSD"]
CACHE = Path("data/ticks10s")
OUT = Path("results/tick_search")
BAR = 10                      # seconds
SEEDS = 20


# ------------------------------------------------------------ 10-second bars
def build_bars(sym: str) -> pd.DataFrame | None:
    CACHE.mkdir(parents=True, exist_ok=True)
    cp = CACHE / f"{sym.lower()}.pkl"
    files = sorted(Path("data/ticks").glob(f"{sym.lower()}_*.npz"))
    if cp.exists() and cp.stat().st_mtime > max(f.stat().st_mtime for f in files):
        return pd.read_pickle(cp)
    frames = []
    for f in files:
        z = np.load(f)
        tm, bid, ask = z["time_msc"], z["bid"], z["ask"]
        ok = (bid > 0) & (ask >= bid)
        tm, bid, ask = tm[ok], bid[ok], ask[ok]
        if len(tm) < 100:
            continue
        mid = (bid + ask) / 2
        dmid = np.r_[0.0, np.diff(mid)]
        b = tm // (BAR * 1000)
        idx = np.r_[0, np.flatnonzero(np.diff(b)) + 1]
        last = np.r_[idx[1:] - 1, len(b) - 1]
        frames.append(pd.DataFrame({
            "t": b[idx] * BAR,
            "bo": bid[idx], "bh": np.maximum.reduceat(bid, idx), "bl": np.minimum.reduceat(bid, idx), "bc": bid[last],
            "ao": ask[idx], "ah": np.maximum.reduceat(ask, idx), "al": np.minimum.reduceat(ask, idx), "ac": ask[last],
            "n": np.diff(np.r_[idx, len(b)]),
            "up": np.add.reduceat((dmid > 0).astype(np.int32), idx),
            "dn": np.add.reduceat((dmid < 0).astype(np.int32), idx),
        }))
    if not frames:
        return None
    d = pd.concat(frames).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    # regular grid inside each trading stretch: empty 10 s slots get n=0, prices carried
    full = pd.DataFrame({"t": np.arange(d.t.iloc[0], d.t.iloc[-1] + BAR, BAR)})
    d = full.merge(d, on="t", how="left")
    gap = d.bc.isna()
    for c in ("bc", "ac"):
        d[c] = d[c].ffill()
    for o, h, l, c in (("bo", "bh", "bl", "bc"), ("ao", "ah", "al", "ac")):
        for k in (o, h, l):
            d[k] = d[k].fillna(d[c])
    for c in ("n", "up", "dn"):
        d[c] = d[c].fillna(0).astype(np.int32)
    # drop long dead stretches (weekends / closed hours): > 10 min without ticks
    run = gap.groupby((~gap).cumsum()).cumsum()
    d = d[~(gap & (run > 60))].reset_index(drop=True)
    d["day"] = pd.to_datetime(d.t, unit="s").dt.normalize()
    d.to_pickle(cp)
    return d


# ------------------------------------------------------------ features
def features(d: pd.DataFrame) -> dict:
    mid = ((d.bc + d.ac) / 2).to_numpy()
    sp = (d.ac - d.bc).to_numpy()
    n = d.n.astype(float)
    n60 = n.rolling(6).sum()
    f = {"mid": mid, "sp": sp}
    f["n60"] = n60.to_numpy()
    f["n60_med"] = n60.rolling(180, min_periods=60).median().shift(1).to_numpy()
    f["mv60"] = mid - np.r_[np.full(6, np.nan), mid[:-6]]
    up12 = d.up.rolling(12).sum()
    dn12 = d.dn.rolling(12).sum()
    n120 = n.rolling(12).sum()
    f["imb"] = ((up12 - dn12) / (up12 + dn12).replace(0, np.nan)).to_numpy()
    f["n120"] = n120.to_numpy()
    f["n120_med"] = n120.rolling(180, min_periods=60).median().shift(1).to_numpy()
    ms = pd.Series(mid)
    rng1 = ms.rolling(6).max() - ms.rolling(6).min()
    f["rng1_avg"] = rng1.rolling(360, min_periods=120).mean().to_numpy()
    sps = pd.Series(sp)
    f["sp_med"] = sps.rolling(180, min_periods=60).median().shift(1).to_numpy()
    f["mv30"] = mid - np.r_[np.full(3, np.nan), mid[:-3]]
    f["hi30"] = ms.rolling(180).max().shift(1).to_numpy()
    f["lo30"] = ms.rolling(180).min().shift(1).to_numpy()
    # tightest 20% of the last day's spread (hourly-sampled quantile, causal)
    sp_q = sps.rolling(8640, min_periods=2000).quantile(0.2).shift(1)
    f["sp_q20"] = sp_q.to_numpy()
    return f


# ------------------------------------------------------------ signals
def signals(f: dict, idea: str, p: dict):
    """Returns (bar index, side, stop distance) candidates (entry next bar)."""
    mid, sp = f["mid"], f["sp"]
    with np.errstate(invalid="ignore"):
        if idea in ("BURST_FOLLOW", "BURST_FADE"):
            trig = (f["n60"] >= p["k"] * f["n60_med"]) & (np.abs(f["mv60"]) >= p["m"] * sp) & (f["n60_med"] > 0)
            side = np.sign(f["mv60"]) * (1 if idea == "BURST_FOLLOW" else -1)
            stop = 1.5 * np.abs(f["mv60"])
        elif idea == "IMBALANCE":
            trig = (np.abs(f["imb"]) >= p["th"]) & (f["n120"] >= 1.5 * f["n120_med"]) & (f["n120_med"] > 0)
            side = np.sign(f["imb"])
            stop = 3 * f["rng1_avg"]
        elif idea == "SPREAD_SPIKE_FADE":
            spike = (sp > 2 * f["sp_med"]) & (np.abs(f["mv30"]) > 3 * f["sp_med"])
            idx = []
            arm, mv = -1, 0.0
            for i in np.flatnonzero(spike | (sp < 1.5 * f["sp_med"])):
                if spike[i]:
                    arm, mv = i, f["mv30"][i]
                elif arm >= 0 and i - arm <= 30 and sp[i] < 1.5 * f["sp_med"][i]:
                    idx.append((i, -np.sign(mv), abs(mv)))
                    arm = -1
            return idx
        elif idea == "TIGHT_SPREAD_BREAKOUT":
            tight = sp <= f["sp_q20"]
            up = (mid > f["hi30"]) & tight
            dn = (mid < f["lo30"]) & tight
            trig = up | dn
            side = np.where(up, 1.0, -1.0)
            stop = np.where(up, mid - f["lo30"], f["hi30"] - mid)
        else:
            raise ValueError(idea)
    ok = trig & np.isfinite(stop) & (stop > 0) & (side != 0)
    ii = np.flatnonzero(ok)
    return [(int(i), float(side[i]), float(stop[i])) for i in ii]


# ------------------------------------------------------------ simulation
def simulate(d: dict, cands, hold: int, extra_cost: float = 0.0, flip_seed=None):
    """One position at a time. Entry at next bar open; exit at the stop or
    after `hold` bars at the close. Returns array of (entry_bar, R, bp)."""
    bo, bh, bl, bc, ao, ah, al, ac = (d[k] for k in ("bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"))
    N = len(bo)
    rs = np.random.default_rng(flip_seed) if flip_seed is not None else None
    out = []
    free_at = 0
    for i, side, sd in cands:
        e = i + 1
        if e < free_at or e + 1 >= N:
            continue
        if rs is not None:
            side = 1.0 if rs.random() < 0.5 else -1.0
        end = min(e + hold, N - 1)
        if side > 0:
            entry = ao[e]
            stop = entry - sd
            seg = bl[e:end + 1]
            hit = np.flatnonzero(seg <= stop)
            if len(hit):
                j = e + hit[0]
                px = min(stop, bo[j])
            else:
                j, px = end, bc[end]
            pnl = px - entry
        else:
            entry = bo[e]
            stop = entry + sd
            seg = ah[e:end + 1]
            hit = np.flatnonzero(seg >= stop)
            if len(hit):
                j = e + hit[0]
                px = max(stop, ao[j])
            else:
                j, px = end, ac[end]
            pnl = entry - px
        pnl -= extra_cost * (ao[e] - bo[e])
        out.append((e, pnl / sd, 1e4 * pnl / entry))
        free_at = j + 7                                  # 60 s cooldown
    return np.array(out).reshape(-1, 3)


GRID = []
for idea in ("BURST_FOLLOW", "BURST_FADE"):
    for k in (1.5, 2):
        for m in (3, 6):
            for H in (5, 15, 60):
                GRID.append((idea, {"k": k, "m": m}, H))
for th in (0.2, 0.3):
    for H in (5, 15, 60):
        GRID.append(("IMBALANCE", {"th": th}, H))
for H in (5, 15):
    GRID.append(("SPREAD_SPIKE_FADE", {}, H))
GRID.append(("TIGHT_SPREAD_BREAKOUT", {}, 60))


def tstat(r):
    return float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))) if len(r) > 2 and r.std() > 0 else 0.0


def main() -> None:
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    OUT = Path(a.out)
    OUT.mkdir(parents=True, exist_ok=True)
    rows, finalists = [], []
    fin_path = OUT / "finalists.json"
    if a.test:
        finalists = json.loads(fin_path.read_text())
        if not finalists:
            print("no finalists: nothing to test")
            return
    for sym in MARKETS:
        d = build_bars(sym)
        if d is None:
            print(sym, "no ticks")
            continue
        days = sorted(d.day.unique())
        n_tr, n_va = int(len(days) * 0.6), int(len(days) * 0.2)
        cut_va, cut_te = days[n_tr], days[n_tr + n_va]
        dayarr = d.day.to_numpy()
        seg = np.where(dayarr < cut_va, 0, np.where(dayarr < cut_te, 1, 2))
        arr = {k: d[k].to_numpy() for k in ("bo", "bh", "bl", "bc", "ao", "ah", "al", "ac")}
        f = features(d)
        print(f"{sym}: {len(days)} days ({days[0].date()} -> {days[-1].date()}), train<{cut_va.date()}, test>={cut_te.date()}", flush=True)
        for idea, p, H in GRID:
            key = f"{sym}|{idea}|{json.dumps(p)}|{H}"
            if a.test and key not in {x['key'] for x in finalists}:
                continue
            cands = signals(f, idea, p)
            tr = simulate(arr, cands, H * 6)
            if len(tr) == 0:
                rows.append({"key": key, "n_tv": 0})
                continue
            s = seg[tr[:, 0].astype(int)]
            if a.test:
                te = tr[s == 2]
                ok = len(te) > 2 and te[:, 1].mean() > 0 and tstat(te[:, 1]) >= 1.65
                print(f"  LOCKED TEST {key}: {len(te)} trades, avg {te[:,1].mean():+.3f}R ({te[:,2].mean():+.2f} bp), "
                      f"t {tstat(te[:,1]):+.2f}, win {100*(te[:,1]>0).mean():.0f}% -> {'PASS' if ok else 'FAIL'}")
                continue
            trn, val, tv = tr[s == 0], tr[s == 1], tr[s <= 1]
            row = {"key": key, "market": sym, "idea": idea, "params": p, "hold_min": H,
                   "n_tv": len(tv), "tr_R": trn[:, 1].mean() if len(trn) else np.nan,
                   "va_R": val[:, 1].mean() if len(val) else np.nan,
                   "tv_R": tv[:, 1].mean() if len(tv) else np.nan, "tv_bp": tv[:, 2].mean() if len(tv) else np.nan,
                   "tv_t": tstat(tv[:, 1]) if len(tv) else 0.0, "tv_win": 100 * (tv[:, 1] > 0).mean() if len(tv) else np.nan}
            if len(tv) >= 100 and row["tr_R"] > 0 and row["va_R"] > 0 and row["tv_t"] >= 3.0:
                tv_idx = set(tr[s <= 1][:, 0].astype(int) - 1)
                cand_tv = [c for c in cands if c[0] in tv_idx]
                null = [simulate(arr, cand_tv, H * 6, flip_seed=k)[:, 1].mean() for k in range(1, SEEDS + 1)]
                p_coin = float(np.mean(np.array(null) >= row["tv_R"]))
                wide = simulate(arr, cand_tv, H * 6, extra_cost=0.25)[:, 1].mean()
                row.update({"p_coin": p_coin, "wide_R": wide})
                if p_coin < 0.05 and wide > 0:
                    finalists.append({"key": key, **{k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in row.items() if k != "key"}})
            rows.append(row)
    if a.test:
        return
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "registry.csv", index=False)
    fin_path.write_text(json.dumps(finalists, indent=1, default=str))
    good = r[r.n_tv >= 100]
    print(f"\n{len(r)} settings tried, {len(good)} with >= 100 trades")
    print(f"train positive: {(good.tr_R > 0).sum()}, train AND validation positive: {((good.tr_R > 0) & (good.va_R > 0)).sum()}")
    print("best 12 by train+validation t:")
    print(good.sort_values("tv_t", ascending=False).head(12)[["market", "idea", "params", "hold_min", "n_tv", "tr_R", "va_R", "tv_R", "tv_bp", "tv_win", "tv_t"]].to_string(index=False))
    print("\nby idea (median train+val avg R, share positive):")
    print(good.groupby("idea").agg(settings=("tv_R", "size"), median_R=("tv_R", "median"), positive=("tv_R", lambda x: f"{100*(x>0).mean():.0f}%")).to_string())
    print(f"\nFINALISTS: {len(finalists)}")
    for x in finalists:
        print("  ", x["key"], f"n {x['n_tv']} R {x['tv_R']:+.3f} t {x['tv_t']:.2f} coin p {x['p_coin']:.2f} +25% spread {x['wide_R']:+.3f}")


if __name__ == "__main__":
    main()
