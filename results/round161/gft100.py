"""Breakout team (six running bots) on GFT $100K: 2 Step GOAT (exam) and Instant Premium (no exam), month by month. python results/round161/gft100.py"""
import importlib.util as U,inspect,json,pickle,sys,numpy as np,pandas as pd
from multiprocessing import Pool
sys.path[:0]=["results/round159","results/round160","tools"]
s=U.spec_from_file_location("r161","results/round161/run.py"); M=U.module_from_spec(s); s.loader.exec_module(M)
E,K,R=M.E,M.K,M.R; G0=E.G0; END=3616
import round139 as I
assert I.X.A is K.A and I.X is K, "engines do not share trades"
def patch(f,mod,reps):
    t=inspect.getsource(f)
    for a,b in reps: assert a in t,a; t=t.replace(a,b)
    ns=dict(vars(mod)); exec(t,ns); return ns[f.__name__]
fund=patch(K.funded,K,[('return out, "lost"','return out, "lost", d0 + d'),('return out, "alive"','return out, "alive", end')])
inst=patch(I.life,I,[("def life(d0, c, kind, buf=0.0)","def life(d0, c, kind, end, buf=0.0)"),("30 if daily else 730","end - d0"),("return out, d, \"lost\"","return out, \"lost\", d0 + d"),("return out, n, \"alive\"","return out, \"alive\", end"),("out.append((min(acct, cap) if len(out) < 2 else acct) * size * split * .97)","out.append((d0 + d, (min(acct, cap) if len(out) < 2 else acct) * size * split * .97))")])
def size(q):
    f=np.zeros(14)
    for n in range(6): u=R.risk[n][0]; f[n]=np.floor(q/u+1e-9)*u/1e5
    return f
FEE={"exam":261,"instant":666}
def one(kind,d,end):
    """result of the exam, day it ended, payouts, how, last day"""
    if kind=="instant": p,how,l=inst(d,(0,),"Premium",end); return "none",d,p,how,l
    r,t=K.exam(d,(0,),"2 Step",end)
    if r!="pass" or t>=end: return r,t,[],"-",t
    p,how,l=fund(t,(0,),"2 Step",end); return r,t,p,how,l
def go(z):
    kind,q,slip=z; use=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); f=size(q); E.load(f,slip); K.A["size"]=100; fee=FEE[kind]
    di=lambda y:max(2,(pd.Timestamp(y,1,1)-G0[0]).days); mon=lambda d:(G0[d*24].year,G0[d*24].month)
    o=dict(kind=kind,q=q,slip=slip,risk=[round(x*1e5) for x in f[:6]],jan={},ev=[])
    for y in range(2017,2027):
        e=min(di(y+1),END); r,t,p,how,l=one(kind,di(y),min(di(y)+730,END)); m=[0]*12
        for d,x in p:
            if d<e: m[mon(d)[1]-1]+=x
        st="open" if t>=e and kind=="exam" else r
        o["jan"][y]=[[round(x) for x in m],round(sum(m)-fee),r,str(G0[min(t*24,len(G0)-1)].date()),how if l<e else "alive",str(G0[min(l*24,len(G0)-1)].date())]
    run={};fees={};state={};d=2;bought=0;lost=failed=0
    while d<END-1:
        k=mon(d); fees[k]=fees.get(k,0)+fee; bought+=1; r,t,p,how,l=one(kind,d,END)
        for a in range(d,min(t,END)): state[mon(a)]="e"
        for a,x in p: run[mon(a)]=run.get(mon(a),0)+x
        o["ev"].append((str(G0[d*24].date()),r,str(G0[min(t*24,len(G0)-1)].date()),how,str(G0[min(l*24,len(G0)-1)].date()),round(sum(x for _,x in p))))
        failed+=r=="fail"; lost+=how=="lost"
        if r=="open" or (r!="fail" and how!="lost"): break
        d=(t if r=="fail" else l)+1
    o.update(run={f"{a}-{b}":round(v) for (a,b),v in run.items()},fees={f"{a}-{b}":v for (a,b),v in fees.items()},exam=[f"{a}-{b}" for a,b in state],bought=bought,lost=lost,failed=failed)
    S=[]
    for d in range(2,END-365,7):
        r,t,p,how,l=one(kind,d,d+365); S.append((d,r,(t-d)/30.44,sum(x for _,x in p)-fee,how,(p[0][0]-d)/30.44 if p else np.nan))
    s=pd.DataFrame(S,columns="d r mo k how first".split()); o["st"]={}
    for n,g in (("17-22",s[s.d<2191]),("23-",s[s.d>=2191])):
        p=g.r=="pass"; o["st"][n]=dict(p6=100*(p&(g.mo<=6)).mean(),p12=100*p.mean(),fail=100*(g.r=="fail").mean(),lost=100*(g.how=="lost").mean(),kept=g.k.mean(),mid=g.k.median(),none=100*(g.k<0).mean(),first=g["first"].median())
    return o
if __name__=="__main__":
    J=[(k,q,sl) for k in ("exam","instant") for q in ((300,400,500) if k=="exam" else (75,100,150,200,300)) for sl in (0,.15)]
    with Pool(6) as p: O=p.map(go,J,chunksize=1)
    json.dump(O,open("results/round161/gft100.json","w"))
    L12=["2025-12"]+[f"2026-{m}" for m in range(1,12)]
    for o in O:
        T=sum(o["run"].values()); F=sum(o["fees"].values()); print("\n###",o["kind"],o["q"],"slip",o["slip"],o["risk"])
        for n,v in o["st"].items(): print("  ",n,{a:round(b,1) for a,b in v.items()})
        print("   run paid",T,"fees",F,"bought",o["bought"],"lost",o["lost"],"failed",o["failed"],"paid months",len(o["run"]),"last12",sum(o["run"].get(k,0)-o["fees"].get(k,0) for k in L12),"jan avg",round(np.mean([v[1] for v in o["jan"].values()])))
        if o["slip"]==0: print("  ",o["ev"][:12]); [print("   ",y,v) for y,v in o["jan"].items()]
