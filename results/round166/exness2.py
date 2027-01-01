import sys,glob; sys.path[:0]=["tools","results/round166"]; import numpy as np,pandas as pd; from multiprocessing import Pool; import after_close as A
def day(a):
    f,(t,w)=a; z=np.load(f); T,B,K=z["time_msc"],z["bid"],z["ask"]; ok=(B>0)&(K>=B); T=T[ok]; M=(B[ok]+K[ok])/2; q=(t>=T[0])&(t<T[-1]); out=[]
    for u,d in zip(t[q],w[q]):
        i=int(np.searchsorted(T,u))
        if i>=len(T) or T[i]-u>60000: continue
        r=[]
        for dl in (0,500,1000,2000):
            a0=min(int(np.searchsorted(T,T[i]+dl)),len(T)-1); b0=min(int(np.searchsorted(T,T[i]+300000+dl)),len(T)-1); r.append(5*d*(M[b0]-M[a0]))
        out.append((int(T[i]),int(d),*r))
    return out
if __name__=="__main__":
    S=A.table(0)["X1"]
    with Pool(6) as p: R=pd.DataFrame(sum(p.map(day,[(f,S) for f in sorted(glob.glob("data/ticks/gold_*.npz"))]),[]),columns="t d 0 500 1000 2000".split())
    n=pd.to_datetime(R.t,unit="ms")
    for c in ("0","500","1000","2000"):
        g=R[c]; x=g-.55; e=np.r_[0,x.cumsum()]; print("delay ms",c,"before",round(g.mean(),2),"| net .55",round(x.sum()),"t",round(x.mean()/x.std()*len(x)**.5,1),"| .80",round((g-.8).sum()),"| 1.05",round((g-1.05).sum()),"drop",round((np.maximum.accumulate(e)-e).max()),"worst",round(x.min()))
    print((R["0"]-.55).groupby(n.dt.month).agg(["sum","count"]).round().T.to_string())
    print("buys",round((R["0"]-.55)[R.d>0].sum()),"sells",round((R["0"]-.55)[R.d<0].sum()))
    d=pd.read_csv("data/m1/gold_m1.csv",usecols=["time","open"]); ix=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S"); T,u=np.unique(ix.to_numpy().astype("datetime64[ms]").astype("int64"),return_index=True); o=d.open.to_numpy(float)[u]; I=pd.DatetimeIndex(ix.to_numpy()[u])
    t,w=S; j=np.searchsorted(T,t); ok=j<len(T)-20; j,w,t=j[ok],w[ok],t[ok]; ok=(T[j]-t<60000)&(I.year[j]>=2017); j,w=j[ok],w[ok]; e=np.maximum(np.searchsorted(T,T[j]+300000),j+1); g=5*w*(o[e]-o[j])
    for c in (.55,1.05):
        x=pd.Series(g-c); q=x.groupby([I[j].year,I[j].month]).agg(["sum","count"]); print("GRID",c,round(x.sum()),"win",round(100*(x>0).mean()),"by year",x.groupby(I[j].year).sum().round().to_dict()); print("  ","|".join(" ".join(str(round(q["sum"].get((a,b),0))) for b in range(1,13)) for a in range(2017,2027)))
    print("  ","|".join(" ".join(str(q["count"].get((a,b),0)) for b in range(1,13)) for a in range(2017,2027)))
    f=I[j].year==2026; x=g[f]-.55; k=np.sort(x)[::-1]; print("2026 t",round(x.mean()/x.std()*len(x)**.5,1),"without best 10 trades",round(k[10:].sum()))
