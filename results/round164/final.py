import sys,pickle; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round164 as Q
G=pickle.load(open("results/round164/trades.pkl","rb")); rng=np.random.default_rng(1)
V={"A 1:2":("A",0,"200",0,"r2"),"A 1:5":("A",0,"200",0,"r5"),"B 1:2":("B",0,"200",0,"r2"),"B 1:5":("B",0,"200",0,"r5"),"best":("A",1,"200+20/50",1,"r5")}
P=G[1.,1,15000]
for n,v in V.items():
    p=Q.pick(G[1.,1,0],*v); q=P[P.ord] if v[2]!="200" else P; q=q[(q.hr>=3)&(q.hr<10)] if v[3] else q; R=q[v[4]].to_numpy()
    s=np.array([rng.choice(R,len(p)).mean() for _ in range(1000)]); print(n,"avg $",round(30*p.R.mean(),2),"random avg $",round(30*R.mean(),2),"random as good",round(100*(s>=p.R.mean()).mean(),1),"%")
    t=pd.DatetimeIndex(p.t); y,m=t.year,t.month; g=p.R.groupby([y,m]).agg(["sum","count"])
    f=p[y>=2017]; w=Q.pick(G[1.5,1,0],*v); lw=pd.DatetimeIndex(w.t); L=0;best=0
    for r in p.R: L=L+1 if r<0 else 0; best=max(best,L)
    print("   since 2017:",round(30*f.R.sum()),"trades",len(f),"win",round(100*(f.R>0).mean()),"| per year",{int(k):round(30*x) for k,x in p.R.groupby(y).sum().items()},"| 1.5x spread 2025/26",[round(30*w.R[lw.year==k].sum()) for k in (2025,2026)],"losing streak",best,"trades a day",round(len(f)/2560,1),"hold min median",round(np.median((p.x-p.j))))
    print("   $","|".join(" ".join(str(round(30*g["sum"].get((k,j),0))) for j in range(1,13)) for k in range(2017,2027)))
    print("   n","|".join(" ".join(str(int(g["count"].get((k,j),0))) for j in range(1,13)) for k in range(2017,2027)))
g=G[1.,1,0]; g=g[g.e=="A"]; y=pd.DatetimeIndex(g.t).year; print("median stop $ by year",g.dist.groupby(y).median().round(2).to_dict()); import round162 as Z; m=Z.M("GOLD"); yy=pd.DatetimeIndex(m.t).year; print("median spread",{int(k):round(float(np.median(m.sp[yy==k])),2) for k in range(2017,2027)})
