"""Round 157: data of the "First push, Nasdaq 5m" tab on the Trade by hand page ($750 a trade). python results/round157/page.py -> page.json
By hand: push = 30% of yesterday's D1 ATR(14), stop = 2 x MT5's own 5m ATR(14) (simple average). The bot uses the session average, see bot/strategies/first_push.py."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1] / "tools"), str(H.parents[1])]
import numpy as np, pandas as pd, round157 as R
from bot.strategies.first_push import _short_days

m = R.M("US100Cash"); S = R.sessions(m, 570); B = R.candles(m, 5, 0); C, end = B["C"], B["end"]
avg = lambda h, l, c: pd.Series(np.fmax(h, np.r_[c[0], c[:-1]]) - np.fmin(l, np.r_[c[0], c[:-1]])).rolling(14).mean().to_numpy()  # noqa: E731
k = (m.t + 420) // 1440; cut = np.flatnonzero(np.r_[True, k[1:] != k[:-1]]); D1, kd = avg(np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[np.r_[cut[1:], len(k)] - 1]), k[cut]
A = avg(B["H"], B["L"], C)
man = lambda t: pd.Timestamp(int(t), unit="m").tz_localize("America/New_York").tz_convert("Asia/Manila").strftime("%Y-%m-%d %H:%M")  # noqa: E731
rows = []
for day, a, e, O, _ in S:
    f = .3 * D1[np.searchsorted(kd, (m.t[a] + 420) // 1440) - 1]
    if not f > 0: continue
    i, z = np.searchsorted(end, m.t[a] + 5), np.searchsorted(end, day * 1440 + 955)
    mv, hi, lo, mi = C[i:z] - O, B["H"][i:z] - O, O - B["L"][i:z], end[i:z] % 1440
    hit = np.flatnonzero(np.abs(mv) >= f); first = hit[0] if len(hit) else z - i
    w = np.flatnonzero((np.maximum(hi, lo)[:first] >= f) & (mi[:first] <= 870))
    todo = ([("wick", w[0], 1 if hi[w[0]] >= lo[w[0]] else -1)] if len(w) else []) + ([("take" if mi[first] <= 870 else "late", first, 1 if mv[first] > 0 else -1)] if len(hit) and mi[first] <= 945 else [])
    for kind, g, d in todo:
        b = i + int(g); j = int(np.searchsorted(m.t, end[b])); D = 2 * A[b]
        if j >= e - 1: continue
        r = R.walk(m, j, d, [D], e)[3]; px = m.o[j] + (m.sp[j] if d > 0 else 0)
        bad, good = (px - m.l[j:e], m.h[j:e] - px) if d > 0 else (m.h[j:e] + m.sp[j:e] - px, px - m.l[j:e] - m.sp[j:e])
        x = e if -.99 < r < 5 else j + int(np.argmax(bad >= D if r < 0 else good >= 5 * D))
        rows.append((kind, day, d, b, j, x, px, D, r, O, f, i))
T = pd.DataFrame(rows, columns="kind day d b j x px D r O f i".split()); T["t"] = pd.to_datetime(T.day, unit="D")
def ex(q, kind):
    a0, bx = q.i - 5, int(np.searchsorted(end, m.t[q.x], "right")); a1 = min(bx + 4, len(C) - 1); lv = q.O + q.d * q.f; rd = lambda v: [round(float(u), 1) for u in v]  # noqa: E731
    return dict(k=kind, d=int(q.d), R=round(float(q.r), 2), p=round(float(q.px), 1), sl=round(float(q.px - q.d * q.D), 1), tp=round(float(q.px + q.d * 5 * q.D), 1), out=round(float(q.px + q.d * q.r * q.D), 1), s=int(q.b - a0), o=int(min(bx, len(C) - 1) - a0), open=int(q.i - a0), day_open=round(float(q.O), 1), push=round(float(q.f), 1), atr1=round(float(q.f / .3), 1), atr5=round(float(q.D / 2), 1),
                tin=man(end[q.b]), tout=man(m.t[q.x]), c=[rd((B["O"][g], B["H"][g], B["L"][g], C[g], lv, q.O)) for g in range(a0, a1)])
def newest(kind, d, ok, longest=60):
    for q in list(T[(T.kind == kind) & (T.d == d)].itertuples())[::-1]:
        if ok(q.r) and np.searchsorted(end, m.t[q.x]) - q.i <= longest and np.searchsorted(end, m.t[q.x]) - q.b >= 3: return ex(q, kind)
    raise SystemExit(f"no example {kind} {d}")
full, stop, mid = (lambda r: r >= 5), (lambda r: r <= -.99), (lambda r: .8 < r < 4.9)
L = [newest("take", 1, full), newest("take", -1, full), newest("take", 1, mid, 80), newest("take", 1, stop), newest("take", -1, stop), newest("wick", 1, stop), newest("late", -1, lambda r: r < 0, 80)]
stat = {q: dict(n=len(z), win=round(100 * float((z.r > 0).mean())), avg=round(750 * float(z.r.mean()))) for q, z in T.groupby("kind")}; print(stat)
def months(t, u):
    h = pd.DataFrame(dict(y=t.dt.year.to_numpy(), m=t.dt.month.to_numpy(), u=np.asarray(u, float))); P = lambda a: h.pivot_table(index="y", columns="m", values="u", aggfunc=a).reindex(index=range(2016, 2027), columns=range(1, 13)).to_numpy()  # noqa: E731
    run = best = 0
    for v in h.u: run = run + 1 if v <= 0 else 0; best = max(best, run)
    e = h.u.cumsum(); return dict(months=[[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in P("sum")], count=[[None if np.isnan(v) else int(v) for v in r] + [int(np.nansum(r))] for r in P("count")], n=len(h), wins=round(100 * float((h.u > 0).mean())), total=int(round(h.u.sum())), drop=int(round((e.cummax().clip(lower=0) - e).max())), streak=best)
Z = T[T.kind == "take"]; b = pd.read_csv(H.parents[1] / "data/backtests/config_push_us100.csv")
out = dict(ex=L, stat=stat, hand=months(Z.t, 750 * Z.r), bot=months(pd.to_datetime(b.open_time), 750 * b.pnl / b.risk_amount), closed=sorted(str(d) for y in range(2026, 2030) for d in _short_days(y)))
for q in ("hand", "bot"): print(q, {a: v for a, v in out[q].items() if a not in ("months", "count")}, [r[12] for r in out[q]["months"]])
(H / "page.json").write_text(json.dumps(out), encoding="utf-8"); print([(v["k"], v["d"], v["tin"], v["R"], len(v["c"])) for v in L])
