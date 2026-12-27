import sys; sys.path.insert(0,"results/round156")
import read as Rd, numpy as np, pandas as pd, itertools
rows=[]
for tf,T in Rd.load("GOLD").items():
    if tf in ("1m","3m"): continue                                   # both lose on every version, they cannot be the best
    for near,leg,ent,tr,hr in itertools.product((0,1),(0,1),"LMC",("none","4h"),("all","3-10")):
        q=Rd.pick(T,near,leg,ent,tr,hr); wk=((pd.DatetimeIndex(q.t)-pd.Timestamp("2014-01-05")).days//7).to_numpy()
        for s,tp in itertools.product("OG",(1,2,3,5)):
            k=Rd.book(q.j.to_numpy(),q[f"x{s}{tp}"].to_numpy()); r=q[f"r{s}{tp}"].to_numpy()[k]
            if len(k)>=100: rows.append(((tf,near,leg,ent,s,tp,tr,hr),wk[k],r))
t=np.array([r.mean()/r.std()*len(r)**.5 for _,_,r in rows]); o=np.argsort(-t); print(len(rows),[(rows[i][0],round(t[i],2)) for i in o[:4]])
rng=np.random.default_rng(2); W=max(w.max() for _,w,_ in rows)+1; S=[(np.bincount(w,r-r.mean(),W),r.std()*len(r)**.5) for _,w,r in rows]; A=np.array([a/b for a,b in S])
best=(A@rng.choice((-1,1),(W,2000))).max(0); print(f"best t {t.max():.2f}; luck gives as high in {100*(best>=t.max()).mean():.0f}% of 2,000 random worlds, middle best {np.median(best):.2f}")
R=pd.read_pickle("results/round156/GOLD_versions.pkl"); print("controls that pass:"); print(R[R.ok].drop(columns="video").round(1).to_string(index=False))
c=dict(state=2,near=0,leg=0,ent="L",stop="O",trend="4h",hr="3-10"); print(R[(R[list(c)]==pd.Series(c)).all(axis=1)&R.tf.isin(["5m","15m","30m","1h"])][["tf","tp","n","win","usd","dd","p1","p2","p3","per100"]].round(1).to_string(index=False))
import json
T=Rd.load("GOLD")
for nm,tf,tr,hr in (("5m","5m","none","all"),("15m","15m","none","all"),("best","15m","4h","3-10")):
    q=Rd.pick(T[tf],0,0,"L",tr,hr); k=Rd.book(q.j.to_numpy(),q.xO3.to_numpy()); z=pd.DataFrame(dict(t=q.t.to_numpy()[k],v=750*q.rO3.to_numpy()[k])); z["y"],z["m"]=z.t.dt.year,z.t.dt.month
    g=z.groupby(["y","m"]).v.agg(["sum","count"]); print(nm,json.dumps({int(y):[[int(m),round(x["sum"]),int(x["count"])] for (a,m),x in g.iterrows() if a==y] for y in range(2015,2027)},separators=(",",":")))
    s,yv=g["sum"],z.groupby("y").v.sum(); L=b=0
    for v in z.v: L=L+1 if v<0 else 0; b=max(b,L)
    print("  best",[int(x) for x in s.idxmax()],round(s.max()),"worst",[int(x) for x in s.idxmin()],round(s.min()),"years",yv.round().astype(int).to_dict(),"up",(yv>0).sum(),"row",b)
