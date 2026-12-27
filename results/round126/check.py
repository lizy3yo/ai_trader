"""Round 126 check: a plain hour-by-hour account, written separately, against the fast one on random starts and risks. Also margins and the biggest single days."""
import random, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round126 as R


def walk(t, d0, rg, rc, mode, target=0, days=730):
    """mode exam: (result, day) of one phase; mode funded: (paid, how)."""
    w = (rg, rc); T = [z for z in t if z[1] >= d0 * 24]; bal = 0.0; k = 0; live = []; good = 0; paid = 0.0; npay = 0; ev = 0; ins = False; lastp = d0; wins = []; taken = 0.0; acct = 0.0
    prev_ref = 0.0
    for d in range(d0, min(d0 + days, R.ND)):
        ref = prev_ref; day = 0.0; worst = 9.0; mfl = 0.0; dw = []
        for h in range(d * 24, d * 24 + 24):
            fl = 0.0
            for z in [z for z in live if z[2] == h] + [z for z in T[k:k + 9] if z[1] == h == z[2]]:
                v = w[z[0]] * z[5]; bal += v; day += v; dw.append(v); fl += min(v, 0)
            live = [z for z in live if z[2] > h]
            while k < len(T) and T[k][1] == h:
                if T[k][2] > h: live.append(T[k])
                k += 1
            eq = bal + sum(w[z[0]] * z[3][h - z[1]] for z in live); low = bal + sum(w[z[0]] * z[4][h - z[1]] for z in live)
            fl += sum(w[z[0]] * min(z[4][h - z[1]], 0) for z in live)
            worst = min(worst, low, eq); mfl = min(mfl, fl)
        prev_ref = max(bal, eq)
        if mode == "exam":
            if ref - worst >= .04: return "fail day", d
            if worst <= -.10: return "fail total", d
            good += day >= .005 - 1e-12
            if bal >= target - 1e-12 and good >= 3: return "pass", d
            continue
        if ref - worst >= .04: return paid, "day"
        if worst - taken <= -.10: return paid, "total"
        if mfl <= -.01 + 1e-12: ev += not ins; ins = True
        else: ins = False
        if ev >= 4: return paid, "guard"
        g = min(day, .04); taken += day - g; acct += g; good += g >= .005 - 1e-12; wins += dw
        if d - lastp >= 14 and acct > 0 and good >= 4 and wins and max(wins) >= -min(wins):
            a = min(acct, .06) if npay < 2 else acct
            paid += a * (.8, .6, .4, .2)[ev] * .97; acct -= a; taken += a; lastp = d; npay += 1; good = 0; wins = []
    return ("open", d) if mode == "exam" else (paid, "alive")


if __name__ == "__main__":
    t = R.prep(0.0); R.init(t); random.seed(1); bad = [0, 0]; n = 150; kinds = {}
    for _ in range(n):
        c = random.choice(R.COMBO); s = random.choice(R.START)
        a = R.exam(s, *c)
        d, res = s, "pass"
        for tg in (.08, .06):
            left = 730 - (d - s)
            if left < 30 or d >= R.ND - 30: res = "open"; break
            res, x = walk(t, d, *c, "exam", tg, left)
            if res != "pass": break
            d = x + 1
        bad[0] += a[0] != res or (res == "pass" and a[1] != d)
        f, g = R.funded(s, *c), walk(t, s, *c, "funded", days=365)
        bad[1] += f[2] != g[1] or abs(f[0] - g[0]) > 1e-9
        kinds[a[0]] = kinds.get(a[0], 0) + 1; kinds[f[2]] = kinds.get(f[2], 0) + 1
        R.TR["c"].clear()
    L = [f"{n} random starts and risks: exam different {bad[0]}, funded different {bad[1]}; endings seen {kinds}"]
    for c in ((.005, .002), (.0075, .002), (.0075, .003), (.01, .002), (.01, .003)):
        fall, mn, cl, f, _ = R.daily(0, R.ND, *c); k = np.argsort(-fall)[:4]
        B, E = [np.array(c) @ x for x in (R.build(0, R.ND)[0], R.build(0, R.ND)[0] + R.build(0, R.ND)[2])]
        L.append(f"gold {100*c[0]:.2f}% crypto {100*c[1]:.1f}%: worst days " + ", ".join(f"{100*fall[i]:.2f}% {R.G0[i*24]:%Y-%m-%d}" for i in k) + f" (limit 4%) | days with 1% open loss {(f <= -.01 + 1e-12).sum()} | worst drop from the top ${1e5*(np.maximum.accumulate(B) - B).max():,.0f} closed trades | total ${1e5*cl.sum():,.0f}")
    print("\n".join(L)); (ROOT / "results/round126/check.txt").write_text("\n".join(L), encoding="utf-8")
