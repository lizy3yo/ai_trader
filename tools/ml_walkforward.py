"""Tailored model: walk-forward gradient boosting on 14 markets (plan: results/ML_WALKFORWARD_PLAN.md, written before
any result).

  python tools/ml_walkforward.py features   -> data/ml/bars.pkl (30-minute bars + facts + targets, all markets)
  python tools/ml_walkforward.py dev        -> results/ml/dev.txt (blind 2019-24 walk-forward, the 9 settings, choice)
  python tools/ml_walkforward.py exam       -> results/ml/exam.txt (once: train 2017-24, trade 2025-26; leak check)
"""
from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import stats      # noqa: E402

MARKETS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "ETHUSD",
           "US500Cash", "US100Cash", "US30Cash", "GER40Cash"]
USD_SIGN = {"EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1, "NZDUSD": -1, "USDJPY": 1, "USDCHF": 1, "USDCAD": 1}
HS, THRS = (2, 4, 8), (0.1, 0.2, 0.3)
DATA, OUT = ROOT / "data/ml", ROOT / "results/ml"
FEATS = ["r1", "r2", "r4", "r8", "r16", "r48", "dopen", "dpdh", "dpdl", "dpos", "z20", "rsi2", "rsi14", "atrr", "volr",
         "spr", "hour", "dow", "mkt", "x_spx1", "x_spx4", "x_usd1", "x_usd4", "x_gold1", "x_btc1"]


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def bars(sym):
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    d = d[d.time >= "2016-12-20"]
    t = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(t=t.dt.tz_localize(None)).dropna(subset=["t"]).drop_duplicates("t").set_index("t").sort_index()
    d["sp"] = d.spread.astype(float) * float(econ["point"])
    g = d.resample("30min")
    b = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(),
                      "v": g.tick_volume.sum(), "sp0": g.sp.first(), "sp1": g.sp.last(), "nmin": g.close.count()})
    b = b[b.nmin >= 10].drop(columns="nmin")
    pc = b.c.shift(1)
    tr = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1)
    b["atr"] = tr.rolling(14).mean()
    atr200 = tr.rolling(200).mean()
    for k in (1, 2, 4, 8, 16, 48):
        b[f"r{k}"] = (b.c - b.c.shift(k)) / b.atr
    day = b.index.normalize()
    b["date"] = day
    dopen = b.groupby(day).o.transform("first")
    dhi, dlo = b.groupby(day).h.cummax(), b.groupby(day).l.cummin()
    daily = b.groupby(day).agg(H=("h", "max"), L=("l", "min")).shift(1)
    b["dopen"] = (b.c - dopen) / b.atr
    b["dpdh"] = (b.c - daily.H.reindex(day).to_numpy()) / b.atr
    b["dpdl"] = (b.c - daily.L.reindex(day).to_numpy()) / b.atr
    b["dpos"] = (b.c - dlo) / (dhi - dlo).replace(0, np.nan)
    b["z20"] = (b.c - b.c.rolling(20).mean()) / b.c.rolling(20).std()
    b["rsi2"], b["rsi14"] = rsi(b.c, 2), rsi(b.c, 14)
    b["atrr"] = b.atr / atr200
    b["volr"] = b.v / b.v.rolling(20).mean()
    b["spr"] = b.sp1 / b.atr
    b["hour"] = b.index.hour + b.index.minute / 60 + 0.5          # decision time = bar close
    b["dow"] = b.index.dayofweek
    idx = b.index
    mins = idx.hour * 60 + idx.minute
    for H in HS:
        ent, ex = b.o.shift(-1), b.c.shift(-H)
        tH = pd.Series(idx, index=idx).shift(-H)
        ok = ((tH - idx) == pd.Timedelta(minutes=30 * H)) & (tH.dt.normalize() == day) & \
             ((tH.dt.hour * 60 + tH.dt.minute) <= 16 * 60 + 30)
        b[f"y{H}"] = ((ex - ent) / b.atr).clip(-5, 5).where(ok)
    b["dec"] = (mins >= 150) & (mins <= 930) & (idx >= "2017-01-01")
    b["mkt"] = MARKETS.index(sym)
    b["sym"] = sym
    return b


