"""E: gold straddle on XM's real ticks (99 days, Jun-Nov 2026): 1m ATR7 >= 2x its 288-bar average; buy stop $1 over the ask, sell stop $1 under the bid, $1 stop, $1 trail; fills at the next tick's real price."""
import numpy as np, pandas as pd, glob
from multiprocessing import Pool
def day(f):
    z=np.load(f); return z["time_msc"],z["bid"],z["ask"]
def run(a):
    k,s0,late=a; F=sorted(glob.glob("data/ticks/gold_*.npz")); D=[day(f) for f in F]; t=np.concatenate([x[0] for x in D]); b=np.concatenate([x[1] for x in D]); q=np.concatenate([x[2] for x in D]); o=np.argsort(t,kind="stable"); t,b,q=t[o],b[o],q[o]
    mn=t//60000; c=np.flatnonzero(np.r_[True,mn[1:]!=mn[:-1]]); H,L,C=np.maximum.reduceat(b,c),np.minimum.reduceat(b,c),b[np.r_[c[1:],len(b)]-1]; pc=np.r_[C[0],C[:-1]]; A=pd.Series(np.fmax(H,pc)-np.fmin(L,pc)).rolling(7).mean(); go=(A>=k*A.rolling(288).mean()).to_numpy(); R=[]; busy=0
    for i in np.flatnonzero(go[:-1]):
        j=c[i+1]
        if j<busy or t[j]-t[j-1]>60000: continue
        up,dn=q[j]+1,b[j]-1; e=min(j+20000,len(t)); w=slice(j,e); u,v=q[w]>=up,b[w]<=dn; x,y=(int(np.argmax(g)) if g.any() else 1<<40 for g in(u,v)); n=min(x,y)
        if n>=1<<40 or t[j+n]-t[j]>60000: continue
        d=1 if x<y else -1; n=j+n
        if late: n=min(int(np.searchsorted(t,t[n]+late)),len(t)-1)
        E=q[n] if d>0 else b[n]; e=min(n+60000,len(t)-1); px=b[n:e] if d>0 else -q[n:e]; pk=np.maximum.accumulate(np.maximum(px,(E if d>0 else -E)-0)); g=px<=pk-s0; g[0]=False; m=n+(int(np.argmax(g)) if g.any() else e-n-1)
        if late: m=min(int(np.searchsorted(t,t[m]+late)),len(t)-1)
        R.append(((b[m]-E) if d>0 else (E-q[m]),t[n])); busy=m+1
    R=np.array(R); r=R[:,0]; half=np.array_split(r,2); return f"vol {k}x, stop/trail ${s0}, delay {late} ms: {len(r)} trades, win {100*(r>0).mean():.0f}%, {r.mean():+.2f} $/oz a trade, total {r.sum():+.0f}, PF {r[r>0].sum()/-r[r<0].sum():.2f}, halves {half[0].sum():+.0f} / {half[1].sum():+.0f}, usual spread {np.median(q-b):.2f}"
if __name__=="__main__":
    with Pool(3) as p: L=p.map(run,[(2,1,0),(2,1,200),(3,1,0),(2,3,0),(3,3,0),(2,5,200)],chunksize=1)
    print("\n".join(L)); open("results/round163/straddle.txt","w").write("\n".join(L))
