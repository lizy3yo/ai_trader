"""Bitcoin 5m EMA cross + 4h 200 + 4h 20/50 + hours, one trade at a time. Cost = the copy's spread x mult. argv: mult late"""
import os,sys; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round141 as Q,pickle
v=os.environ["EXN"]; mult,late=float(sys.argv[1]),int(sys.argv[2])
m,b=Q.setup("BTCUSD",5); m.sp=m.sp*mult; J=np.minimum(b["j"]+late,m.n-10); R={};X={}
for d in (1,-1):
    i=np.flatnonzero(b["grp"][d][2]); px=m.o[J[i]]+(m.sp[J[i]] if d>0 else 0); rr,xx=Q.outcomes(m,J[i],d,px,b["side"][d][1][i])
    for z in (2,3): R[d,z]=np.full(b["nb"],np.nan);X[d,z]=np.zeros(b["nb"],int);R[d,z][i]=rr[z];X[d,z][i]=xx[z]
E={n:Q.ema(b["C"],n) for n in range(1,51)}
def one(T):
    T=T.sort_values("j",kind="stable"); keep=[];busy=-1
    for i,(j,x) in enumerate(zip(T.j,T.x)):
        if j>busy: keep.append(i);busy=x
    return T.iloc[keep]
def raw(d,i,z): i=i[b["grp"][d][2][i]]; return pd.DataFrame(dict(j=J[i],t=b["t"][i],r=R[d,z][i],x=X[d,z][i],d=d))
def book(p,q,z): up=E[p]>E[q]; sw=np.flatnonzero(up[1:]!=up[:-1])+1; return one(pd.concat([raw(d,sw[up[sw]==(d>0)],z) for d in (1,-1)]).dropna())
def st(r): return r.mean()/r.std()*len(r)**.5
out={}
for z,lab in ((3,"5R"),(2,"3R")):
    for p,q in ((20,50),)+(((8,13),(8,21),(13,21),(9,21),(3,34)) if late==0 and mult==1 else ()):
        T=book(p,q,z); r=T.r.to_numpy(); y=pd.DatetimeIndex(T.t).year; P=[r[(y>=a)&(y<=c)].sum() for a,c in((2017,2022),(2023,2024),(2025,2026))]; e=np.r_[0,r.cumsum()]; u=T.r.groupby(y).sum(); h=(T.x-T.j)/60
        print(f"{v} x{mult:g} late {late} {p}/{q} {lab} n {len(r)} win {100*(r>0).mean():.0f}% avg {r.mean():+.3f}R t {st(r):.1f} periods {P[0]:+.0f} {P[1]:+.0f} {P[2]:+.0f} drop {(np.maximum.accumulate(e)-e).max():.0f} up {(u>0).sum()}/{len(u)} hold h median {h.median():.1f} mean {h.mean():.1f}",dict(u.round().astype(int)) if p==20 else "",flush=True); out[p,q,lab]=T
if late==0 and mult==1:
    al=pd.concat([raw(d,np.arange(b["nb"]),3) for d in (1,-1)]).dropna().reset_index(drop=True); g=np.random.default_rng(1); S=[one(al.iloc[g.choice(len(al),len(book(20,50,3))*3//2,replace=False)]).r.to_numpy() for _ in range(300)]; a=np.array([s.mean() for s in S]); print("   random, same checks: n",int(np.mean([len(s) for s in S])),"avg",a.mean().round(3),"best of 300",a.max().round(3),"as good",(a>=out[20,50,"5R"].r.mean()).mean()); N=[book(p,q,3).r for p in (16,18,20,22,24) for q in (40,44,47,50)]; print("   20 neighbours: avg",np.round([x.mean() for x in N],2)); pickle.dump(out,open(f"results/round167/btc2050_{v}.pkl","wb"))
