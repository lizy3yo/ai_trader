"""YouTube hunt batch 5 (2026-11-26). Plan: results/yt_hunt/batch5_PLAN.md (written before testing).

  python tools/yt_batch5_test.py     -> results/yt_hunt/batch5_results.txt + batch5_results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch5_rules as Q         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


def rows_for(markets, tf, fn, loader=None):
    out = []
    for m in markets:
        B = (loader or R23.load)(m, tf)
        if B is None:
            continue
        for r in fn(B):
            r.update(market=m, tf=tf.upper())
            out.append(r)
    return out


def market_sig(markets, tf, fn):
    """fn(B) -> (signals, exit_fn) or signals; runs the standard engine."""
    out = []
    for m in markets:
        B = R23.load(m, tf)
        if B is None:
            continue
        res = fn(B)
        sig, exf = res if isinstance(res, tuple) else (res, None)
        for r in L.run_market(B, sig, exf):
            r.update(market=m, tf=tf.upper())
            out.append(r)
    return out


def med_atr(m, tf):
    B = R23.load(m, tf)
    return float(np.nanmedian(B["atr"]))


def dca_line(key, label, df, ref=None):
    v = df.v
    dd = (v / v.cummax() - 1).min() * 100
    mult = v.iloc[-1] / df.inv.iloc[-1]
    say(f"   {label:32s} invested ${df.inv.iloc[-1]:,.0f} -> ${v.iloc[-1]:,.0f} (x{mult:.1f}), worst account drop {dd:.0f}%")
    B1.RES[key] = {"final": round(float(v.iloc[-1])), "invested": round(float(df.inv.iloc[-1])), "mult": round(float(mult), 2), "dd": round(float(dd), 1)}


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 5 - results (plan: results/yt_hunt/batch5_PLAN.md)\n")
    # 1 Turtle Soup ---------------------------------------------------------------
    say("== 1 Turtle Soup, daily (Strange Labs; Raschke/Connors)")
    for key, lab, kw in (("2d", "20-day, 4 old, exit after 2 days", dict(exit_mode="2d")),
                         ("3R5", "20-day, 4 old, 3R or 5 days", dict(exit_mode="3R5")),
                         ("10d", "10-day, no age, exit day 10", dict(look=10, age=0, exit_mode="10d")),
                         ("half", "10-day, no age, half day 10 / half day 20", dict(look=10, age=0, half_runner=True))):
        B1.summarize(f"afMPvP0YBp4_{key}_us100", rows_for(["US100Cash"], "d1", lambda B, k=kw: Q.turtle_soup(B, **k)), f"US100 D1 {lab}")
        B1.summarize(f"afMPvP0YBp4_{key}", rows_for(E.MARKETS, "d1", lambda B, k=kw: Q.turtle_soup(B, **k)), f"11 markets D1 {lab}")
    # 2 Laguerre ---------------------------------------------------------------------
    say("\n== 2 Laguerre RSI (0.8) pullback above EMA50, London hours, 80-bar exit (Trading Tact)")
    au = med_atr("AUDUSD", "h1")
    mult = 0.0120 / au
    say(f"   120 pips on AUDUSD = {mult:.1f} x median H1 ATR; same multiple used elsewhere")
    lag = lambda B, sh=False: Q.laguerre_pullback(B, stop_atr=(0.0120 if B["m"] == "AUDUSD" else mult * float(np.nanmedian(B["atr"]))), shorts=sh)
    B1.summarize("rIUgbCxHVB0_aud", [dict(r, market="AUDUSD", tf="H1") for r in L.run_market(R23.load("AUDUSD", "h1"), lag(R23.load("AUDUSD", "h1")), None, max_hold=80)], "AUDUSD H1 longs (video)")
    rows = []
    for sh in (False, True):
        rows = []
        for m in E.MARKETS:
            B = R23.load(m, "h1")
            for r in L.run_market(B, lag(B, sh), None, max_hold=80):
                r.update(market=m, tf="H1")
                rows.append(r)
        B1.summarize(f"rIUgbCxHVB0{'_ls' if sh else ''}", rows, f"11 markets H1 {'long + short' if sh else 'longs'}")
    # 3 WAE + Kijun + SSL ---------------------------------------------------------------
    say("\n== 3 Waddah Attar + Kijun + SSL, H4, half at 1 ATR, rest on SSL flip (Trade Pro)")
    rows = market_sig(E.MARKETS, "h4", Q.wae_kijun_ssl)
    df = pd.DataFrame(rows)
    B1.summarize("iOyz01BAGXE", rows, "11 markets H4")
    say(f"      share of trades that reached the first target or better (video counts these as wins?): {100 * (df.R > -0.05).mean():.0f}% (video: 73%)")
    # 4 Connors RSI ------------------------------------------------------------------
    say("\n== 4 Connors RSI < 10 x2 + 50-bar low, buy limit at the low, 60 pips TP = SL (Trading Tact)")
    cad = med_atr("USDCAD", "m15")
    k = 0.0060 / cad
    say(f"   60 pips on USDCAD = {k:.1f} x median M15 ATR")
    B1.summarize("JZXDocEovZ8_cad", rows_for(["USDCAD"], "m15", lambda B: Q.crsi_reversal(B, 0.0060)), "USDCAD M15 (video)")
    B1.summarize("JZXDocEovZ8", rows_for(E.MARKETS, "m15", lambda B: Q.crsi_reversal(B, 0.0060 if B["m"] == "USDCAD" else k * float(np.nanmedian(B["atr"])))), "11 markets M15")
    # 5 S&P momentum -------------------------------------------------------------------
    say("\n== 5 S&P 5-min momentum pullback, long only, flat 15:55 (Profectus AI)")
    for m in ("US500Cash", "US100Cash"):
        scale = 1.0 if m == "US500Cash" else 3.5               # US100 ~3.5x the S&P in points
        for tf, tfm in (("m5", 5), ("m15", 15)):
            for kk in (0.001, 0.002, 0.003):
                for sp_, tp_ in ((3.0, 5.0), (30.0, 50.0)):
                    rows = rows_for([m], tf, lambda B, a=kk, s=sp_ * scale, t=tp_ * scale, f=tfm: Q.spx_momentum(B, a, s, t, f))
                    B1.summarize(f"7uZTV7GBCGM_{m}_{tf}_{kk}_{int(sp_)}", rows, f"{m} {tf.upper()} k {kk} stop/target {sp_ * scale:g}/{tp_ * scale:g}")
    # 6 TQQQ DCA -------------------------------------------------------------------------
    say("\n== 6 TQQQ DCA, $1,000 + $150/month (Henrique Wealth Academy)")
    dca_line("WzH_T2Hbvp8_A", "A: TQQQ only above SMA200", Q.tqqq_dca("A"))
    dca_line("WzH_T2Hbvp8_B", "B: buy only below SMA200, hold", Q.tqqq_dca("B"))
    dca_line("WzH_T2Hbvp8_plain", "plain monthly TQQQ", Q.tqqq_dca("plain"))
    dca_line("WzH_T2Hbvp8_qqq", "plain monthly QQQ", Q.tqqq_dca("plain", ticker="QQQ"))
    dca_line("WzH_T2Hbvp8_spy", "plain monthly SPY", Q.tqqq_dca("plain", ticker="SPY"))
    # 7 BB mean reversion 4h filter ------------------------------------------------------------
    say("\n== 7 Bollinger mean reversion with 4h RSI direction + ADX 1h/4h, 4.5 ATR stop, opposite-band exit (Quant Tactics)")
    B1.summarize("c9-SIpy3dEw_crypto", market_sig(["BTCUSD", "ETHUSD"], "h1", Q.bb_mr_4h), "BTC + ETH H1")
    B1.summarize("c9-SIpy3dEw", market_sig(E.MARKETS, "h1", Q.bb_mr_4h), "11 markets H1")
    (OUT / "batch5_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch5_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
