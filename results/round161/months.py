import importlib.util as U,json,pickle,numpy as np,pandas as pd
s=U.spec_from_file_location("r161","results/round161/run.py"); M=U.module_from_spec(s); s.loader.exec_module(M); E,K,R=M.E,M.K,M.R; G0=E.G0; use=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); J={}
for a in ("FTMO $10K","FTMO $10K, 3% day version","The5ers $10K"):
    kind,size,*_,fee=M.ACC[a]; E.load(R.lots(use,R.MIX["six"],.03,size),0); K.A["size"]=size
    dd=list(range(3287,3616-91,7)); q=[K.exam(d,(0,),kind,3616) for d in dd]; print(a,"2026 starts",len(q),"3m %.0f so far %.0f failed %.0f"%(100*np.mean([r=="pass" and t-d<=91 for (r,t),d in zip(q,dd)]),100*np.mean([r=="pass" for r,_ in q]),100*np.mean([r=="fail" for r,_ in q])))
    ST={y:max(2,(pd.Timestamp(y,1,1)-G0[0]).days) for y in range(2017,2027)}; ex={y:K.exam(d,(0,),kind,min(d+730,3616)) for y,d in ST.items()}; f=R.lots(use,R.MIX["nine"],.0175,size); E.load(f,0); K.A["size"]=size; J[a]={}
    for y,(r,t) in ex.items():
        pay,how=M.paid(t,a,min((pd.Timestamp(y+1,1,1)-G0[0]).days,3616)) if r=="pass" and G0[t*24].year==y else ([],"-"); m=[0]*12
        for d,x in pay: m[G0[d*24].month-1]+=x
        J[a][y]=[[round(x) for x in m],round(sum(m)-(0 if pay else fee)),r+" "+G0[min(t*24,len(G0)-1)].strftime("%b %d").replace(" 0"," ")]; print(y,J[a][y],how)
    v=[x[1] for x in J[a].values()]; print("avg",round(np.mean(v)),"paid months",sum(z>0 for x in J[a].values() for z in x[0])); print({E.Y.NAMES[i]:round(z*size*1000) for i,z in enumerate(f) if z})
print(json.dumps(J,separators=(",",":")))
