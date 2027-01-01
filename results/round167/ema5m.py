"""One trade at a time: EMA cross on gold 3m-5m with the 4h 200 + 4h 20/50 + 3:00-12:00 New York checks, stop 1 ATR past the candle, 5R, out after 5 days. Run through tools/round167.py (cost A or B)."""
import os,sys; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round141 as Q,pickle
out={}; v=os.environ["EXN"]
def one(t,j,x,r):
    o=np.argsort(j,kind="stable"); keep=[];busy=-1
    for i in o:
        if j[i]>busy: keep.append(i);busy=x[i]
    return np.array(keep)
def rep(lab,t,r):
    y=pd.DatetimeIndex(t).year; P=[r[(y>=a)&(y<=b)].sum() for a,b in((2017,2022),(2023,2024),(2025,2026))]; e=np.r_[0,np.cumsum(r)]; u=pd.Series(r).groupby(y).sum(); print(f"{v} {lab:26s} n {len(r):5d} win {100*(r>0).mean():.0f}% avg {r.mean():+.3f}R tot {r.sum():+.0f} periods {P[0]:+.0f} {P[1]:+.0f} {P[2]:+.0f} t {r.mean()/r.std()*len(r)**.5:.1f} drop {(np.maximum.accumulate(e)-e).max():.0f}R years up {(u>0).sum()}/{len(u)}",flush=True)
for mins in (4,5):
    m,b=Q.setup("GOLD",mins); sp=m.sp.copy(); r={};x={}; E={n:Q.ema(b["C"],n) for n in range(1,51)}; okk={d:np.flatnonzero(b["grp"][d][2]) for d in (1,-1)}
    for mult,late in ((1,0),(2,0),(1,1)):
        m.sp=sp*mult+(.07 if mult==2 else 0)*0; J=np.minimum(b["j"]+late,m.n-10)
        for d in (1,-1):
            i=okk[d]; px=m.o[J[i]]+(m.sp[J[i]] if d>0 else 0); at=b["side"][d][1][i]; rr,xx=Q.outcomes(m,J[i],d,px,at); r[d]=np.full(b["nb"],np.nan);x[d]=np.zeros(b["nb"],int); r[d][i]=rr[3];x[d][i]=xx[3]
        def book(p,q):
            T=[];
            up=E[p]>E[q]; sw=np.flatnonzero(up[1:]!=up[:-1])+1
            for d in (1,-1): i=sw[(up[sw]==(d>0))]; i=i[b["grp"][d][2][i]]; T.append(pd.DataFrame(dict(j=J[i],t=b["t"][i],r=r[d][i],x=x[d][i],d=d)))
            T=pd.concat(T).dropna().reset_index(drop=True); return T.iloc[one(T.t,T.j.to_numpy(),T.x.to_numpy(),T.r)]
        lab={(1,0):"",(2,0):" 2x cost",(1,1):" 1 min late"}[mult,late]
        for p,q in ((20,50),(8,13),(8,21),(13,21),(3,34),(9,21)): T=book(p,q); rep(f"{mins}m {p}/{q}{lab}",T.t,T.r.to_numpy()); out[mins,p,q,lab]=T
        if (mult,late)==(1,0):
            A=[book(p,q) for p,q in Q.PAIRS[::7]]; z=np.array([[len(t),t.r.mean(),t.r.sum(),t.r.mean()/t.r.std()*len(t)**.5,*[t.r[(t.t>=a)&(t.t<c)].sum() for a,c in(("2017","2023"),("2023","2025"),("2025","2027"))]] for t in A]); print(f"   {mins}m, {len(A)} pairs one at a time: up {100*(z[:,2]>0).mean():.0f}%, all periods {100*(z[:,4:]>0).all(1).mean():.0f}%, median avg {np.median(z[:,1]):+.3f}R, median t {np.median(z[:,3]):.1f}, best t {z[:,3].max():.1f}")
            rng=np.random.default_rng(1); al=pd.concat([pd.DataFrame(dict(j=J[okk[d]],t=b["t"][okk[d]],r=r[d][okk[d]],x=x[d][okk[d]])) for d in (1,-1)]).dropna().reset_index(drop=True); S=[]
            for _ in range(200): k=al.iloc[np.sort(rng.choice(len(al),2200,replace=False))]; k=k.iloc[one(k.t,k.j.to_numpy(),k.x.to_numpy(),k.r)]; S.append((len(k),k.r.mean(),k.r.mean()/k.r.std()*len(k)**.5))
            S=np.array(S); print("   random entries, same checks: n",int(S[:,0].mean()),"avg",S[:,1].mean().round(3),"t middle",np.median(S[:,2]).round(1),"best of 200",S[:,2].max().round(1))
pickle.dump(out,open(f"results/round167/ema5m_{v}.pkl","wb"))