def features():
    DATA.mkdir(parents=True, exist_ok=True)
    B = {}
    for s in MARKETS:
        t0 = time.time()
        B[s] = bars(s)
        print(f"{s}: {len(B[s]):,} bars ({time.time() - t0:.0f}s)", flush=True)
    spx = B["US500Cash"][["r1", "r4"]]
    usd1 = pd.concat([B[s].r1 * k for s, k in USD_SIGN.items()], axis=1).mean(axis=1)
    usd4 = pd.concat([B[s].r4 * k for s, k in USD_SIGN.items()], axis=1).mean(axis=1)
    for s in MARKETS:
        b = B[s]
        b["x_spx1"], b["x_spx4"] = spx.r1.reindex(b.index).to_numpy(), spx.r4.reindex(b.index).to_numpy()
        b["x_usd1"], b["x_usd4"] = usd1.reindex(b.index).to_numpy(), usd4.reindex(b.index).to_numpy()
        b["x_gold1"] = B["GOLD"].r1.reindex(b.index).to_numpy()
        b["x_btc1"] = B["BTCUSD"].r1.reindex(b.index).to_numpy()
    pickle.dump(B, open(DATA / "bars.pkl", "wb"))


def model():
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200,
                                         l2_regularization=1.0, early_stopping=False,
                                         categorical_features=[FEATS.index("mkt")], random_state=0)


def table(B):
    rows = []
    for s, b in B.items():
        x = b[b.dec].copy()
        x["pos"] = np.flatnonzero(b.dec.to_numpy())
        rows.append(x)
    T = pd.concat(rows)
    T["year"] = T.index.year
    T["ts"] = T.index
    return T.reset_index(drop=True)


def fit_predict(T, H, train_mask, test_mask, shuffle=False):
    tr = T[train_mask & T[f"y{H}"].notna()]
    y = tr[f"y{H}"].to_numpy()
    if shuffle:
        y = np.random.default_rng(1).permutation(y)
    m = model().fit(tr[FEATS].to_numpy(np.float32), y)
    te = T[test_mask]
    return pd.Series(m.predict(te[FEATS].to_numpy(np.float32)), index=te.index), te


def simulate(B, te, pred, H, thr, sx=1.0):
    out = []
    for s, g in te.assign(p=pred.to_numpy()).groupby("sym"):
        b = B[s]
        o, h, l, c, sp0, sp1, atr = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "sp0", "sp1", "atr"))
        busy = -1
        for pos, p, spr, dt in zip(g.pos.to_numpy(), g.p.to_numpy(), g.spr.to_numpy(), g.ts):
            if pos <= busy or abs(p) <= thr or not np.isfinite(spr) or abs(p) <= spr or pos + H >= len(o):
                continue
            if not np.isfinite(b[f"y{H}"].iat[pos]):
                continue
            d = 1 if p > 0 else -1
            e = pos + 1
            ent = o[e] + (sp0[e] * sx if d > 0 else 0.0)
            dist = 1.5 * atr[pos]
            stop = ent - d * dist
            ex, xi = None, pos + H
            for i in range(e, pos + H + 1):
                if d > 0 and l[i] <= stop:
                    ex, xi = (min(stop, o[i]) if i > e else stop), i
                    break
                if d < 0 and h[i] + sp1[i] * sx >= stop:
                    ex, xi = (max(stop, o[i] + sp1[i] * sx) if i > e else stop), i
                    break
            if ex is None:
                ex = c[pos + H] + (sp1[pos + H] * sx if d < 0 else 0.0)
            out.append((dt.normalize(), s, d, (ex - ent) * d / dist))
            busy = xi
    return pd.DataFrame(out, columns=["date", "sym", "dir", "m"])


