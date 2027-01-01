"""Round 166: crossover entries on gold, held 1 to 10 minutes. Plan: results/ROUND166_PLAN.md   ticks | history"""
import sys,time
from multiprocessing import Pool
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parent))
import round165 as K
OUT=K.ROOT/"results/round166"
def bars(tf):
    d=pd.read_csv(K.ROOT/"data/m1/gold_m1.csv",usecols=["time","open","high","low","close","spread"]); d.index=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S"); d=d[~d.index.duplicated()]
    h=d.close.resample("4h").last().dropna(); s4=np.sign(h-K.E(h,200)); s4.index=s4.index+pd.Timedelta("4h")
    c=d.close if tf==1 else d.close.resample("5min").last().dropna(); st=c.index.to_numpy().astype("datetime64[ms]").astype("int64")
    a,m,g=(K.E(c,k).to_numpy() for k in (8,13,21)); return d,st,a,m,g,s4.reindex(c.index+pd.Timedelta(minutes=tf),method="ffill").to_numpy()
def star(a,m): return (m*6/7-a*7/9)/(2/9-1/7)                                  # price at which the live 8 meets the live 13
def find(T,lo,hi,st,a,m,g,s4,tf,ent):
    """tick (or minute) numbers and sides; T = times, lo / hi = prices for touches"""
    n=len(st); f=tf*60000; J=[];S=[]; i0=np.searchsorted(st,T[0])+1; i1=np.searchsorted(st,T[-1])-4; v=np.sign(a-m); w=np.where((a>m)&(m>g),1,np.where((a<m)&(m<g),-1,0)); i0=max(i0,5000); H=[]
    s0=np.searchsorted(T,st); s0=np.r_[s0,len(T)]; z=star(a,m)
    for i in range(i0,i1):
        if ent=="E2":
            d=-v[i-1]
            if d==0: continue
            x,y=s0[i],np.searchsorted(T,st[i]+f)
            if y<=x: continue
            q=hi[x:y]>=z[i-1] if d>0 else lo[x:y]<=z[i-1]
            if q.any(): J.append(x+int(np.argmax(q))+1);S.append(d);H.append(s4[i-1])
            continue
        r=w if ent=="E4" else v; d=r[i]
        if d==0 or r[i-1]==d: continue
        k=int(np.searchsorted(T,st[i]+f))
        if k>=len(T)-1 or T[k]-st[i]-f>60000: continue
        if ent!="E3": J.append(k);S.append(d);H.append(s4[i]);continue
        for u in range(i,i+3):
            if v[u]!=d: break
            x,y=np.searchsorted(T,st[u]+f),np.searchsorted(T,st[u]+2*f)
            if y<=x: continue
            q=lo[x:y]<=a[u] if d>0 else hi[x:y]>=a[u]
            if q.any(): J.append(x+int(np.argmax(q))+1);S.append(d);H.append(s4[i]);break
    J,S,H=np.array(J),np.array(S).astype(int),np.array(H); o=np.argsort(J,kind="stable"); return J[o],S[o],H[o]
EX=[(f"{x} min",x*60000,1e9) for x in (1,2,3,5,10)]+[(f"+${p} or {x} min",x*60000,p) for p in (1.,1.5,2.5) for x in (3,5,10)]
def tick(a):
    tf,ent=a; d,*r=bars(tf); T,B,A=K.data(0.); T=np.asarray(T);M=(np.asarray(B)+np.asarray(A))/2; J,S,H=find(T,M,M,*r,tf,ent); ok=J<len(T)-1; J,S,H=J[ok],S[ok],H[ok]; rows=[]
    for sp in K.SP:
        T,B,A=K.data(sp)
        for tr in (1,0):
            q=H==S if tr else np.ones(len(J),bool)
            for lab,tm,tp in EX:
                g,u,i=K.scalp(T,B,A,J[q],S[q],tm,tp,1e9); eq=np.r_[0,g.cumsum()]; rows.append((ent,tf,tr,lab,sp,len(g),round(100*(g>0).mean()),round(5*g.mean(),2),round(5*g.sum()),round(5*(np.maximum.accumulate(eq)-eq).max()),round(5*g.min()),round(g.mean()/g.std()*len(g)**.5,1)))
    return rows
