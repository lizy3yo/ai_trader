"""Try to break PO10 on US100: neighbours, shifted candles, late entries, random entries, mirrored prices. python results/round163/check.py -> check.txt"""
import sys; sys.path.insert(0,"tools")
import numpy as np, pandas as pd
from multiprocessing import Pool
import round163 as X
V=(("no stop",X.INF,1),("stop 3",3,1),("stop 3, no 1m exit",3,0)); S="US100Cash"
def line(n,g):
    s=X.stats(g); return f"{n:34} {s.n:4.0f} trades win {s.win:3.0f}% avg {s.avg:+.2f}R total {s.tot:+6.0f}R | {s.p1:+5.0f} / {s.p2:+5.0f} / {s.p3:+5.0f} | t {s.t:4.1f} dd {s.dd:4.0f}"
def go(a):
    kind,kw=a; m=X.M(S,kw.pop("mult",1.0)); dl=kw.pop("delay",0)
    if kind=="mirror":
        r=np.random.default_rng(kw.pop("seed")); s=np.repeat(r.choice([-1,1],m.n//10+1),10)[:m.n]            # 10-minute blocks turned over at random: no direction left
        lc=np.log(m.c); pc=np.r_[np.log(m.o[0]),lc[:-1]]; new=np.cumsum(s*(lc-pc)); b=np.r_[0,new[:-1]]; f=np.log(m.o[0])
        o,h,l=(s*(np.log(q)-pc) for q in (m.o,m.h,m.l)); m.o,m.c=np.exp(f+b+o),np.exp(f+new); m.h,m.l=np.exp(f+b+np.maximum(h,l)),np.exp(f+b+np.minimum(h,l)); m.sp=m.sp*m.c/np.exp(lc)
    if dl:
        at=m.at; m.at=lambda t: at(t+dl)
    R=[]; X.fam_a(m,R,vers=V,**kw); d=pd.DataFrame(R,columns="fam ver sym tin tout d R bp cost".split()); return a[0],str(a[1])+(f" delay {dl}" if dl else ""),{v:g for v,g in d.groupby("ver")}
def rnd(_):
    m=X.M(S); b=m.bars(10); q=m.bars(1); p=X.po(b["C"],b["A"]); p1=X.po(q["C"],q["A"]); f1={1:p1<=-95,-1:p1>=95}; mi=b["end"]%1440; prev=np.r_[0,p[:-1]]; o=[]
    for k in np.flatnonzero((mi>=570)&(mi<=660)&(np.arange(len(p))>300)):
        j=m.at(b["end"][k]); e=int(np.searchsorted(m.t,b["end"][k]//1440*1440+959))
        if j<0 or e<=j+1: continue
        D=3*b["A"][k]; g={d:X.walk(m,j,d,D,X.INF,e,f1[d])[0]/D for d in (1,-1)}; sg=(p[k]>100)&(prev[k]<=100) or (p[k]<-100)&(prev[k]>=-100); o.append((b["end"][k]//1440,mi[k],p[k],bool(sg),g[1],g[-1]))
    return "random","",pd.DataFrame(o,columns="day mi po sig buy sell".split())
if __name__=="__main__":
    J=[("base",{})]+[("level",dict(lv=float(l))) for l in (70,80,90,110,120,130)]+[("candle",dict(tf=t)) for t in (5,6,8,12,15,20)]+[("hours",dict(lo=l,his=(h,))) for l,h in ((570,630),(570,690),(570,720),(580,660),(600,660),(720,870))]+[("1m exit",dict(x1=float(x))) for x in (80,110)]+[("shift",dict(shift=s)) for s in range(1,10)]+[("late",dict(delay=x)) for x in (1,2,5,10)]+[("3x spread",dict(mult=3.0))]+[("mirror",dict(seed=s)) for s in range(12)]
    with Pool(6) as p:
        rr=p.map_async(rnd,[0]); A=p.map(go,J,chunksize=1); W=rr.get()[0][2]
    L=[]
    for v in ("no stop","stop 3","stop 3, no 1m exit"):
        L.append("\n## "+v); mir=[]
        for k,n,g in A:
            for w,x in g.items():
                if w.rsplit(",",1)[0]!=v or (w.endswith("10:00") and k not in("base",)): continue
                if k=="mirror": mir.append(X.stats(x)); continue
                L.append(line(f"{k} {n} {w.rsplit(',',1)[1] if k=='base' else ''}",x))
        z=pd.DataFrame(mir); L.append(f"mirrored prices x{len(z)}: average {z.avg.mean():+.3f}R a trade, total {z.tot.mean():+.0f}R (from {z.tot.min():+.0f} to {z.tot.max():+.0f}), best t {z.t.max():.1f}")
    s=W[W.sig].drop_duplicates("day"); d=np.sign(s.po); real=np.where(d>0,s.buy,s.sell); L.append(f"\nstop 3, first signal of the day: {len(s)} real {real.mean():+.3f}R, other side {np.where(d>0,s.sell,s.buy).mean():+.3f}R")
    r=np.random.default_rng(1); q=np.where(r.random((5000,len(s)))<.5,s.buy.to_numpy(),s.sell.to_numpy()).mean(1); L.append(f"random side at the same minutes: average {q.mean():+.3f}R, as good as real {100*(q>=real.mean()).mean():.2f}%")
    W["z"]=np.where(W.po>0,W.buy,W.sell); L.append("every 10m close 9:30-11:00, side of the PO, by size of PO:"); 
    for a,b in ((0,25),(25,50),(50,75),(75,100),(100,130),(130,999)): x=W[(W.po.abs()>=a)&(W.po.abs()<b)]; L.append(f"   {a}-{b}: {len(x)} closes, {x.z.mean():+.3f}R")
    o=W[~W.day.isin(s.day)&(W.po.abs()<100)]; y=o.groupby("day").z.apply(np.array); t=np.array([np.mean([r.choice(v) for v in y.sample(len(s),random_state=i)]) for i in range(300)]); L.append(f"random minute on other days, side of the PO: average {t.mean():+.3f}R, best of 300 {t.max():+.3f}R")
    print("\n".join(L)); open("results/round163/check.txt","w").write("\n".join(L))
