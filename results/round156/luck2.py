import sys; sys.path.insert(0,"results/round156")
import read as Rd, numpy as np, pandas as pd, itertools
rows=[]
for tf,T in Rd.load("GOLD").items():
    if tf in ("1m","3m"): continue
    for st,near,leg,ent,tr,hr in itertools.product((0,1,2),(0,1),(0,1),"LMC",("none","4h","against"),("all","3-10")):
        if st==0 and near: continue
        q=Rd.pick(T,near,leg,ent,tr,hr,st); wk=((pd.DatetimeIndex(q.t)-pd.Timestamp("2014-01-05")).days//7).to_numpy()
        for s,tp in itertools.product("OG",(1,2,3,5)):
            k=Rd.book(q.j.to_numpy(),q[f"x{s}{tp}"].to_numpy()); r=q[f"r{s}{tp}"].to_numpy()[k]
            if len(k)>=100: rows.append(((tf,st,near,leg,ent,s,tp,tr,hr),wk[k],r))
t=np.array([r.mean()/r.std()*len(r)**.5 for _,_,r in rows]); o=np.argsort(-t)
print(len(rows),"gold versions; best:"); [print("  ",rows[i][0],len(rows[i][2]),round(t[i],2)) for i in o[:6]]
rng=np.random.default_rng(2); W=max(w.max() for _,w,_ in rows)+1; A=np.array([np.bincount(w,r-r.mean(),W)/(r.std()*len(r)**.5) for _,w,r in rows]).astype(np.float32)
best=np.concatenate([(A@rng.choice((-1,1),(W,500)).astype(np.float32)).max(0) for _ in range(8)])
print(f"luck gives a version as strong ({t.max():.2f}) in {100*(best>=t.max()).mean():.1f}% of 4,000 random worlds; middle best {np.median(best):.2f}")
