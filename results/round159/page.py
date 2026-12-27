"""month_tables.html: year x month profit for each strategy ($750 a trade) and the two mixes at their own sizes."""
import json, pickle, sys
import numpy as np
sys.path.insert(0,"results/round159"); import exact as E
Y,G0=E.Y,E.G0; TR=pickle.load(open(Y.OUT/"trades.pkl","rb"))
def one(f):
    live,rows={},[]
    for h0,h1,s,d,g,v,w,r in TR:
        if not f[g]: continue
        live[s]=[y for y in live.get(s,[]) if y[0]>h0]
        if any(y[1]!=d for y in live[s]): continue
        live[s].append((h1,d)); rows.append((h1,r*f[g]*1e5))
    rows.sort(); m={}
    for h,p in rows:
        t=G0[min(h,len(G0)-1)]; k=f"{t.year}-{t.month}"; m.setdefault(k,[0,0]); m[k][0]+=p; m[k][1]+=1
    e=np.r_[0,np.cumsum([p for _,p in rows])]
    return dict(m={k:[round(a),b] for k,(a,b) in m.items()},win=round(100*np.mean([p>0 for _,p in rows])),dd=round((np.maximum.accumulate(e)-e).max()))
D=[]
for title,name,sc in (("Exam mix","gold, ETH, US100, US500, push, crossover",.025),("After-passing mix","gold, BTC, ETH, US100, 20/50, crossover, 50 line",.01)):
    f=E.sizes(TR,E.MIX[name],sc); D.append(dict(n=title,s="Risk a trade: "+", ".join(f"{Y.NAMES[i]} ${v*1e5:,.0f}" for i,v in enumerate(f) if v)+".",**one(f)))
for i in (0,1,2,3,4,5,6,7,8,9,10,12):
    f=np.zeros(14); f[i]=.0075; D.append(dict(n=Y.NAMES[i],s="Alone, $750 a trade.",**one(f)))
for x in D: 
    v=[a for a,_ in x["m"].values()]; late=[a for k,(a,_) in x["m"].items() if int(k[:4])>=2025]; print(x["n"],"total",sum(v),"since 2025 a month",round(sum(late)/23),"drop",x["dd"],"worst month",min(v))
html=open("results/round159/template.html",encoding="utf-8").read().replace("__DATA__",json.dumps(D,separators=(",",":")))
open("results/round159/month_tables.html","w",encoding="utf-8").write(html)
