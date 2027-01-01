import glob,numpy as np,pandas as pd
Z=[np.load(f) for f in sorted(glob.glob("data/ticks/gold_*.npz"))]; T,B,A=(np.concatenate([z[k] for z in Z]) for k in ("time_msc","bid","ask")); ok=(B>0)&(A>=B); T,B,A=T[ok],B[ok],A[ok]; o=np.argsort(T,kind="stable"); T,B,A=T[o],B[o],A[o]; R=[]
gap=np.flatnonzero(np.diff(T)>40*60000)+1; print("gaps",len(gap),pd.Series(pd.to_datetime(T[gap],unit="ms").strftime("%H:%M")).value_counts().head(4).to_dict())
for i in gap:
    g=lambda m:min(int(np.searchsorted(T,T[i]+m*60000)),len(T)-1); k=[g(m) for m in (0,1,5,15,60,540)]
    if T[k[5]]-T[i]>545*60000: continue
    R.append([pd.Timestamp(T[i],unit="ms"),*[A[q]-B[q] for q in k[:5]],*[B[q]-B[i] for q in k[1:]],*[(A[q]+B[q]-A[i]-B[i])/2 for q in k[1:]],B[k[5]]-A[i]])
D=pd.DataFrame(R,columns=["t","s0","s1","s5","s15","s60","b1","b5","b15","b60","b540","m1","m5","m15","m60","m540","real"]); w=D.t.dt.dayofweek
print(len(D),"days; first tick times",D.t.dt.strftime("%H:%M").value_counts().head(3).to_dict()); print("spread median $ at open, +1, +5, +15, +60 min",D[["s0","s1","s5","s15","s60"]].median().round(2).tolist(),"mean",D[["s0","s1","s5"]].mean().round(2).tolist())
print("bid rise  +1 +5 +15 +60 min, 03:00",D[["b1","b5","b15","b60","b540"]].mean().round(2).tolist()); print("mid rise  same",D[["m1","m5","m15","m60","m540"]].mean().round(2).tolist()); print("bought at ask, sold at bid 03:00: avg $",D.real.mean().round(2),"won",round(100*(D.real>0).mean()))
