"""YouTube hunt batch 32 (plan: results/yt_hunt/batch32_PLAN.md, written before testing)."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402
say, tstat = B1.say, B1.tstat


def signal(h, l, c):
    hi10 = pd.Series(h).rolling(10).max().shift(1).to_numpy()
    lo10 = pd.Series(l).rolling(10).min().shift(1).to_numpy()
    low_half = c < lo10 + 0.5 * (hi10 - lo10)
    brk = c > hi10
    last_low = pd.Series(np.where(low_half, np.arange(len(c)), np.nan)).ffill().to_numpy()
    return brk & (np.arange(len(c)) - last_low <= 5) & (np.arange(len(c)) - last_low >= 1)


def spy_trades(o, h, l, c, a, sig, mode):
    out, i, n = [], 0, len(c)
    while i < n - 2:
        if not sig[i]:
            i += 1
            continue
        k = i + 1
        e = o[k]
        if mode == "A":
            tp, sl = e * 1.5, e * 0.8
        elif mode == "C":
            tp, sl = e + 3 * a[i], e - 2 * a[i]
        j, ex = k, None
        while j < n:
            if mode in ("A", "C"):
                if l[j] <= sl: ex = min(sl, o[j]) if j > k else sl; break
                if h[j] >= tp: ex = max(tp, o[j]) if j > k else tp; break
            elif j >= k + 9:
                ex = c[j]; break
            j += 1
        if ex is None: ex, j = c[-1], n - 1
        out.append(ex * 0.9995 / (e * 1.0005) - 1)
        i = j + 1
    return np.array(out)


def main():
    B1.RES.clear(); B1.LINES.clear()
    say("yVxQW16BotI close-rank dip then new 10-day closing high")
    d = B1.etf("SPY")
    o, h, l, c = (d[k].to_numpy() for k in ("AOpen", "AHigh", "ALow", "AClose"))
    pc = np.r_[np.nan, c[:-1]]
    a = pd.Series(np.nanmax(np.vstack([h - l, abs(h - pc), abs(l - pc)]), axis=0)).rolling(14).mean().to_numpy()
    sig = signal(h, l, c)
    rng = np.random.default_rng(32)
    for mode, lab in (("A", "video exits +50% / -20%"), ("B", "out after 10 days"), ("C", "stop 2 ATR, target 3 ATR")):
        r = spy_trades(o, h, l, c, a, sig, mode)
        k, mu, tt = tstat(r)
        p = len(r) / len(c)
        rand = np.array([(lambda x: x.mean() if len(x) else np.nan)(spy_trades(o, h, l, c, a, rng.random(len(c)) < p, mode)) for _ in range(300)])
        beat = 100 * np.nanmean(mu > rand)
        ok = tt >= 3 and mu > np.nanpercentile(rand, 95)
        say(f"   SPY {lab}: {k} trades, win {100*np.mean(r>0):.0f}%, avg {100*mu:+.2f}%, t {tt:+.1f}, beats {beat:.0f}% of random entries"
            f" (random avg {100*np.nanmean(rand):+.2f}%) -> {'PASS' if ok else 'fail'}")
        B1.RES[f"yVxQW16BotI_SPY_{mode}"] = {"trades": int(k), "avg_pct": round(100*mu, 3), "t": round(float(tt), 2), "beat": round(float(beat), 1), "pass": bool(ok)}
    rows = []
    for m in E.MARKETS:
        B = R23.load(m, "d1")
        s = signal(B["h"], B["l"], B["c"])
        busy = -1
        for i in np.flatnonzero(s):
            if i <= busy or i + 1 >= B["n"] or not np.isfinite(B["atr"][i]): continue
            k = i + 1; fp = B["o"][k] + B["sp"][k]; risk = 2 * B["atr"][i]
            R, ex = L.walk_custom(B, k, 1, fp, fp - risk, None, [(fp + 1.5 * risk, 1.0)], False, B["n"] - 1)
            if np.isfinite(R):
                rows.append({"ny": pd.Timestamp(B["t"][k]), "dir": 1, "R": R, "market": m, "tf": "D1", "coin": L.coin_matched(B, k, ex, risk)})
                busy = ex
    B1.summarize("yVxQW16BotI_11", rows, "11 markets D1 (exit C)")
    (ROOT / "results/yt_hunt/batch32_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (ROOT / "results/yt_hunt/batch32_results.json").write_text(json.dumps(B1.RES, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
