import sys, pickle, json; sys.path.insert(0,"results/round159"); import exact as E, numpy as np, pandas as pd
from money import SIX, SEV
K,G0,Y=E.K,E.G0,E.Y; use=pickle.load(open(Y.OUT/"trades.pkl","rb")); f6,f7=E.sizes(use,SIX,.02),E.sizes(use,SEV,.01); out={}
ST={y:max(2,int((pd.Timestamp(y,1,1)-G0[0]).days)) for y in range(2017,2027)}; E.load(f6,0); ex={y:K.exam(d,(0,),"1 Step",min(d+366,3616)) for y,d in ST.items()}; E.load(f7,0); out["paid"]={}
for y,(res,t) in ex.items():
    pay,how=K.funded(t,(0,),"1 Step",min(int((pd.Timestamp(y+1,1,1)-G0[0]).days),3616)) if res=="pass" else ([],"-")
    m={}
    for d,x in pay: k=G0[d*24].month; m[k]=m.get(k,0)+x
    out["paid"][y]=[round(m.get(k,0)) for k in range(1,13)]; print(y,res,G0[min(t*24,len(G0)-1)].date(),how,out["paid"][y],"kept",sum(out["paid"][y])-287)
for key,f in (("after",f7),("exam",f6)):
    live,rows={},[]
    for h0,h1,s,d,g,v,w,r in use:
        if not f[g]: continue
        live[s]=[q for q in live.get(s,[]) if q[0]>h0]
        if any(q[1]!=d for q in live[s]): continue
        live[s].append((h1,d)); rows.append((G0[min(h1,len(G0)-1)],r*f[g]*1e5))
    t=pd.DataFrame(rows,columns=["t","p"]).sort_values("t"); g=t.groupby([t.t.dt.year,t.t.dt.month]).p.agg(["sum","size"]); e=t.p.cumsum(); x=g["sum"]
    out[key]={y:[[round(x.get((y,m),0)),int(g["size"].get((y,m),0))] for m in range(1,13)] for y in range(2017,2027)}
    print(key,"drop",round((e.cummax()-e).max()),"win",round(100*(t.p>0).mean()),"total",round(t.p.sum()),"up months",(x>0).sum(),len(x),"since 2025",round(x.loc[2025:].sum()/23))
print(json.dumps(out,separators=(",",":")))
