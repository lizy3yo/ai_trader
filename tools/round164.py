"""Round 164: 8/13/21 first cross on gold 5m. Plan: results/ROUND164_PLAN.md    python tools/round164.py"""
import pickle,sys,time
from multiprocessing import Pool
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parent))
import round162 as Z
OUT=Z.ROOT/"results/round164"; EX=("r1","r2","r3","r4","r5","back")

def lines(b):
    return [Z.ema(b["C"],k) for k in (8,13,21)]

def events(b,d):
    a,m,g=(d*v for v in lines(b)); up=a>m; full=up&(m>g); opp=(a<m)&(m<g)
    A=np.r_[False,up[1:]&~up[:-1]]; B=np.r_[False,full[1:]&~full[:-1]]; lo=Z.last(opp)
    fr=lambda v:v&(lo>Z.bk(Z.last(v)))&(lo>=0)
    return A,B,fr(A),fr(B),~up

def run(a):
    sx,tr,pool=a; m=Z.M("GOLD"); m.sp=m.sp*sx; B4=Z.trend(m); b=m.bars(5,1,(8,13)); nb=b["nb"]; n=np.arange(nb)
    k4=np.searchsorted(B4["end"],b["end"],"right")-1; ok=(n>=260)&(k4>=260)&(b["atr"]>0)&(b["end"]<m.n-1)&(n<nb-1); rows=[]; rng=np.random.default_rng(164+pool)
    for d in (1,-1):
        A,B,fA,fB,off=events(b,d); side=B4["side"][k4]==d; nxoff=np.r_[Z.next_true(off),nb]
        for e,v,f in (("A",A,fA),("B",B,fB)):
            if pool and e=="B": continue
            w=ok&(side if tr else True)
            i=np.flatnonzero(w&v) if not pool else np.sort(rng.choice(np.flatnonzero(w),pool,replace=False))
            j=b["end"][i]; px=m.o[j]+(m.sp[j] if d>0 else 0); at=b["atr"][i]
            dist=np.maximum((px-(b["L"][i]-at)) if d>0 else (b["H"][i]+at-px),.5*at)
            end=np.minimum(np.searchsorted(m.t,m.t[j]+30*Z.D1),m.n-1)
            if tr:
                nx=np.r_[Z.next_true(B4["side"]!=d),B4["nb"]]; lim=np.r_[B4["end"],m.n-1][nx[np.minimum(k4[i]+1,B4["nb"])]]; end=np.minimum(end,np.maximum(lim,j+1))
            bx=nxoff[np.minimum(i+1,nb)]; eb=np.minimum(end,np.maximum(np.r_[b["end"],m.n-1][bx],j+1)); per=(m.lng if d>0 else m.sht)*px/m.ref
            q=dict(i=i,d=np.full(len(i),d),j=j,t=m.t[np.minimum(j,m.n-1)],px=px,dist=dist,e=e,fresh=f[i],ord=B4["ord"][k4[i]]==d,hr=pd.DatetimeIndex(m.t[j]).hour)
            for r in EX:
                R=1e6 if r=="back" else int(r[1]); en=eb if r=="back" else end
                z=[m.leg(int(x),p,d,p-d*s,max(int(y),int(x)+1),p+d*R*s) for x,p,s,y in zip(j,px,dist,en)]
                val=np.array([x[0] for x in z],float); xx=np.array([x[1] for x in z],int); cost=0 if sx==0 else ((m.cum[m.rk[xx]]-m.cum[m.rk[j]])*per-.07)
                q[r]=((val-px)*d+cost)/dist; q["x"+r]=xx
            rows.append(pd.DataFrame(q))
    T=pd.concat(rows).sort_values(["j","e"]).reset_index(drop=True); T["xt"]=0; T["sx"]=sx; T["tr"]=tr; T["pool"]=pool; return T

def pick(T,e,fresh,trend,gold,r):
    q=T[(T.e==e)]; q=q[q.fresh] if fresh else q; q=q[q.ord] if trend=="200+20/50" else q; q=q[(q.hr>=3)&(q.hr<10)] if gold else q
    busy=-1;k=[]
    for n,(j,x) in enumerate(zip(q.j.to_numpy(),q["x"+r].to_numpy())):
        if j>busy: k.append(n); busy=x
    q=q.iloc[k]; return pd.DataFrame(dict(t=q.t.to_numpy(),d=q.d.to_numpy(),R=q[r].to_numpy(),dist=q.dist.to_numpy(),i=q.i.to_numpy(),j=q.j.to_numpy(),x=q["x"+r].to_numpy()))

if __name__=="__main__":
    t0=time.time(); OUT.mkdir(exist_ok=True)
    jobs=[(s,tr,0) for s in (1.,1.5,0.) for tr in (1,0)]+[(1.,1,15000),(1.,0,15000)]
    with Pool(8) as p: G=p.map(run,jobs,chunksize=1)
    pickle.dump(dict(zip(jobs,G)),open(OUT/"trades.pkl","wb")); print([(j,len(g)) for j,g in zip(jobs,G)],round(time.time()-t0),"s")
