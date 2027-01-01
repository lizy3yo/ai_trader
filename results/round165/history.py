"""Part 2: same signals, out after a few minutes, 1-minute prices since 2015, XM spread at today's level. 0.05 lot."""
import sys; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round162 as Z,round164 as Q
m=Z.M("GOLD"); B4=Z.trend(m); rows=[]; G={}
for tf in (1,5):
    b=m.bars(tf,1,(8,13)); k4=np.searchsorted(B4["end"],b["end"],"right")-1; n=np.arange(b["nb"]); ok=(k4>=260)&(n>=260)&(b["end"]<m.n-20)
    for e in "AB":
        ev=[(d,Q.events(b,d)[0 if e=="A" else 1]) for d in (1,-1)]
        for tr in (1,0):
            I=np.concatenate([np.flatnonzero(v&ok&((B4["side"][k4]==d) if tr else True)) for d,v in ev]); D=np.concatenate([np.full((v&ok&((B4["side"][k4]==d) if tr else True)).sum(),d) for d,v in ev]); o=np.argsort(I,kind="stable"); I,D=I[o],D[o]; j=b["end"][I]
            late=(m.t[j]-m.t[j-1])<=np.timedelta64(5,"m"); j,D=j[late],D[late]
            for mn in (1,3,5,15):
                x=np.searchsorted(m.t,m.t[j]+np.timedelta64(mn,"m")); x=np.maximum(x,j+1); keep=[];busy=-1
                for q,(a,c) in enumerate(zip(j,x)):
                    if a>=busy: keep.append(q);busy=c
                a,c,d=j[keep],x[keep],D[keep]; g=(m.o[c]-m.o[a])*d; net=5*(g-np.where(d>0,m.sp[a],m.sp[c])-.07); y=pd.DatetimeIndex(m.t[a]).year
                P=[net[(y>=p)&(y<=q)].sum() for p,q in ((2017,2022),(2023,2024),(2025,2026))]; f=y>=2017
                rows.append((e,tf,tr,mn,f.sum(),round(100*(net[f]>0).mean()),round(net[f].mean(),2),round(net[f].sum()),*[round(p) for p in P],round(5*g[f].mean(),2),round(net.mean()/net.std()*len(net)**.5,1))); G[e,tf,tr,mn]=(m.t[a],net)
R=pd.DataFrame(rows,columns="entry tf trend minutes n win% avg total p17-22 p23-24 p25-26 avg_nocost t".split()); R.to_csv("results/round165/history.csv",index=False); print(R.to_string()); print("make money",(R.total>0).sum(),"of",len(R))
for k in (("A",1,1,5),("A",5,1,5),("A",5,1,15)):
    t,net=G[k]; t=pd.DatetimeIndex(t); s=pd.Series(net).groupby([t.year,t.month]).agg(["sum","count"]); print(k)
    for c in ("sum","count"): print("  ","|".join(" ".join(str(round(s[c].get((y,q),0))) for q in range(1,13)) for y in range(2017,2027)))
