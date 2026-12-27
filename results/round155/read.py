"""python results/round155/read.py SYM -> the whole table of versions for one market"""
import itertools, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
D=Path(__file__).parent; SYM=sys.argv[1]
T=pickle.load(open(D/f"{SYM}.pkl","rb"))
yr=pd.DatetimeIndex(T.t).year.to_numpy(); P=np.digitize(yr,[2023,2025]); MONTHS=(T.t.iloc[-1]-T.t.iloc[0]).days/30.44
B4={"S":T.S4==1,"E":T.E4==1,"none":T.S4>-9,"against":T.S4==-1}
B30={"S":T.S30==-1,"E":T.E30==-1,"none":T.S4>-9}
ZN={k:T[k] for k in ("SD30m","SD1h","SD4h","SDb30m","SDb1h","SDb4h")}
ZN|={"SDany":T.SD30m|T.SD1h|T.SD4h,"SDbany":T.SDb30m|T.SDb1h|T.SDb4h}
TP={"none":T.S4>-9,"A":T.A,"X":T.X,"AorX":T.A|T.X}
HR={"all":T.S4>-9,"3-10":(T.mins>=180)&(T.mins<600),"NY":(T.mins>=570)&(T.mins<720)}
EX=[("VF",0),("VF",1),("VM",0),("VM",1),("WF",0),("WF",1),("1.5",0),("2",0),("3",0)]
def book(mask,ex,st,need):
    r=T["r"+ex+st].to_numpy(float); ok=mask&np.isfinite(r)
    if need: ok&=T["rr"+("WF" if ex=="WF" else "VF")+st].to_numpy()>=need
    i=np.flatnonzero(ok); j=T.j.to_numpy()[i]; x=np.nan_to_num(T["x"+ex+st].to_numpy(float)[i]); keep=[];busy=-1
    for n in range(len(i)):
        if j[n]>busy: keep.append(i[n]); busy=x[n]
    return np.array(keep,int),r
def row(k,r):
    v=750*r[k]; o=np.r_[0,v.cumsum()]; dd=(np.maximum.accumulate(o)-o).max(); p=P[k]
    return dict(n=len(k),win=100*(v>0).mean() if len(k) else 0,usd=v.sum(),avg=v.mean() if len(k) else 0,dd=dd,mo=v.sum()/MONTHS,p1=v[p==0].sum(),p2=v[p==1].sum(),p3=v[p==2].sum())
if __name__=="__main__":
    out=[]
    M={k:tuple(np.asarray(a) for a in v.values()) for k,v in dict(a=B4,b=B30,c=ZN,d=TP,e=HR).items()}
    for (a,A),(b,B),(c,C),(d,Q),(e,H) in itertools.product(*(x.items() for x in (B4,B30,ZN,TP,HR))):
        m=(np.asarray(A)&np.asarray(B)&np.asarray(C)&np.asarray(Q)&np.asarray(H))
        for st in "ab":
            for ex,need in EX:
                k,r=book(m,ex,st,need); out.append(dict(b4=a,b30=b,zone=c,tape=d,hr=e,stop=st,ex=ex,need=need,**row(k,r)))
    R=pd.DataFrame(out); R["per100"]=100*R.mo/R.dd.clip(lower=1); R["video"]=R.b4.isin(["S","E"])&R.b30.isin(["S","E"])
    R["ok"]=(R.n>=100)&(R[["p1","p2","p3"]]>0).all(axis=1)&(R.per100>=5)
    R.to_pickle(D/f"{SYM}_versions.pkl")
    V=R[R.video]; big=V[V.n>=100]
    lit=R[(R.b4=="S")&(R.b30=="S")&(R.zone=="SDany")&(R.tape=="AorX")&(R.hr=="all")&(R.stop=="a")&(R.ex=="VF")&(R.need==0)].iloc[0]
    print(f"== {SYM} {str(T.t.iloc[0])[:7]} on | shifts {len(T)} | literal: {lit.n} trades, {lit.win:.0f}% wins, ${lit.usd:,.0f}, avg ${lit.avg:.0f}, drop ${lit.dd:,.0f}, periods {lit.p1:,.0f}/{lit.p2:,.0f}/{lit.p3:,.0f}")
    print(f"   video versions {len(V)}, with 100+ trades {len(big)}, making money {100*(big.usd>0).mean():.0f}%, middle avg ${big.avg.median():.0f}, pass {big.ok.sum()} | control versions pass {R[~R.video].ok.sum()} of {(R[~R.video].n>=100).sum()}")
    if "full" in sys.argv:
        w=big.assign(tot=big.avg*big.n)
        for col in ("b4","b30","zone","tape","hr","stop","ex"):
            g=big.groupby(col); print("  ",col,{k:(len(x),round(x.avg.median()),round(x.win.median())) for k,x in g})
        a=R[(R.n>=100)]; print("   all incl. controls b4",{k:round(x.avg.median()) for k,x in a.groupby("b4")},"b30",{k:round(x.avg.median()) for k,x in a.groupby("b30")})
        print(big.sort_values("per100",ascending=False).head(12).round(1).drop(columns=["video"]).to_string(index=False))
