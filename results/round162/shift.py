"""Do the runners-up survive when the candles start a bit later? python results/round162/shift.py SYM TF HOURS R shift shift ..."""
import sys; sys.path.insert(0, 'tools')
import numpy as np, round162 as R
sym, tf, w, r = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); m = R.M(sym); t0 = m.t; base = R.trend(m); bars = R.M.bars; v = []
def shifted(k):
    def f(self, mins, need, pair):
        if mins != R.TF[tf]: return bars(self, mins, need, pair)
        self.t = t0 - np.timedelta64(k, 'm'); b = bars(self, mins, need, pair); self.t = t0; return b
    return f
for k in map(int, sys.argv[5:]):
    R.M.bars = shifted(k); B = R.trend(m) if tf == '4h' else base
    g = R.book(R.hours(R.signals(m, B, R.TF[tf], rr=(r,)), w), r); u = 750*g[f'r{r}'].to_numpy(); o = np.r_[0, u.cumsum()]; v.append(u.sum())
    print(f"{sym} {tf} {r}R candles {k} min later: {len(u)} trades {100*(u>0).mean():.0f}% ${u.sum():,.0f} drop {(np.maximum.accumulate(o)-o).max():,.0f}")
print('average of the shifted ones', round(np.mean(v[1:])), 'up in', sum(x > 0 for x in v[1:]), 'of', len(v) - 1)