def hist(a):
    tf,ent=a; import round162 as Z; m=Z.M("GOLD"); d,*r=bars(tf); T=d.index.to_numpy().astype("datetime64[ms]").astype("int64")
    if ent=="E2": lo=hi=d.close.to_numpy()
    else: lo,hi=d.low.to_numpy(),d.high.to_numpy()
    J,S,H=find(T,lo,hi,*r,tf,ent); ok=J<len(T)-20; J,S,H=J[ok],S[ok],H[ok]; o=d.open.to_numpy(); c=d.close.to_numpy(); yr=d.index.year.to_numpy(); k=np.median(m.sp[-200000:]/m.c[-200000:]); rec=d.spread.to_numpy()*.01; sp=np.where(rec>0,rec,k*c)
    for y in np.unique(yr): q=yr==y; sp[q]*=min(1.,k/np.median(sp[q]/c[q]))
    rows=[];G={}
    for tr in (1,0):
        q=H==S if tr else np.ones(len(J),bool); j0,s0=J[q],S[q]
        for mn in (1,2,3,5,10):
            x=np.maximum(np.searchsorted(T,T[j0]+mn*60000),j0+1); keep=[];busy=-1
            for n,(p,e) in enumerate(zip(j0,x)):
                if p>=busy: keep.append(n);busy=e
            j,s,e=j0[keep],s0[keep],x[keep]; g=5*s*(o[e]-o[j]); net=g-5*(np.where(s>0,sp[j],sp[e])+.07); y=yr[j]; f=y>=2017; P=[net[(y>=u)&(y<=v)].sum() for u,v in ((2017,2022),(2023,2024),(2025,2026))]
            rows.append((ent,tf,tr,mn,f.sum(),round(100*(net[f]>0).mean()),round(net[f].mean(),2),round(net[f].sum()),*[round(p) for p in P],round(g[f].mean(),2),round(g[f].mean()/g[f].std()*f.sum()**.5,1))); G[ent,tf,tr,mn]=pd.Series(net,index=d.index[j])
    return rows,{k:v for k,v in G.items() if k[1]==5 and k[3] in(1,3)}
if __name__=="__main__":
    OUT.mkdir(exist_ok=True);t0=time.time();pd.set_option("display.width",220,"display.max_rows",500); jobs=[(tf,e) for tf in (5,1) for e in ("E1","E2","E3","E4")]
    if sys.argv[1]=="ticks":
        with Pool(4) as p: O=sum(p.map(tick,jobs,chunksize=1),[])
        R=pd.DataFrame(O,columns="entry tf trend exit spread n win% avg$ total$ drop$ worst$ t".split());R.to_csv(OUT/"ticks.csv",index=False)
        for sp in K.SP: q=R[R.spread==sp];print("\nspread","XM" if sp<0 else sp,"make money",(q["total$"]>0).sum(),"of",len(q));print(q.sort_values("t",ascending=False).head(10).to_string())
        q=R[(R.tf==5)&(R.trend==0)&R.exit.isin(["1 min","2 min","3 min","5 min","+$1.5 or 3 min"])];print(q.pivot_table(index=["entry","exit"],columns="spread",values=["n","win%","avg$","total$"]).to_string())
    else:
        with Pool(4) as p: O=p.map(hist,[j for j in jobs if j!=(1,"E2")],chunksize=1)
        R=pd.DataFrame(sum([o[0] for o in O],[]),columns="entry tf trend min n win% avg total p17-22 p23-24 p25-26 before_cost t_before".split());R.to_csv(OUT/"history.csv",index=False);print(R.to_string());print("make money",(R.total>0).sum(),"of",len(R),"before costs",(R.before_cost>0).sum())
        G={k:v for o in O for k,v in o[1].items()}; pd.to_pickle(G,OUT/"hist.pkl")
    print(round(time.time()-t0),"s")
