"""Round 167: one table for every old scalp at Exness-like costs. python results/round167/score.py A|B"""
import sys,pickle,glob,itertools; from pathlib import Path
import numpy as np,pandas as pd
V=sys.argv[1]; W=Path("results") if V=="XM" else Path(r"C:\Users\User\AppData\Local\Temp\claude\s\319411414652\scratchpad\r167")/V/"results"; sys.path.insert(0,"tools"); rows=[]; names=set(sys.argv[2:])
C=[np.datetime64("2023-01-01"),np.datetime64("2025-01-01")]
def add(rnd,ver,sym,t,R):
    R=np.asarray(R,float); ok=np.isfinite(R); R=R[ok]; t=np.asarray(t).astype("datetime64[ns]")[ok]; k=t>=np.datetime64("2017-01-01"); R,t=R[k],t[k]
    if len(R)<2: return
    p=np.searchsorted(C,t,"right"); rows.append((rnd,ver,sym,len(R),100*(R>0).mean(),R.mean(),R.sum(),*[R[p==i].sum() for i in range(3)],R.mean()/max(R.std(),1e-9)*len(R)**.5))
def put(rnd,ver,sym,n,win,avg,ps,t): rows.append((rnd,ver,sym,n,win,avg,sum(ps),*ps,t))
def r164():
    import round164 as Q; G=pickle.load(open(W/"round164/trades.pkl","rb"))
    for tr,e,f,ord_,gold,r in itertools.product((1,0),"AB",(0,1),(0,1),(0,1),Q.EX):
        if ord_ and not tr: continue
        q=Q.pick(G[1.,tr,0],e,f,"200+20/50" if ord_ else "200",gold,r); add("164 8/13/21 first cross",f"{e} fresh{f} 4h{tr}{ord_} gold{gold} {r}","GOLD",q.t,q.R)
def r148():
    for s in ("GOLD","EURUSD","BTCUSD"):
        x=pickle.load(open(W/f"round148/{s}.pkl","rb"))[0]
        for k,t in x.items():
            if hasattr(t,"R"): add("148 First Candle",f"{k[0]} {k[1]}R",s,t.ny,t.R); q=t[t.trend]; add("148 First Candle",f"{k[0]} {k[1]}R trend",s,q.ny,q.R)
def r163():
    d=pd.read_pickle(W/"round163/all.pkl"); d=d[(d["mult"]==1)&d.sym.isin(["GOLD","EURUSD","GBPUSD","USDJPY","BTCUSD"])]
    for (f,v,s),g in d.groupby(["fam","ver","sym"]): add("163 online scalps",f"{f} {v}",s,pd.to_datetime(g.tin,unit="m"),g.R)
def r146():
    import round143
    for tf in ("5m","15m"):
        T,S=pickle.load(open(W/f"round146/{tf}.pkl","rb"))
        for (n,h,tp) in S:
            q=T[n][T[n][h]].sort_values("j"); keep=[];busy=-1
            for i,(j,x) in enumerate(zip(q.j,q[f"x{tp}"])):
                if j>busy: keep.append(i);busy=x
            q=q.iloc[keep]; add("146 8/13/21 as 20/50",f"{tf} {n} {h} {tp}R","GOLD",q.t,q[f"r{tp}"]/750)
def r162():
    import round162 as Q
    for f in glob.glob(str(W/"round162/*.pkl")):
        z=pickle.load(open(f,"rb"))
        if not isinstance(z,dict) or "res" not in z: continue
        for (tf,sx),T in z["res"].items():
            if sx!=1 or tf not in("1m","3m","5m","15m"): continue
            for w in ("GOLD H","ASIA","ALL"):
                for r in Q.RR: g=Q.book(Q.hours(T,w),r); add("162 20/50",f"{tf} {w} {r}R",z["sym"],g.t,g[f"r{r}"]) if len(g) else None
def r141():
    for f in glob.glob(str(W/"round141/*m.pkl")):
        s=Path(f).stem; res,_=pickle.load(open(f,"rb"))
        for (kind,q,g,e),x in res.items():
            if isinstance(e,str) and e!="FLIP": continue
            n,z,zz,w=x.T; N=n.sum()
            if N<2: continue
            m=z.sum()/N; sd=max(zz.sum()/N-m*m,1e-9)**.5; put("141 every EMA cross",f"{s.split('_')[1]} {kind} {q[0]}/{q[1]} {('ALL','TREND','CHECKS')[g]} {e}",s.split("_")[0],int(N),100*w.sum()/N,m,list(z),m/sd*N**.5)
