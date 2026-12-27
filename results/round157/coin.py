"""Is the simulator fair? Same strategy on a coin-flip market: every minute (move and gap) mirrored at random, so no trend can exist.  python coin.py seed..."""
import sys; sys.path[:0]=["tools"]
import numpy as np, round157 as R
M0=R.M
class F(M0):
    def __init__(s,sym,mult=1.0):
        super().__init__(sym,mult); rng=np.random.default_rng(SEED); n=len(s.t); f=rng.choice([1.,-1.],n)
        g=np.r_[0,s.o[1:]/s.c[:-1]-1]*rng.choice([1.,-1.],n); a,h,l=s.c/s.o-1,s.h/s.o-1,s.l/s.o-1
        lo=np.cumsum(np.log1p(g)+np.r_[0,np.log1p(f[:-1]*a[:-1])]); sc=s.o/ (s.o[0]*np.exp(lo)); o=s.o[0]*np.exp(lo)
        s.sp=s.sp/s.c*o; s.o,s.c,s.h,s.l=o,o*(1+f*a),o*(1+np.where(f>0,h,-l)),o*(1+np.where(f>0,l,-h))
R.M=F
for SEED in map(int,sys.argv[1:]):
    T=R.run("US100Cash",tfs=(5,),push=(.35,)); g=T[T.kind=="E0"]; r=g["S2 5"]
    print(f"coin-flip market {SEED}: {len(r)} trades {100*(r>0).mean():.0f}% ${750*r.sum():,.0f}  a trade {r.mean():+.3f}R, cost {-(g.sp/g.DS2).mean():.3f}R",flush=True)
