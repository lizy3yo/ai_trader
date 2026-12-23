"""December prices from Yahoo (MT5 closed), moved to XM server time and XM price level, joined to our XM history. -> results/december/*.pkl
Futures give the 24-hour path; each day is scaled to the cash index / GLD so contract rolls do not matter; the last scale step is measured on the XM overlap 23-27 Nov."""
import io, sys, warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]; OUT = Path(__file__).parent
CUT = pd.Timestamp("2026-11-27 12:00")
MK = {"US100Cash": ("NQ=F", "^NDX", "1m"), "US500Cash": ("ES=F", "^GSPC", "1m"), "GOLD": ("GC=F", "GLD", "30m"), "JP225Cash": ("NIY=F", "^N225", "1h"),
      "BTCUSD": ("BTC-USD", None, "1h"), "ETHUSD": ("ETH-USD", None, "1h")}


def yh(tk, iv):
    now = pd.Timestamp.now(tz="UTC"); parts = []
    if iv == "1m":
        a = now.floor("D") - pd.Timedelta(days=28)
        while a < now:
            parts.append(yf.Ticker(tk).history(start=a, end=min(a + pd.Timedelta(days=7), now), interval="1m", prepost=False)); a += pd.Timedelta(days=7)
    else:
        parts.append(yf.Ticker(tk).history(start=pd.Timestamp("2026-11-10", tz="UTC"), end=now, interval=iv, prepost=False))
    d = pd.concat([p for p in parts if len(p)]); d.index = d.index.tz_convert("Europe/Athens").tz_localize(None)
    d = d[~d.index.duplicated()].sort_index()[["Open", "High", "Low", "Close", "Volume"]]; d.columns = ["open", "high", "low", "close", "tick_volume"]
    return d


def tail(path, mb=14):
    with open(path, "rb") as f:
        head = f.readline().decode().strip().split(","); f.seek(0, 2); f.seek(max(0, f.tell() - mb * 2**20)); f.readline(); b = f.read()
    d = pd.read_csv(io.BytesIO(b), names=head, parse_dates=["time"]).set_index("time")
    return d[["open", "high", "low", "close", "tick_volume", "spread"]].astype(float)


def rs(d, rule):
    a = {"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}
    if "spread" in d: a["spread"] = "median"
    return d.resample(rule).agg(a).dropna(subset=["open"])


def one(sym):
    fut, cash, iv = MK[sym]
    y = yh(fut, iv); note = []
    if cash:
        c = yh(cash, iv); j = (c.close / y.close.reindex(c.index)).dropna(); r = j.groupby(j.index.normalize()).median()
        k = r.reindex(y.index.normalize(), method="ffill").bfill().to_numpy()
        y = y.mul(1).assign(**{q: y[q] * k for q in ("open", "high", "low", "close")})
    m = tail(ROOT / f"data/m1/{sym.lower()}_m1.csv")
    rule = {"1m": "1min", "30m": "30min", "1h": "1h"}[iv]
    x = rs(m, rule); j = (x.close / y.close.reindex(x.index)).dropna()["2026-11-20":]
    s = j.median(); y[["open", "high", "low", "close"]] *= s
    err = (x.close / y.close.reindex(x.index) - 1).dropna()["2026-11-20":].abs() * 100
    note.append(f"{sym}: overlap {len(j)} bars, scale {s:.5f}, typical gap to XM {err.median():.3f}% (95%: {err.quantile(.95):.3f}%), Yahoo {y.index[0]} -> {y.index[-1]}, days since 30 Nov {y['2026-11-30':].index.normalize().nunique()}, XM ends {m.index[-1]}")
    y["spread"] = m.spread.median()
    out = {}
    for tf, ru in {"US100Cash": {"M1": "1min"}, "US500Cash": {"M1": "1min", "D1": "1D"}, "GOLD": {"M30": "30min", "H1": "1h"}, "JP225Cash": {"D1": "1D"}, "BTCUSD": {"H4": "4h"}, "ETHUSD": {"H4": "4h"}}[sym].items():
        cut = m.index[-1].floor(ru) if tf != "D1" else pd.Timestamp("2026-11-27")
        new = rs(pd.concat([m[m.index < CUT], y[y.index >= CUT]]), ru)
        if tf == "M1": out[tf] = new
        else:
            old = tail(ROOT / f"data/{sym.lower()}_{tf.lower()}.csv", 40); c0 = old.index[-2]
            out[tf] = pd.concat([old[old.index < c0], new[new.index >= c0]])
        if tf == "D1": out[tf] = out[tf][out[tf].index.dayofweek < 5]
    pd.to_pickle(out, OUT / f"{sym}.pkl"); return note[0]


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as p:
        t = "\n".join(p.map(one, MK))
    print(t); (OUT / "data.txt").write_text(t, encoding="utf-8")
