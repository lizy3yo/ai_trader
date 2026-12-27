"""python results/round156/read.py SYM [full]"""
import itertools, pickle, sys, glob
from pathlib import Path
import numpy as np, pandas as pd
D=Path(__file__).parent; TFO=["1m","3m","5m","15m","30m","1h","4h"]
K=["tf","state","near","leg","ent","stop","tp","trend","hr"]
def load(sym): return {tf:pickle.load(open(D/f"{sym}_{tf}.pkl","rb")) for tf in TFO if (D/f"{sym}_{tf}.pkl").exists()}
def book(j,x):
    keep,busy=[],-1
    for n,(a,b) in enumerate(zip(j.tolist(),x.tolist())):
        if a>busy: keep.append(n); busy=b
    return np.array(keep,int)
def stat(v,p,mon):
    o=np.r_[0,v.cumsum()]; dd=(np.maximum.accumulate(o)-o).max() if len(v) else 0
    return dict(n=len(v),win=100*(v>0).mean() if len(v) else 0,usd=v.sum(),avg=v.mean() if len(v) else 0,dd=dd,mo=v.sum()/mon,p1=v[p==0].sum(),p2=v[p==1].sum(),p3=v[p==2].sum(),t=v.mean()/v.std()*np.sqrt(len(v)) if len(v)>2 and v.std()>0 else 0)
def pick(T,near,leg,ent,trend,hr,state=2):
    m=(T.state==state)&(T.ent==ent)
    if near: m&=T.near
    if leg: m&=T.leg
    if trend=="4h": m&=T.E4==1
    if trend=="against": m&=T.E4==-1
    if hr=="3-10": m&=(T.hr>=3)&(T.hr<10)
    return T[m]
def table(sym):
    out=[]
    for tf,T in load(sym).items():
        T=T.assign(p=np.digitize(pd.DatetimeIndex(T.t).year,[2023,2025])); mon=(T.t.iloc[-1]-T.t.iloc[0]).days/30.44
        for st,near,leg,ent,tr,hr in itertools.product((2,1,0),(0,1),(0,1),"LMC",("none","4h","against"),("all","3-10")):
            if st==0 and near: continue
            q=pick(T,near,leg,ent,tr,hr,st)
            for s,tp in itertools.product("OG",(1,2,3,5)):
                k=book(q.j.to_numpy(),q[f"x{s}{tp}"].to_numpy()); v=750*q[f"r{s}{tp}"].to_numpy()[k]
                out.append((tf,st,near,leg,ent,s,tp,tr,hr)+tuple(stat(v,q.p.to_numpy()[k],mon).values()))
    R=pd.DataFrame(out,columns=K+["n","win","usd","avg","dd","mo","p1","p2","p3","t"])
    R["per100"]=100*R.mo/R.dd.clip(lower=1); R["ok"]=(R.n>=100)&(R[["p1","p2","p3"]]>0).all(axis=1)&(R.per100>=5)
    R["video"]=(R.state==2)&(R.trend!="against"); R.to_pickle(D/f"{sym}_versions.pkl"); return R
if __name__=="__main__":
    s=sys.argv[1]; R=table(s); V=R[R.video&(R.n>=100)]
    print(f"== {s}: video versions with 100+ trades {len(V)}, making money {100*(V.usd>0).mean():.0f}%, middle avg ${V.avg.median():.0f}, pass {V.ok.sum()} | controls pass {R[~R.video].ok.sum()} of {(~R.video&(R.n>=100)).sum()}")
    lit=R[(R.state==2)&(R.near==0)&(R.leg==0)&(R.ent=="L")&(R.stop=="O")&(R.tp==3)&(R.trend=="none")&(R.hr=="all")]
    c=["tf","n","win","usd","avg","dd","p1","p2","p3"]; print(lit[c].round(0).to_string(index=False))
    if "full" in sys.argv:
        print("does the filter help? middle average trade by state (0 gap only, 1 +liquidity, 2 +break), no trend, all hours, near=0")
        a=R[(R.near==0)&(R.leg==0)&(R.trend=="none")&(R.hr=="all")&(R.n>=100)]; print(a.pivot_table(index="tf",columns="state",values="avg",aggfunc="median").round(0).to_string())
        for x in ("tf","near","leg","ent","stop","tp","trend","hr"): print("  ",x,{k:(len(g),round(g.avg.median()),round(100*(g.usd>0).mean())) for k,g in V.groupby(x)})
        print(V.sort_values("per100",ascending=False).head(14).drop(columns=["video","state"]).round(1).to_string(index=False))
