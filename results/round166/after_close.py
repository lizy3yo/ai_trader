import sys,glob; sys.path[:0]=["tools","results/round166"]; import numpy as np,pandas as pd; from multiprocessing import Pool; import round166 as Q,round162 as Z
SEC=(30,60,180,300); KIND=("X0","X0c","X1","X1c")
def table(video):
    if video: c=pd.read_csv("results/round165/dec31_m5.csv",parse_dates=["time"]).set_index("time")[["open","close"]]
    else:
        d=pd.read_csv("data/m1/gold_m1.csv",usecols=["time","open","close"]); d.index=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S"); d=d[~d.index.duplicated()]; c=d.resample("5min").agg({"open":"first","close":"last"}).dropna()
    o,x=c.open.to_numpy(),c.close.to_numpy(); a,m,g=(c.close.ewm(span=k,adjust=False).mean().to_numpy() for k in (8,13,21)); w=np.where((a>m)&(m>g),1,np.where((a<m)&(m<g),-1,0)); st=c.index.to_numpy().astype("datetime64[ms]").astype("int64")
    n=np.r_[False,w[1:]!=w[:-1]]&(w!=0); p=np.r_[False,n[:-1]]&(w==np.r_[0,w[:-1]])&(np.r_[0,np.diff(st)]==300000); px=np.r_[x[0],x[:-1]]; n[:30]=p[:30]=False
    S={"X0":n,"X0c":n&(w*(x-o)>0),"X1":p,"X1c":p&(w*(x-o)>0)&(w*(x-px)>0)}; return {k:(st[v]+300000,w[v]) for k,v in S.items()}
def day(a):
    f,S=a; z=np.load(f); T,B,A=z["time_msc"],z["bid"],z["ask"]; ok=(B>0)&(A>=B); T,B,A=T[ok],B[ok],A[ok]; out=[]
    for k,(t,w) in S.items():
        for u,d in zip(*(v[(t>=T[0])&(t<T[-1])] for v in (t,w))):
            i=int(np.searchsorted(T,u))
            if i>=len(T) or T[i]-u>60000: continue
            r=[]
            for s in SEC: e=min(int(np.searchsorted(T,T[i]+s*1000)),len(T)-1); r+=[5*d*(B[e]+A[e]-B[i]-A[i])/2,5*(A[i]-B[i]+A[e]-B[e])/2]
            out.append((k,*r))
    return out
if __name__=="__main__":
    GR={}; S=table(0); C=["k"]+[f"{x}{s}" for s in SEC for x in "gc"]; F=sorted(glob.glob("data/ticks/gold_*.npz"))
    with Pool(6) as p: R=pd.DataFrame(sum(p.map(day,[(f,S) for f in F]),[]),columns=C)
    V=pd.DataFrame(day(("results/round165/dec31_ticks.npz",table(1))),columns=C)
    for n,X in (("Jun29-Nov12",R),("video days",V)):
        for k in KIND:
            q=X[X.k==k]; print(n,k,len(q)," | ".join(f"{s}s {100*(q[f'g{s}']>q[f'c{s}']).mean():.0f}% ${(q[f'g{s}']-q[f'c{s}']).sum():.0f} (cheap {(q[f'g{s}']-1).sum():.0f}, before cost {q[f'g{s}'].mean():.2f} t {q[f'g{s}'].mean()/q[f'g{s}'].std()*len(q)**.5:.1f})" for s in SEC))
    d=pd.read_csv("data/m1/gold_m1.csv",usecols=["time","open","close","spread"]); ix=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S"); T=ix.to_numpy().astype("datetime64[ms]").astype("int64"); T,u=np.unique(T,return_index=True); o,c,rec=(d[x].to_numpy(float)[u] for x in ("open","close","spread")); y=ix.dt.year.to_numpy()[u]; m=Z.M("GOLD"); r=np.median(m.sp[-200000:]/m.c[-200000:]); sp=np.where(rec>0,rec*.01,r*c)
    for yy in np.unique(y): q=y==yy; sp[q]*=min(1.,r/np.median(sp[q]/c[q]))
    for k in KIND:
        t,w=S[k]; j=np.searchsorted(T,t); ok=(j<len(T)-20); j,w,t=j[ok],w[ok],t[ok]; ok=(T[j]-t<60000)&(y[j]>=2017); j,w=j[ok],w[ok]; txt=[]
        for mn in (1,3,5):
            e=np.maximum(np.searchsorted(T,T[j]+mn*60000),j+1); g=5*w*(o[e]-o[j]); net=g-5*(np.where(w>0,sp[j],sp[e])+.07); GR[k,mn]=(net,j); up=(pd.Series(net).groupby(y[j]).sum()>0).sum(); txt.append(f"{mn}min {100*(net>0).mean():.0f}% ${net.sum():.0f} before cost {g.mean():.2f} years up {up}")
        print("since 2017",k,len(j)," | ".join(txt))
    I=pd.DatetimeIndex(T.astype("datetime64[ms]"))
    for k,mn in (("X0",1),("X1c",1),("X1c",5)):
        net,j=GR[k,mn]; q=pd.Series(net).groupby([I[j].year,I[j].month]).agg(["sum","count"]); print("GRID",k,mn)
        for x in ("sum","count"): print("  ","|".join(" ".join(str(round(q[x].get((a,b),0))) for b in range(1,13)) for a in range(2017,2027)))
