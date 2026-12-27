"""Own code for the lead from the raw gold file: 1h candles, plain loops, result minute by minute with the raw spread floor ignored (0.3 flat)."""
import pickle; from pathlib import Path
import numpy as np, pandas as pd
D=Path(__file__).parent; d=pd.read_csv(D.parents[1]/"data/m1/gold_m1.csv",parse_dates=["time"]); d=d[(d.time>="2019-01-01")]
ny=d.time.dt.tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
d=d.assign(ny=ny).dropna(subset=["ny"]).drop_duplicates("ny").set_index("ny").sort_index()
g=d.groupby(d.index.floor("60min")); b=g.agg(o=("open","first"),h=("high","max"),l=("low","min"),c=("close","last"),n=("open","size")); b=b[b.n>=20]
pc=b.c.shift(); A=(pd.concat([b.h,pc],axis=1).max(axis=1)-pd.concat([b.l,pc],axis=1).min(axis=1)).rolling(14).mean().to_numpy(); X=b.index; got=[]
for dr in (1,-1):
    H,L,O,C=(x.to_numpy() for x in ((b.h,b.l,b.o,b.c) if dr>0 else (-b.l,-b.h,-b.o,-b.c))); n=len(H)
    low=lambda q,k:q>=k and q+k<n and L[q]<min(L[q-k:q]) and L[q]<=min(L[q+1:q+k+1])
    high=lambda q,k:q>=k and q+k<n and H[q]>max(H[q-k:q]) and H[q]>=max(H[q+1:q+k+1])
    for i in range(320,n-6):
        if not L[i]-H[i-2]>=.1*A[i]: continue
        t=next((k for k in range(i+1,min(i+201,n-1)) if L[k]<=L[i]),None)
        if t is None: continue
        ps=[p for p in range(i+1,t-2) if low(p,2)]
        if not ps or any(C[q]>max(H[i:p+1]) for p in ps for q in range(p+1,t)): continue
        if L[ps[-1]]-L[i]>A[t-1]: continue
        s=next(q for q in range(i-1,0,-1) if low(q,5))
        if i-s>200 or s+5>t: continue
        z=next(q for q in range(s-1,0,-1) if high(q,5))
        if not max(H[i:t])>H[z]: continue
        for u in range(t,min(t+10,n-1)):
            if C[u]<H[i-2]: break
            if C[u]>L[i] and C[u]>O[u]: got.append((X[u]+pd.Timedelta(hours=1),dr,min(L[s:i+1])-.1*A[t-1])); break
E=pickle.load(open(D/"lead.pkl","rb")); lo,hi=pd.Timestamp("2019-04-01"),pd.Timestamp("2026-11-01")
mm=d.index; f=lambda t:mm[min(mm.searchsorted(t),len(mm)-1)]
o2={(f(t),dr) for t,dr,_ in got if lo<=f(t)<hi}; e2={(pd.Timestamp(t),k) for t,k in zip(E.t,E.d) if lo<=t<hi}
print("signals since April 2019: own",len(o2),"engine",len(e2),"same",len(o2&e2),"own only",sorted(o2-e2)[:3],"engine only",sorted(e2-o2)[:3])
same=n=0
for t,dr,st in got:
    t=f(t); q=E[(E.t==t)&(E.d==dr)]
    if not (lo<=t<hi) or not len(q): continue
    px=d.open[t]+(.3 if dr>0 else 0); dist=(px-(st*dr))*dr; w=d[t:t+pd.Timedelta(days=30)]; h,l=w.high.to_numpy(),w.low.to_numpy()
    bad=(l<=px-dist) if dr>0 else (h+.3>=px+dist); goodd=(h>=px+dist) if dr>0 else (l+.3<=px-dist); goodd=goodd.copy(); goodd[0]=False
    a=np.argmax(bad) if bad.any() else 10**9; c=np.argmax(goodd) if goodd.any() else 10**9; n+=1; same+=(c<a)==(q.r1.iloc[0]>0)
print("same winner or loser",same,"of",n)
