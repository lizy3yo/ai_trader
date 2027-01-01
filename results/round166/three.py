import sys,glob; sys.path.insert(0,"tools"); import numpy as np,pandas as pd; from multiprocessing import Pool; import round166 as Q
def candles(video):
    if not video: _,st,a,m,g,s4=Q.bars(5); return st,a,m,g,s4
    d=pd.read_csv("results/round165/dec31_m5.csv",parse_dates=["time"]); h=pd.read_csv("results/round165/dec31_h4.csv",parse_dates=["time"]).set_index("time").close; s=np.sign(h-h.ewm(span=200,adjust=False).mean()); s.index=s.index+pd.Timedelta("4h")
    a,m,g=(d.close.ewm(span=k,adjust=False).mean().to_numpy() for k in (8,13,21)); return d.time.to_numpy().astype("datetime64[ms]").astype("int64"),a,m,g,s.reindex(d.time+pd.Timedelta("5min"),method="ffill").to_numpy()
def day(x):
    f,C=x; z=np.load(f); T,B,A=z["time_msc"],z["bid"],z["ask"]; ok=(B>0)&(A>=B); T,B,A=T[ok],B[ok],A[ok]; st,a,m,g,s4=C; w=np.where((a>m)&(m>g),1,np.where((a<m)&(m<g),-1,0)); out=[]
    for i in range(max(30,np.searchsorted(st,T[0])),np.searchsorted(st,T[-1],"right")):
        ev=[]
        if w[i] and w[i-1]!=w[i]:
            k=int(np.searchsorted(T,st[i]+300000))
            if k<len(T) and T[k]-st[i]-300000<60000: ev.append(("closed",k,w[i],s4[i]))
        x0,x1=np.searchsorted(T,[st[i],st[i]+300000]); p=B[x0:x1]                                 # MT5 draws its lines on the bid
        if x1>x0:
            e=[v[i-1]+2/(n+1)*(p-v[i-1]) for v,n in ((a,8),(m,13),(g,21))]
            for d in (1,-1):
                if w[i-1]!=d:
                    q=(d*(e[0]-e[1])>0)&(d*(e[1]-e[2])>0)
                    if q.any() and x0+int(np.argmax(q))+1<len(T): ev.append(("live",x0+int(np.argmax(q))+1,d,s4[i-1]))
        for kind,k,d,h in ev:
            r=[]
            for sec in (30,45,60):
                e=min(int(np.searchsorted(T,T[k]+sec*1000)),len(T)-1); r+=[d*(B[e]+A[e]-B[k]-A[k])/2,(A[k]-B[k]+A[e]-B[e])/2,B[e] if d>0 else A[e]]
            out.append((kind,int(T[k]),int(d),h==d,A[k] if d>0 else B[k],*r))
    return out
COL="kind t d trend entry g30 c30 x30 g45 c45 x45 g60 c60 x60".split()
if __name__=="__main__":
    pd.set_option("display.width",220,"display.max_rows",300); C=candles(0); F=sorted(glob.glob("data/ticks/gold_*.npz"))
    with Pool(6) as p: R=pd.DataFrame(sum(p.map(day,[(f,C) for f in F]),[]),columns=COL)
    V=pd.DataFrame(day(("results/round165/dec31_ticks.npz",candles(1))),columns=COL); R.to_csv("results/round166/three_trades.csv",index=False); V.to_csv("results/round166/three_video_days.csv",index=False)
    for name,X in (("29 Jun - 12 Nov",R),("30-31 Dec",V)):
        for kind in ("closed","live"):
            for tr in (0,1):
                q=X[(X.kind==kind)&(X.trend|(tr==0))]
                for s in (30,45,60):
                    g=5*q[f"g{s}"]; n=g-5*q[f"c{s}"]; print(name,kind,"4h trend" if tr else "both ways",s,"s | n",len(q),"won",round(100*(n>0).mean()),"% total",round(n.sum()),"avg",round(n.mean(),2),"| $0.20 spread",round((g-1).sum()),"| no cost",round(g.sum()),"avg",round(g.mean(),2),"t",round(g.mean()/g.std()*len(g)**.5,1))
    q=R[R.kind=="closed"]; m=pd.to_datetime(q.t,unit="ms").dt.strftime("%m"); print((5*(q.g60-q.c60)).groupby(m).agg(["sum","count"]).round())
    v=V[V.kind=="closed"].copy(); v["manila"]=(pd.to_datetime(v.t,unit="ms")+pd.Timedelta("6h")).dt.strftime("%d %b %H:%M:%S"); v["video_time"]=(pd.to_datetime(v.t,unit="ms")-pd.Timedelta("2h")).dt.strftime("%H:%M"); v["n30"]=5*(v.g30-v.c30); v["n60"]=5*(v.g60-v.c60); print(v[["manila","video_time","d","entry","x30","n30","x60","n60"]].round(2).to_string())
    G=pd.read_pickle("results/round166/hist.pkl")["E4",5,0,1]; g=G.groupby([G.index.year,G.index.month]).agg(["sum","count"]); print("history 1 minute",round(G[G.index.year>=2017].sum()),(G[G.index.year>=2017]>0).mean())
    for c in ("sum","count"): print("  ","|".join(" ".join(str(round(g[c].get((y,k),0))) for k in range(1,13)) for y in range(2017,2027)))
