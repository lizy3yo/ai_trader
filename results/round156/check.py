"""Gold: his own trade candle by candle; own-code second calculation of the 15m signals (plain loops); random entries."""
import sys, pickle
from pathlib import Path
import numpy as np, pandas as pd
D=Path(__file__).parent; ROOT=D.parents[1]; MODE=sys.argv[1]
if MODE in ("his","own"):
    d=pd.read_csv(ROOT/"data/m1/gold_m1.csv",parse_dates=["time"]); d=d[d.time>=("2026-09-20" if MODE=="his" else "2023-06-01")]; d=d[d.time<"2026-10-01"] if MODE=="his" else d[d.time<"2025-08-01"]
    ny=d.time.dt.tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d=d.assign(ny=ny).dropna(subset=["ny"]).drop_duplicates("ny").set_index("ny").sort_index()
    def bars(mn):
        g=d.groupby((d.index+pd.Timedelta(hours=7)).floor(f"{mn}min")-pd.Timedelta(hours=7)); b=g.agg(o=("open","first"),h=("high","max"),l=("low","min"),c=("close","last"),n=("open","size")); return b[b.n>=max(1,mn//3)]
if MODE=="his":
    b=bars(5); x=b["2026-09-23 23:50":"2026-09-24 08:00"]; print(x.round(2).iloc[:42].to_string()); print("low until 07:00",x.l.min())
if MODE=="own":
    b=bars(15); pc=b.c.shift(); b["at"]=(pd.concat([b.h,pc],axis=1).max(axis=1)-pd.concat([b.l,pc],axis=1).min(axis=1)).rolling(14).mean(); got=set()
    for dr in (1,-1):
        H,L,C=(b.h,b.l,b.c) if dr>0 else (-b.l,-b.h,-b.c); H,L,C,A,X=H.to_numpy(),L.to_numpy(),C.to_numpy(),b["at"].to_numpy(),b.index
        n=len(H); isl=lambda q:q>=2 and q+2<n and L[q]<min(L[q-2:q]) and L[q]<=min(L[q+1:q+3])
        for i in range(301,n-5):
            if not L[i]-H[i-2]>=.1*A[i]: continue
            top=L[i]; t=next((k for k in range(i+1,min(i+201,n-1)) if L[k]<=top),None)
            if t is None: continue
            full=False
            for p in range(i+1,t-2):
                if isl(p) and any(C[q]>max(H[i:p+1]) for q in range(p+1,t)): full=True; break
            if full: got.add((X[i],dr,round(dr*top,2)))
    T=pickle.load(open(D/"GOLD_15m.pkl","rb")); E=T[(T.state==2)&(T.ent=="L")]
    lo,hi=pd.Timestamp("2023-08-01"),pd.Timestamp("2025-07-01"); g2={(a,round(p,2)) for x,a,p in got if lo<=x<hi}
    e2={(a,round(p,2)) for a,p in zip(E.d[(E.t>=lo)&(E.t<hi-pd.Timedelta(days=0))],E.top[(E.t>=lo)&(E.t<hi)])}
    print("15m full gaps Aug 2023 to Jun 2025: own",len(g2),"engine",len(e2),"same",len(g2&e2))
if MODE=="rand":
    sys.path.insert(0,str(ROOT/"tools")); sys.argv=["x","GOLD","15m"]; import round156 as G; sys.path.insert(0,str(D)); import read as Rd
    m=(W:=G.U.World("GOLD")).m; b=G.U.bars(m,15,5); B4=W.B4; E4=np.where((B4["C"]>B4["E"][200])&(B4["E"][20]>B4["E"][50]),1,np.where((B4["C"]<B4["E"][200])&(B4["E"][20]<B4["E"][50]),-1,0))
    e=b["end"][:-1]; k4=np.searchsorted(B4["end"],e,"right")-1; tr=E4[np.maximum(k4,0)]; tt=pd.DatetimeIndex(m.t[e]); hr=tt.hour.to_numpy(); yr=tt.year.to_numpy(); at=b["atr"][:-1]
    T=pickle.load(open(D/"GOLD_15m.pkl","rb")); rng=np.random.default_rng(1)
    for nm,trend,h in (("literal 15m","none","all"),("15m, 4h trend, 3-10","4h","3-10")):
        q=Rd.pick(T,0,0,"L",trend,h); k=Rd.book(q.j.to_numpy(),q.xO3.to_numpy()); q=q.iloc[k]; v=750*q.rO3.to_numpy(); ia=np.searchsorted(b["end"],q.j.to_numpy(),"right")-1; ratio=q.distO.to_numpy()/b["atr"][ia]
        res=np.zeros((12,len(q)))
        pools={}
        for a,(d,y) in enumerate(zip(q.d,pd.DatetimeIndex(q.t).year)):
            if (d,y) not in pools:
                z=(yr==y)&np.isfinite(at)&(k4>=200)
                if trend=="4h": z&=tr==d
                if h=="3-10": z&=(hr>=3)&(hr<10)
                pools[d,y]=np.flatnonzero(z)
            for w,i in enumerate(rng.choice(pools[d,y],12)):
                j=int(e[i]); px=m.o[j]+(m.sp[j] if d>0 else 0); dist=ratio[a]*at[i]; en=int(np.searchsorted(m.t,m.t[j]+np.timedelta64(10,"D"))); res[w,a]=750*(G.multi(m,j,px,d,dist,max(en,j+1))[3][0]-.07/dist)
        means=res.mean(1); se=np.sqrt(res.var()/len(q))
        print(f"{nm}: {len(q)} trades, ${v.mean():.0f} each; random entries same side, year, hours, stop size: ${res.mean():.0f} each; the real ones beat {100*__import__('statistics').NormalDist().cdf((v.mean()-res.mean())/se):.0f}% of random sets")
        k5=Rd.stat(v,np.digitize(pd.DatetimeIndex(q.t).year,[2023,2025]),141); print("   ",{a:round(float(x),1) for a,x in k5.items()}); print("    by year",pd.Series(v).groupby(pd.DatetimeIndex(q.t).year).sum().round().to_dict())
