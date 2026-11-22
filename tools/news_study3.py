"""News study idea 10 (2026-11-22): the real surprise = actual - forecast (ForexFactory consensus history,
data/forecasts/usd_surprises.csv, matched to the official BLS / Fed dates; user approved collecting it).

Fixed before results:
  surprise z   NFP: (actual - forecast) / robust std (1.4826 x MAD) over 2016-2024 (changed from the plain std
               before reading any trade result: the 2020 misses of millions made 95% of reports 'small'). CPI: core CPI m/m surprise (the number the
               market watches), headline m/m if core matched the forecast; z = surprise / its std.
               FOMC: rate actual - forecast (rarely non-zero; reported only).
  USD side     strong jobs / hot inflation -> dollar up: long USDJPY/USDCHF/USDCAD, short EUR/GBP/AUD/NZD USD,
               short GOLD. CPI also: hot -> short US500/US100/BTC (rates up). NFP: indices/BTC not traded
               (good jobs can be good or bad for stocks).
  check        does the first reaction agree with the surprise? (share of first bars in the USD direction)
  trades       enter AFTER the first reaction: H1 09:00 open (2016-2024 search) and M15 08:45 open
               (2022-2024 search); exits 10:00, 12:00, 16:00, next day 16:00. Real spread + swap.
  groups       all surprises; big ones (|z| >= 1); small (|z| < 0.5); "misread" = the first bar went
               AGAINST the surprise (trade the surprise direction = expect the market to correct).
  exam         2025-01 -> 2025-04 rows of the same file (held back).
Pass: t >= 3, > half of traded markets positive, both halves positive.

  python tools/news_study3.py      -> results/news/summary3.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E                     # noqa: E402
from tools.news_study import Mkt, tstat               # noqa: E402
from tools.news_study2 import USD_SIGN, trade, EXAM   # noqa: E402

OUT = ROOT / "results/news"
LINES: list[str] = []


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


def surprises():
    S = pd.read_csv(ROOT / "data/forecasts/usd_surprises.csv", parse_dates=["date"])
    out = []
    nfp = S[S.series == "Non-Farm Employment Change"].copy()
    v = nfp[nfp.date < EXAM].surprise
    sd = 1.4826 * (v - v.median()).abs().median()        # robust scale: 2020 misses of millions would swamp a std
    for _, x in nfp.iterrows():
        out.append((x.date, "NFP", x.surprise / sd))
    core = S[S.series == "Core CPI m/m"].set_index("date").surprise
    head = S[S.series == "CPI m/m"].set_index("date").surprise
    cpi = pd.Series(np.where(core.reindex(head.index).fillna(0) != 0, core.reindex(head.index), head), index=head.index)
    v = cpi[cpi.index < EXAM]
    sd = 1.4826 * (v - v.median()).abs().median() or v.std()
    for d, v in cpi.items():
        out.append((d, "CPI", v / sd))
    return pd.DataFrame(out, columns=["day", "ev", "z"]), S


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    Z, S = surprises()
    f = S[S.series == "Federal Funds Rate"]
    say(f"Fed decisions with a rate surprise (actual != forecast): {int((f.surprise.abs() > 1e-9).sum())} of {len(f)} -> too few to trade")
    say(f"Surprises: {len(Z)} (NFP {int((Z.ev == 'NFP').sum())}, CPI {int((Z.ev == 'CPI').sum())}), "
        f"zero-surprise releases {int((Z.z == 0).sum())}\n")
    recs = {}
    agree = {"NFP": [], "CPI": []}
    for tf, rel, ent_off in (("h1", 800, 1), ("m15", 830, 1)):
        for m in E.MARKETS:
            M = Mkt(m, tf)
            if not M.ok:
                continue
            B = M.B
            for _, x in Z.iterrows():
                if x.z == 0 or not np.isfinite(x.z):
                    continue
                usd = int(np.sign(x.z))
                if m in USD_SIGN:
                    d = usd * USD_SIGN[m]
                elif x.ev == "CPI":
                    d = -usd
                else:
                    continue
                ir = M.idx(x.day, rel)
                i16 = M.idx(x.day, 1600)
                a = M.datr.get(x.day, np.nan)
                if ir is None or i16 is None or not np.isfinite(a):
                    continue
                first = np.sign(B["c"][ir] - B["o"][ir])
                if tf == "m15":
                    agree[x.ev].append(first == d)
                i_in = ir + ent_off
                days = M.days
                j = days.index(x.day) if x.day in days else None
                inext = M.idx(days[j + 1], 1600) if j is not None and j + 1 < len(days) else None
                stepH = 1 if tf == "h1" else 4
                exits = {"10:00": min(M.idx(x.day, 1000) or i16, i16), "12:00": M.idx(x.day, 1200) or i16, "16:00": i16,
                         "next day 16:00": inext}
                groups = ["all"]
                if abs(x.z) >= 1:
                    groups.append("big |z|>=1")
                if abs(x.z) < 0.5:
                    groups.append("small |z|<0.5")
                if first == -d:
                    groups.append("misread (first bar against the surprise)")
                for ek, io in exits.items():
                    if io is None or io <= i_in:
                        continue
                    r = trade(M, i_in, io, d) / a
                    for g in groups:
                        recs.setdefault((tf, x.ev, g, ek), []).append((m, x.day, r))
    for ev in ("NFP", "CPI"):
        say(f"Check: first 15-minute bar moved the way the {ev} surprise says on {100 * np.mean(agree[ev]):.0f}% of releases (M15)")
    say("")
    rows = []
    for (tf, ev, g, ek), v in recs.items():
        df = pd.DataFrame(v, columns=["m", "day", "r"])
        Sx, X = df[df.day < EXAM], df[df.day >= EXAM]
        n, mu, t = tstat(Sx.r)
        if n < 20:
            continue
        mp = Sx.groupby("m").r.mean()
        h = Sx.sort_values("day").r.to_numpy()
        ok = t >= 3 and (mp > 0).mean() > 0.5 and h[:len(h) // 2].mean() > 0 and h[len(h) // 2:].mean() > 0
        rows.append(dict(chart=tf.upper(), event=ev, group=g, exit=ek, n=n, avg=mu, t=t, mk=f"{int((mp > 0).sum())}/{len(mp)}",
                         h1=h[:len(h) // 2].mean(), h2=h[len(h) // 2:].mean(), ok=ok, exam_n=len(X),
                         exam_avg=X.r.mean() if len(X) else np.nan))
    P = pd.DataFrame(rows).sort_values("t", ascending=False)
    pd.set_option("display.width", 250)
    say(f"{len(P)} surprise variants (search 2016-2024; entry after the first reaction). Passing: {int(P.ok.sum())}."
        f" Positive average: {int((P.avg > 0).sum())}.")
    say(P.round(3).to_string(index=False))
    P.to_csv(OUT / "variants3.csv", index=False)
    (OUT / "summary3.txt").write_text("\n".join(LINES), encoding="utf-8")


if __name__ == "__main__":
    main()
