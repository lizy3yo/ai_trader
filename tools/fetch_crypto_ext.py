"""Download free public crypto history that XM prices do not contain (approved by the user 2026-11-30).

    python tools/fetch_crypto_ext.py   ->  data/crypto_ext/*.csv

- Funding rates (every 8 hours): BitMEX XBTUSD (from 2016) and ETHUSD (from 2018), Binance BTCUSDT / ETHUSDT perpetuals
  (from 2019). Public endpoints, no account, no key.
- Implied volatility: Deribit DVOL index for BTC and ETH (hourly, from 2021).
No personal data is sent; a generic User-Agent is used. Responses are parsed as JSON only.
"""
from __future__ import annotations

import csv
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/crypto_ext"
UA = {"User-Agent": "research-script/1.0", "Accept": "application/json"}
NOW_MS = int(time.time() * 1000)


def get(url, params):
    q = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers=UA), timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:   # noqa: BLE001 - retry network hiccups, then give up
            if attempt == 4:
                raise RuntimeError(f"{q}: {e}") from e
            time.sleep(5 * (attempt + 1))


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows, {rows[0][0] if rows else '-'} .. {rows[-1][0] if rows else '-'}", flush=True)


def bitmex(symbol, start):
    rows, seen, t = [], set(), start
    while True:
        page = get("https://www.bitmex.com/api/v1/funding",
                   {"symbol": symbol, "count": 500, "reverse": "false", "startTime": t})
        new = [p for p in page if p["timestamp"] not in seen]
        if not new:
            break
        for p in new:
            seen.add(p["timestamp"])
            rows.append((p["timestamp"][:19].replace("T", " "), p["fundingRate"]))
        t = new[-1]["timestamp"]
        time.sleep(2.5)             # unauthenticated limit is about 30 requests a minute
        if len(page) < 500:
            break
    return rows


def binance(symbol, start_ms):
    rows, t = [], start_ms
    while t < NOW_MS:
        page = get("https://fapi.binance.com/fapi/v1/fundingRate", {"symbol": symbol, "startTime": t, "limit": 1000})
        if not page:
            break
        for p in page:
            ts = datetime.fromtimestamp(p["fundingTime"] / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            rows.append((ts, float(p["fundingRate"])))
        t = page[-1]["fundingTime"] + 1
        time.sleep(0.5)
        if len(page) < 1000:
            break
    return rows


def dvol(currency, start_ms):
    rows, end = {}, NOW_MS
    while end > start_ms:
        r = get("https://www.deribit.com/api/v2/public/get_volatility_index_data",
                {"currency": currency, "start_timestamp": start_ms, "end_timestamp": end, "resolution": 3600})
        data = r["result"]["data"]
        if not data:
            break
        for ts, o, h, l, c in data:
            rows[ts] = (o, h, l, c)
        cont = r["result"].get("continuation")
        if not cont or cont >= end:
            break
        end = cont
        time.sleep(0.3)
    out = []
    for ts in sorted(rows):
        o, h, l, c = rows[ts]
        out.append((datetime.fromtimestamp(ts / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), o, h, l, c))
    return out


def main():
    jobs = [
        ("funding_bitmex_xbtusd.csv", lambda: bitmex("XBTUSD", "2016-05-01")),
        ("funding_bitmex_ethusd.csv", lambda: bitmex("ETHUSD", "2018-07-01")),
        ("funding_binance_btcusdt.csv", lambda: binance("BTCUSDT", 1567296000000)),   # 2019-09-01
        ("funding_binance_ethusdt.csv", lambda: binance("ETHUSDT", 1567296000000)),
    ]
    for name, fn in jobs:
        try:
            write(name, ["time_utc", "funding_rate"], fn())
        except Exception as e:   # noqa: BLE001
            print(f"{name}: FAILED {e}", flush=True)
    for cur in ("BTC", "ETH"):
        name = f"dvol_{cur.lower()}_h1.csv"
        try:
            write(name, ["time_utc", "open", "high", "low", "close"], dvol(cur, 1609459200000))   # from 2021-01-01
        except Exception as e:   # noqa: BLE001
            print(f"{name}: FAILED {e}", flush=True)


if __name__ == "__main__":
    main()