def summ(t, label):
    if len(t) < 20:
        return f"{label}: n {len(t)}", {}
    s = stats(t.m.to_numpy(float), t.date.to_numpy())
    yrs = t.groupby(t.date.dt.year).m.mean()
    days = pd.bdate_range(t.date.min(), t.date.max()).size
    s["tpd"] = len(t) / max(1, days)
    s["yrs_txt"] = " ".join(f"{y}:{v:+.3f}" for y, v in yrs.items())
    return (f"{label}: n {s['n']} ({s['tpd']:.1f}/day) avg {s['avg']:+.3f}R t {s['td']:+.1f} win {100 * s['win']:.0f}% "
            f"years up {s['yrs_pos']}/{s['yrs']} months up {100 * s['mo_pos']:.0f}% | {s['yrs_txt']}"), s


def dev():
    OUT.mkdir(parents=True, exist_ok=True)
    B = pickle.load(open(DATA / "bars.pkl", "rb"))
    T = table(B)
    L, preds = [], {}
    for H in HS:
        parts = []
        for Y in range(2019, 2025):
            t0 = time.time()
            p, te = fit_predict(T, H, T.year < Y, T.year == Y)
            parts.append(p)
            print(f"H {H} year {Y}: {len(te):,} rows ({time.time() - t0:.0f}s)", flush=True)
        preds[H] = pd.concat(parts)
    pickle.dump(preds, open(DATA / "dev_preds.pkl", "wb"))
    te = T[(T.year >= 2019) & (T.year <= 2024)]
    best, bt = None, -99
    for H in HS:
        for thr in THRS:
            t = simulate(B, te, preds[H].reindex(te.index), H, thr)
            txt, s = summ(t, f"H {H} bars thr {thr}")
            L.append(txt)
            if s and s["tpd"] >= 1 and s["td"] > bt:
                best, bt = (H, thr), s["td"]
    L.append(f"CHOSEN {best}")
    if best:
        H, thr = best
        t = simulate(B, te, preds[H].reindex(te.index), H, thr)
        _, s = summ(t, "")
        g1 = s["avg"] >= 0.05 and s["td"] >= 3 and s["yrs_pos"] >= 4 and s["tpd"] >= 1
        L.append(f"G1 DEVELOPMENT -> {'pass' if g1 else 'FAIL'}")
        for sym, g in t.groupby("sym"):
            L.append("   " + summ(g, sym)[0])
    txt = "\n".join(L)
    print(txt)
    (OUT / "dev.txt").write_text(txt, encoding="utf-8")
    json.dump({"choice": best}, open(OUT / "choice.json", "w"))


def exam():
    B = pickle.load(open(DATA / "bars.pkl", "rb"))
    T = table(B)
    H, thr = json.load(open(OUT / "choice.json"))["choice"]
    L = [f"Chosen in development: H {H} bars, thr {thr}"]
    p, te = fit_predict(T, H, T.year <= 2024, T.year >= 2025)
    t = simulate(B, te, p, H, thr)
    txt, s = summ(t, "EXAM 2025-26")
    L.append(txt)
    t2 = simulate(B, te, p, H, thr, sx=2.0)
    L.append(summ(t2, "EXAM double spread")[0])
    g2 = bool(s) and s["avg"] > 0.03 and s["td"] >= 2 and s["mo_pos"] >= 0.5
    g3 = len(t2) > 0 and t2.m.mean() > 0
    L.append(f"G2 {'pass' if g2 else 'FAIL'} | G3 {'pass' if g3 else 'FAIL'}")
    for sym, g in t.groupby("sym"):
        L.append("   " + summ(g, sym)[0])
    # leak check: shuffled targets, development years
    parts = []
    for Y in range(2019, 2025):
        q, _ = fit_predict(T, H, T.year < Y, T.year == Y, shuffle=True)
        parts.append(q)
    ted = T[(T.year >= 2019) & (T.year <= 2024)]
    ts = simulate(B, ted, pd.concat(parts).reindex(ted.index), H, thr)
    L.append(summ(ts, "G4 leak check (shuffled targets, 2019-24)")[0])
    txt = "\n".join(L)
    print(txt)
    (OUT / "exam.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    {"features": features, "dev": dev, "exam": exam}[sys.argv[1]]()
