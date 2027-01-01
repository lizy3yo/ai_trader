"""The six running bots on FTMO 2-Step Swing, 5% a day (10%+5%) and 3% a day (10%+6%), $10K and $100K. python results/round161/ftmo6.py"""
import sys,json,importlib.util as U,numpy as np,pandas as pd,pickle
from multiprocessing import Pool
s=U.spec_from_file_location("g100","results/round161/gft100.py"); G=U.module_from_spec(s); s.loader.exec_module(G)
E,K,R,M,G0,END=G.E,G.K,G.R,G.M,G.G0,G.END
FEE={10:105,100:515}
for z in FEE: M.ACC[f"5 {z}"]=("FTMO",z,14,14,0,20,FEE[z]); M.ACC[f"3 {z}"]=("SWG3",z,14,14,0,20,FEE[z])
def go(a):
    lim,sz,pct,slip=a; acc=f"{lim} {sz}"; kind=M.ACC[acc][0]; dl=K.KIND[kind][1]; fee=FEE[sz]; f=np.zeros(14); want=pct/100*sz*1000
    for n in range(6): u=R.risk[n][0]; k=np.floor(want/u+1e-9); k=1 if k==0 and u<=1.5*want else k; f[n]=k*u/(sz*1000)
    E.load(f,slip); K.A["size"]=sz; mon=lambda d:(G0[d*24].year,G0[d*24].month); o=dict(lim=lim,sz=sz,pct=pct,slip=slip,risk=[round(x*sz*1000) for x in f[:6]])
    def one(d,e):
        r,t=K.exam(d,(0,),kind,e)
        if r!="pass" or t>=e: return r,t,[],"-",t
        p,how=M.paid(t,acc,e); l=e
        if how=="lost":
            fall,mn,cl,ff,fl,n=K.cut(t,e-t,(0,)); pp=dict(p); tk=0.
            for i in range(n):
                if fall[i]>=dl or mn[i]-tk<=-.10: l=t+i; break
                if t+i in pp: tk+=pp[t+i]/.8/(sz*1000)
        return r,t,p,how,l
    di=lambda y:max(2,(pd.Timestamp(y,1,1)-G0[0]).days); o["jan"]={}
    for y in range(2017,2027):
        e=min(di(y+1),END); r,t,p,how,l=one(di(y),min(di(y)+730,END)); p=[q for q in p if q[0]<e]; o["jan"][y]=[round(sum(x for _,x in p)-(0 if p else fee)),r,str(G0[min(t*24,len(G0)-1)].date())]
    net={};ex=set();d=2;b=lo=fa=0;ev=[]
    while d<END-1:
        k=mon(d); net[k]=net.get(k,0)-fee; b+=1; r,t,p,how,l=one(d,END); ex|={mon(q) for q in range(d,min(t,END))}
        for q,x in p: net[mon(q)]=net.get(mon(q),0)+x
        if p: net[mon(p[0][0])]+=fee
        fa+=r=="fail"; lo+=how=="lost"; ev.append((str(G0[d*24].date()),r,str(G0[min(t*24,len(G0)-1)].date()),how,str(G0[min(l*24,len(G0)-1)].date())))
        if r=="open" or (r!="fail" and how!="lost"): break
        d=(t if r=="fail" else l)+1
    o.update(net={f"{y}-{m}":round(v) for (y,m),v in net.items()},exam=[f"{y}-{m}" for y,m in ex],bought=b,lost=lo,failed=fa,ev=ev,st={})
    S=[]
    for d in range(2,END-365,7):
        r,t,p,how,l=one(d,d+365); S.append((d,r,(t-d)/30.44,sum(x for _,x in p)-(0 if p else fee),how))
    s=pd.DataFrame(S,columns="d r mo k how".split())
    for n,g in (("17-22",s[s.d<2191]),("23-",s[s.d>=2191])):
        p=g.r=="pass"; o["st"][n]=dict(p6=round(100*(p&(g.mo<=6)).mean()),p12=round(100*p.mean()),fail=round(100*(g.r=="fail").mean()),lost=round(100*(g.how=="lost").mean()),kept=round(g.k.mean()),none=round(100*(g.k<0).mean()),mid=round(g.mo[p].median(),1) if p.any() else None)
    return o
if __name__=="__main__":
    J=[(l,z,q,sl) for z in (10,100) for l in (5,3) for q in (.3,.4,.5,.75) for sl in (0,.15)]
    with Pool(6) as p: O=p.map(go,J,chunksize=1)
    json.dump(O,open("results/round161/ftmo6.json","w")); ms=[f"{y}-{m}" for y in range(2017,2027) for m in range(1,13)]
    for o in O:
        T=[o["net"].get(m,0) for m in ms]
        print(o["sz"],"K",o["lim"],"%day risk",o["pct"],"slip",o["slip"],o["risk"],"| run",sum(T),"last12",sum(T[-13:-1]),"bought",o["bought"],"lost",o["lost"],"failed",o["failed"],"| jan",round(np.mean([v[0] for v in o["jan"].values()])),"|",o["st"]["17-22"],"|",o["st"]["23-"])
