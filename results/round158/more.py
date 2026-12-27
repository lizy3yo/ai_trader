import pickle, sys
import numpy as np, pandas as pd
sys.path.insert(0,"tools"); sys.path.insert(0,"results/round158"); import round158 as X, read
G0=X.G0
d=pd.read_pickle(X.OUT/"exam_0.pkl"); d["y"]=G0[d.d0*24].year; q=d[(d.kind=="1 Step")&(d.set=="team + push")&(d.mult==1)]
print("team + push 1x, 1 Step, by start year: passed in 3 months / failed in 3 months / starts"); print(q.groupby("y").apply(lambda g:pd.Series(dict(p3=100*((g.res=="pass")&(g.mo<=3)).mean(),fail=100*((g.res=="fail")&(g.mo<=3)).mean(),n=len(g))),include_groups=False).round(0).to_string())
# with buying again after a fail: passed in 3 / 6 months from the first start, fees
for s in ("0","0.05","0.15"):
    d=pd.read_pickle(X.OUT/f"exam_{s}.pkl")
    for kind,name,m,fee in (("1 Step","team + push",1,287),("1 Step","team + push",.75,287),("1 Step","team + both",.75,287),("1 Step","team",1.25,287),("2 Step","team + push",1.5,261),("2 Step","team + both",1,261)):
        g=d[(d.kind==kind)&(d.set==name)&(d.mult==m)].sort_values("d0"); D,R,M=g.d0.to_numpy(),g.res.to_numpy(),g.mo.to_numpy(); out=[]
        for i in np.flatnonzero((D>=2191)&(D+183<=3616)):
            j,t,f=i,0.,0
            while True:
                f+=1; e=(D[j]-D[i])/30.44+M[j]
                if R[j]!="fail" or e>6: break
                k=max(np.searchsorted(D,D[i]+e*30.44),j+1)
                if k>=len(D): break
                j=k
            out.append((R[j]=="pass",e,f))
        o=np.array(out,float); print(s,kind,name,m,"2023-26 with retries: passed in 3 months %.0f%%, in 6 %.0f%%, accounts bought %.2f, fees $%.0f"%(100*(o[:,0]*(o[:,1]<=3)).mean(),100*(o[:,0]*(o[:,1]<=6)).mean(),o[:,2].mean(),fee*o[:,2].mean()))
print("\nfunded 1 Step, 12 months")
for s in ("0","0.05","0.15"):
    f=pd.read_pickle(X.OUT/f"funded_{s}.pkl"); f=f[(f.kind=="1 Step")&(f.mult<=.75)]; f["era"]=np.where(f.d0<2191,"17-22","23-26"); print(s); print(f.groupby(["set","mult","era"]).agg(lost=("res",lambda x:100*(x=="lost").mean()),mo=("mo","mean")).round(0).unstack("era").to_string())
# margin at 1x on $100K; q is price / stop for the team, a distance for p and z
TR=pickle.load(open(X.OUT/"trades.pkl","rb")); _z=np.load("data/backtests/r149/US100Cash.npz"); px={"p":{k:_z[k] for k in "to"}}; px["p"]["t"]=px["p"]["t"]+420; base=int(np.datetime64(G0[0],"m").astype(np.int64)); z=np.zeros(len(G0)+1)
for h0,h1,s,dd,g,v,w,r,q in TR:
    if g in px: q=px[g]["o"][min(np.searchsorted(px[g]["t"],base+h0*60),len(px[g]["o"])-1)]/q
    if g!="z": z[h0:h1]+=X.BASE[g]*1e5*q/(2 if g=="c" else 20)
print("\nmargin team + push 1x at 1:20: 99%% of trading hours under $%.0f, most $%.0f; hours over $80,000: %d"%(np.quantile(z[z>0],.99),z.max(),(z>8e4).sum()))
# how much of the First push trades is skipped or doubled with the US100 bot
P=[t for t in TR if t[4]=="p"]; N=[t for t in TR if t[4]=="n"]; same=opp=0
from collections import defaultdict
dn=defaultdict(list); [dn[t[0]//24].append(t) for t in N]
for t in P:
    o=[u for u in dn[t[0]//24] if u[0]<t[1] and u[1]>t[0]]; same+=any(u[3]==t[3] for u in o); opp+=any(u[3]!=t[3] for u in o)
print("First push nights:",len(P),"US100 bot open the same way",same,"the other way",opp)
