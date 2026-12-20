"""Round 81: how many dollars a DAY does everything that passed make together on the $1,650 demo ($33 a trade)?

Plan (written before any result): results/ROUND81_PLAN.md
    python tools/round81.py     -> results/round81/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import income_system as IS  # noqa: E402
import round80 as R80  # noqa: E402

R79 = R80.R79
R77, R29 = R79.R77, R79.R29
OUT = ROOT / "results/round81"
ACCT, RISK = 1650.0, 33.0
GOAL = 30.0
PER = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2026-12-01")}
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def income_trades():
    out = []
    for ot, ct, n, R, m2 in IS.EV:
        if ACCT < m2:                           # income_system min-lot rule at 2% (eq0 < m2 * 2 / r)
            continue
        out.append((pd.Timestamp(ot), pd.Timestamp(ct), n, float(R)))
    return out


def crypto_trades():
    out = []
    for s in ("BTCUSD", "ETHUSD"):
        D = pickle.load(open(ROOT / "results/round53/today" / f"sl_{s}.pkl", "rb"))
        for x in D["res"]["SECOND-30M"]:
            out.append((pd.Timestamp(x[1]), pd.Timestamp(x[4]), "Crypto 30-min second leg", float(x[3])))
    return out


def gold_model_trades():
    m = R29.Mkt("GOLD")
    vol = R29._V.pop("GOLD", None)
    C = R77.contexts(m)
    P = R77.prep_tf(m, 30, C)
    cs = np.r_[0.0, np.cumsum(vol)] if vol is not None else None
    vb = (cs[P["last"] + 1] - cs[np.r_[0, P["last"][:-1] + 1]]) if cs is not None else np.ones(P["nb"])
    df = R79.signal_table(m, P, 30, vb)
    tr0 = (df.per == 0).to_numpy()
    sc = R80.fit_scores(df, tr0, "mfe3")
    rows = R80.picked(df, sc >= np.quantile(sc[tr0], 0.8))
    out, skipped = [], 0
    for i in rows:
        if df.risk.iloc[i] > 1.5 * RISK:       # 0.01 lot = 1 ounce would risk more than $49.50
            skipped += 1
            continue
        out.append((pd.Timestamp(m.t[int(df.j.iloc[i])]), pd.Timestamp(m.t[int(df.x.iloc[i])]), "Gold 30-min model",
                    float(df.R.iloc[i])))
    return out, skipped


def day_of(ts):
    d = ts.normalize()
    wd = d.weekday()
    return d + pd.Timedelta(days=7 - wd) if wd >= 5 else d


def stats(tr, a, b):
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    t = [x for x in tr if a <= x[1] < b]
    bd = pd.bdate_range(a, b - pd.Timedelta(days=1))
    if not t:
        return None
    usd = pd.Series([x[3] * RISK for x in t], index=[day_of(x[1]) for x in t]).groupby(level=0).sum()
    daily = usd.reindex(bd, fill_value=0.0)
    wk = daily.resample("W").sum()
    mo = daily.resample("ME").sum()
    eq = daily.cumsum()
    dd = float((eq - eq.cummax().clip(lower=0)).min())
    ev = sorted([(x[0], 1) for x in tr if a <= x[0] < b] + [(x[1], -1) for x in tr if a <= x[0] < b])
    cur = mx = 0
    for _, s in ev:
        cur += s
        mx = max(mx, cur)
    return {"day": float(daily.sum() / len(bd)), "mo": float(mo.mean()), "tpd": len(t) / len(bd),
            "d30": float((daily >= GOAL).mean()), "wk_up": float((wk > 0).mean()), "worst_mo": float(mo.min()),
            "dd": dd, "risk": mx * RISK, "n": len(t)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    inc = income_trades()
    cry = crypto_trades()
    gold, skipped = gold_model_trades()
    last = max(x[1] for x in inc + cry + gold)
    per = {k: (a, min(pd.Timestamp(b), last.normalize() + pd.Timedelta(days=1))) for k, (a, b) in PER.items()}
    say(f"Round 81: dollars a day of everything that passed, together, on $1,650 at ${RISK:.0f} a trade (plan: results/ROUND81_PLAN.md).")
    say(f"Data to {str(last)[:10]}. Gold model trades skipped for the 0.01-lot limit: {skipped}.")
    say("")
    stages = {"S1 income system (7 bots)": inc, "S2 = S1 + crypto 30-min second leg": inc + cry,
              "S3 = S2 + gold 30-min model": inc + cry + gold}
    for lab, tr in stages.items():
        say(lab + ":")
        for p, (a, b) in per.items():
            s = stats(tr, a, b)
            say(f"   {p}: ${s['day']:+.2f} a trading day (${s['mo']:+,.0f} a month), {s['tpd']:.2f} trades a day, days >= $30 "
                f"{s['d30']:.0%}, weeks up {s['wk_up']:.0%}, worst month ${s['worst_mo']:+,.0f}, worst drop ${s['dd']:,.0f}, "
                f"most at risk at once ${s['risk']:,.0f}")
    say("")
    say("Each stream on its own, 2023-26 ($ a trading day):")
    names = sorted({x[2] for x in inc + cry + gold})
    a, b = per["2023-24"][0], per["2025-26"][1]
    allt = inc + cry + gold
    rows = []
    for n in names:
        s = stats([x for x in allt if x[2] == n], a, b)
        if s:
            rows.append((s["day"], n, s))
    for d, n, s in sorted(rows, reverse=True):
        say(f"   {n:26s} ${d:+6.2f} a day ({s['n']} trades, worst month ${s['worst_mo']:+,.0f})")
    s3 = stats(allt, a, b)
    cr = stats(cry, a, b)
    say("")
    say(f"The gap (2023-26): S3 makes ${s3['day']:.2f} a trading day. To average ${GOAL:.0f} a day at the same 2% risk the account "
        f"would need about ${ACCT * GOAL / s3['day']:,.0f} (x{GOAL / s3['day']:.1f}); on $1,650 it would take about "
        f"{(GOAL - s3['day']) / cr['day']:.0f} more streams as good as the crypto 30-min leg (${cr['day']:.2f} a day each), "
        f"and they would have to be unrelated to each other.")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
