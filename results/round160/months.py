import sys, json; sys.path.insert(0,"results/round160"); import run as R, numpy as np, pandas as pd, pickle
E,K=R.E,R.K; G0=E.G0; use=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); fx,ff=R.lots(use,R.MIX["six"],.03,10),R.lots(use,R.MIX["nine"],.0125,10)
for n,f in (("exam",fx),("after",ff)): print(n,{E.Y.NAMES[i]:round(v*1e4) for i,v in enumerate(f) if v})
ST={y:max(2,(pd.Timestamp(y,1,1)-G0[0]).days) for y in range(2017,2027)}; E.load(fx,0); K.A["size"]=10; ex={y:K.exam(d,(0,),"2 Step",min(d+730,3616)) for y,d in ST.items()}
q=[K.exam(d,(0,),"2 Step",3616) for d in range(3287,3616-91,7)]; dd=list(range(3287,3616-91,7)); print("2026 starts",len(q),"passed in 3 months %.0f passed so far %.0f failed %.0f"%(100*np.mean([r=="pass" and t-d<=91 for (r,t),d in zip(q,dd)]),100*np.mean([r=="pass" for r,t in q]),100*np.mean([r=="fail" for r,t in q])))
E.load(ff,0); K.A["size"]=10; o={}
for y,(r,t) in ex.items():
    pay,how=K.funded(t,(0,),"2 Step",min((pd.Timestamp(y+1,1,1)-G0[0]).days,3616)) if r=="pass" and G0[t*24].year==y else ([],"-"); m=[0]*12
    for d,x in pay: m[G0[d*24].month-1]+=x
    o[y]=[round(x) for x in m]; print(y,r,G0[min(t*24,len(G0)-1)].date(),how,o[y],round(sum(m)-39))
print(json.dumps(o,separators=(",",":")))
