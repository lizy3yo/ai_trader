"""The Ethereum passes: the same rules on Bitcoin and gold, and luck over all Ethereum video versions."""
import sys; sys.path.insert(0,"results/round156")
import read as Rd, numpy as np, pandas as pd, itertools
K=Rd.K; E=pd.read_pickle("results/round156/ETHUSD_versions.pkl"); V=E[E.video&E.ok]
for o in ("BTCUSD","GOLD"):
    R=pd.read_pickle(f"results/round156/{o}_versions.pkl").set_index(K); print(o); print(R.loc[[tuple(x) for x in V[K].to_numpy()]][["n","win","usd","dd","p1","p2","p3"]].round(0).to_string())
rows=[]
for tf,T in Rd.load("ETHUSD").items():
    for near,leg,ent,tr,hr in itertools.product((0,1),(0,1),"LMC",("none","4h"),("all","3-10")):
        q=Rd.pick(T,near,leg,ent,tr,hr); wk=((pd.DatetimeIndex(q.t)-pd.Timestamp("2014-01-05")).days//7).to_numpy()
        for s,tp in itertools.product("OG",(1,2,3,5)):
            k=Rd.book(q.j.to_numpy(),q[f"x{s}{tp}"].to_numpy()); r=q[f"r{s}{tp}"].to_numpy()[k]
            if len(k)>=100: rows.append((wk[k],r))
t=np.array([r.mean()/r.std()*len(r)**.5 for _,r in rows]); rng=np.random.default_rng(2); W=max(w.max() for w,_ in rows)+1; A=np.array([np.bincount(w,r-r.mean(),W)/(r.std()*len(r)**.5) for w,r in rows])
b=(A@rng.choice((-1,1),(W,2000))).max(0); print(f"ETH: {len(rows)} versions, best t {t.max():.2f}, luck as high in {100*(b>=t.max()).mean():.0f}%, middle {np.median(b):.2f}")
