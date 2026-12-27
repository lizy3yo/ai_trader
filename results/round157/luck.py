"""late entry, random entries, luck over the whole grid, overlap with the breakout bots"""
import sys; sys.path[:0]=["tools","results/round157"]
import numpy as np, pandas as pd, round157 as R
part=sys.argv[1]; T=pd.read_pickle("results/round157/US100Cash.pkl")
g=T[(T.tf==5)&(T.p==.35)&(T.kind=="E0")].reset_index(drop=True)
tst=lambda r:r.mean()/r.std()*len(r)**.5
if part=="rand":
    m=R.M("US100Cash"); S={d:(a,e,O) for d,a,e,O,_ in R.sessions(m,570)}
    per=lambda r:[round(750*r[k].sum()) for k in (g.y<=2022,g.y.between(2023,2024),g.y>=2025)]
    one=lambda j,d,D,e:R.walk(m,int(j),int(d),[D],e)[3]
    E=np.array([S[x][1] for x in g.day]); A=np.array([S[x][0] for x in g.day]); O=np.array([S[x][2] for x in g.day])
    for late in (0,1,2,5):
        r=np.array([one(j+late,d,D,e) for j,d,D,e in zip(g.j,g.d,g.DS2,E)]); print("enter",late,"min late",round(750*r.sum()),per(r),"t %.1f"%tst(r))
    rng=np.random.default_rng(5); real=g["S2 5"].sum(); res={"same minute, random side":[], "random minute, side of the move so far":[]}
    for k in range(60):
        d=rng.choice([1,-1],len(g)); res["same minute, random side"].append(sum(one(j,x,D,e) for j,x,D,e in zip(g.j,d,g.DS2,E)))
        j=A+rng.integers(15,300,len(g)); j=np.minimum(j,E-5); d=np.where(m.c[j-1]>O,1,-1)
        res["random minute, side of the move so far"].append(sum(one(q,x,D,e) for q,x,D,e in zip(j,d,g.DS2,E)))
    for k,v in res.items(): v=750*np.array(v); print(k,"average $%.0f best $%.0f, real $%.0f beats %.0f%%"%(v.mean(),v.max(),750*real,100*(v<750*real).mean()))
if part=="luck":
    rng=np.random.default_rng(1); tot=None; real={}
    days=np.arange(16000,20900); W=rng.choice(np.float32([-1,1]),(1000,len(days)))
    for s in ("US100Cash","US500Cash","US30Cash","GOLD","BTCUSD","EURUSD","GBPUSD"):
        Q=pd.read_pickle(f"results/round157/{s}.pkl"); mx=np.full(1000,-9.); best=0
        for _,q in Q.groupby(["start","tf","p","kind"]):
            for w in (0,1):
                z=q[q.with4h] if w else q
                if len(z)<100: continue
                X=z[[f"{a} {b}" for a in R.STOPS for b in R.TG]].to_numpy(np.float32); mu,sd=X.mean(0),X.std(0); best=max(best,(mu/sd).max()*len(z)**.5)
                mx=np.maximum(mx,((W[:,z.day.to_numpy()-16000]@((X-mu)/sd))/len(z)**.5).max(1))
        tot=mx if tot is None else np.maximum(tot,mx); print(s,"best t %.1f; luck alone reaches it in %.1f%% (luck's 95%% mark %.1f)"%(best,100*(mx>=best).mean(),np.quantile(mx,.95)),flush=True)
    print("all markets: luck 95%% mark %.1f, 99.9%% mark %.1f"%(np.quantile(tot,.95),np.quantile(tot,.999)))
if part=="bots":
    dd=lambda e:(np.maximum.accumulate(np.r_[0,e])[1:]-e).max()
    s=pd.Series(750*g["S2 5"].to_numpy(),index=pd.to_datetime(g.day,unit="D")); B={"push":s}
    for n in ("config_team_us100","config_team_us500","config_nq_vbo"):
        try: b=pd.read_csv(f"data/backtests/{n}.csv")
        except Exception as x: print(n,x); continue
        c=pd.to_datetime(b.close_time); B[n]=(750*b.pnl/b.risk_amount).groupby(c.dt.normalize()).sum()
    for a in ("2017","2023","2025"):
        D=pd.DataFrame(B)[a:].fillna(0); print("from",a); print("  ",{k:(round(v.sum()),round(dd(v.cumsum().to_numpy()))) for k,v in D.items()}); print("   corr",D.corr().iloc[0].round(2).to_dict())
        for n in list(B)[1:]:
            h=(D.push+D[n])/2; print("   half/half with",n,round(h.sum()),"drop",round(dd(h.cumsum().to_numpy())))