def r92():
    A=pickle.load(open(W/"round92/agg.pkl","rb"))
    for s,a in A.items():
        if s=="ETHUSD": continue
        for (tf,en,sk) in {k[:3] for k in a}:
            if en=="E0 random": continue
            for rr in (.5,1.,1.5,2.,3.):
                x=[a[tf,en,sk,p] for p in(0,1,2)]; N=sum(q["n"] for q in x); S=[q["today",rr] for q in x]; m=sum(q[0] for q in S)/N; sd=(sum(q[1] for q in S)/N-m*m)**.5; put("92 reward to risk",f"{tf}m {en} 1:{rr} stop{sk}",s,N,100*sum(q[2] for q in S)/N,m,[q[0] for q in S],m/sd*N**.5)
def r77():
    z=np.load(W/"round77/grid_today.npz"); K=pickle.load(open(W/"round77/keys_today.pkl","rb")); S,N=z["S"],z["N"]
    for i,k in enumerate(K):
        if k[0]>15: continue
        s=S[i].astype(float); n=int(N[i].sum())
        if n>1: put("77 gold pullbacks"," ".join(map(str,k)),"GOLD",n,np.nan,s.sum()/n,[s[:72].sum(),s[72:96].sum(),s[96:].sum()],s.mean()/max(s.std(ddof=1),1e-9)*119**.5)
def csvh(rnd,f):
    d=pd.read_csv(W/f)
    for r in d.itertuples(): x=r._asdict(); put(rnd,f"{x['entry']} {x.get('tf')} {x.get('trend')} {x.get('min')}min","GOLD",x["n"],x.get("_6",np.nan),x["avg"],[x["_9"],x["_10"],x["_11"]],np.nan)
def r166(): csvh("166 cross, out 1-10 min","round166/history.csv")
def s3():
    d=pd.read_pickle(W/"scalp3/all_scored.pkl"); rows.extend(d.itertuples(index=False,name=None))
def pk(rnd,sub,tot):
    for f in glob.glob(str(W/sub)):
        s=Path(f).stem.split("_")[0]; d=pd.read_pickle(f)
        d=d[d.tf.isin(["1m","3m","5m","15m"])] if "tf" in d else d
        cols=[c for c in d.columns if c not in("n","win","usd","total","avg","dd","drop","mo","per","per100","p1","p2","p3","t","ok","video","sigavg")]
        for r in d[d.n>1].to_dict("records"): put(rnd," ".join(str(r[c]) for c in cols),s,r["n"],r["win"],r["avg"]/750,[r[p]/750 for p in("p1","p2","p3")],r.get("t",np.nan))
def r152(): pk("152 sweep + inverse gap","round152/*_ver.pkl","total")
def r155(): pk("155 zones + tape","round155/*_versions.pkl","usd")
def r156(): pk("156 gap + liquidity","round156/*_versions.pkl","usd")
for f in (r164,r148,r163,r146,r162,r141,r92,r77,r166,s3,r152,r155,r156):
    if names and f.__name__ not in names: continue
    try: f()
    except FileNotFoundError as e: print("missing",f.__name__,str(e)[-60:])
D=pd.DataFrame(rows,columns="round ver sym n win avg tot p1 p2 p3 t".split()); D["all3"]=(D[["p1","p2","p3"]]>0).all(axis=1)&(D.n>=100); D.to_pickle(f"results/round167/scored_{V}.pkl")
pd.set_option("display.width",220,"display.max_rows",300,"display.max_colwidth",60)
if __name__=="__main__":
    for r,g in D[D.n>=100].groupby("round"): print(f"{r:26s} {len(g):6d} versions, money {(g.tot>0).sum():5d} ({100*(g.tot>0).mean():.0f}%), all three periods {g.all3.sum():4d}, of those t>=3: {(g.all3&(g.t>=3)).sum():3d}, best t {g.t.max():.1f}, luck alone ~{(2*np.log(len(g)))**.5:.1f}")
    print(D[D.all3].sort_values("t",ascending=False).groupby("round").head(5).round(2).to_string())
