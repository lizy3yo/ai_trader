"""PO10 on Bitcoin, real XM ticks Jun 29 - Nov 12 2026: each trade's entry and exit at the real bid/ask against the 1-minute model."""
import sys,glob; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round163 as Q
m=Q.M("BTCUSD"); R=[]; Q.fam_a(m,R,his=(660,),vers=[("stop 3, no 1m exit",3,0)]); d=pd.DataFrame(R,columns="fam ver sym tin tout d R bp cost".split()); d["t"]=pd.to_datetime(d.tin,unit="m"); d.to_pickle("results/round167/btc_po10.pkl")
Z=[np.load(f) for f in sorted(glob.glob("data/ticks/btcusd_*.npz"))]; t,B,A=(np.concatenate([z[k] for z in Z]) for k in("time_msc","bid","ask")); q=np.argsort(t,kind="stable"); t,B,A=t[q],B[q],A[q]
x=d[(d.tin*60000>=t[0])&(d.tout*60000<=t[-1])]; px=d.bp; print("trades in the tick window",len(x)); out=[]
for r in x.itertuples():
    for late in (0,5000):
        j=np.searchsorted(t,r.tin*60000+late); k=np.searchsorted(t,(r.tout+1)*60000) 
        k=min(k,len(t)-1); p=A[j] if r.d>0 else B[j]; out.append((late,r.R,r.d*((B[k] if r.d>0 else A[k])-p),A[j]-B[j],r.bp*p/1e4,(t[j]-r.tin*60000)/1000))
o=pd.DataFrame(out,columns="late R usd spread model_usd gap_s".split()); print(o.groupby("late").agg(n=("R","size"),modelR=("R","sum"),model_usd=("model_usd","sum"),tick_usd=("usd","sum"),spread=("spread","median"),gap=("gap_s","max")).round(1)); print("$ move per trade vs unit, last trades\n",d.tail(6)[["t","d","R","bp"]].to_string())
