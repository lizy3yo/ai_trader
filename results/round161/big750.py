"""$750 a trade on a $100K account: the six running bots, and the 20/50 alone. The5ers, GFT with exam, GFT no exam."""
import sys,json,importlib.util as U,numpy as np,pandas as pd,pickle
from multiprocessing import Pool
s=U.spec_from_file_location("g100","results/round161/gft100.py"); G=U.module_from_spec(s); s.loader.exec_module(G)
E,K,R,M,G0,END=G.E,G.K,G.R,G.M,G.G0,G.END
M.ACC["T5 100"]=("T5",100,14,14,3,20,455); FEE={"exam":261,"instant":666,"t5":455}
SETS={"six":range(6),"2050":(6,)}
def t5(d,end):
    r,t=K.exam(d,(0,),"T5",end)
    if r!="pass" or t>=end: return r,t,[],"-",t
    p,how=M.paid(t,"T5 100",end); l=end
    if how=="lost":
        fall,mn,cl,f,flat,n=K.cut(t,end-t,(0,)); pp=dict(p); tk=0.
        for k in range(n):
            if fall[k]>=.05 or mn[k]-tk<=-.10: l=t+k; break
            if t+k in pp: tk+=pp[t+k]/8e4
    return r,t,p,how,l
one=lambda k,d,e: t5(d,e) if k=="t5" else G.one(k,d,e)
def go(z):
    name,q,kind,slip=z; use=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); f=np.zeros(14)
    for n in SETS[name]: u=R.risk[n][0]; f[n]=np.floor(q/u+1e-9)*u/1e5
    E.load(f,slip); K.A["size"]=100; fee=FEE[kind]; mon=lambda d:(G0[d*24].year,G0[d*24].month); o=dict(name=name,q=q,kind=kind,slip=slip)
    raw={}
    for _,h0,h1,qq,v,w,r in K.A["L"]:
        if h1<len(G0): c=raw.setdefault(f"{G0[h1].year}-{G0[h1].month}",[0,0]); c[0]+=qq*r*1e5; c[1]+=1
    net={};ex=set();d=2;b=lo=fa=ps=0;ev=[]
    while d<END-1:
        k=mon(d); net[k]=net.get(k,0)-fee; b+=1; r,t,p,how,l=one(kind,d,END)
        if kind!="instant": ex|={mon(a) for a in range(d,min(t,END))}
        for a,x in p: net[mon(a)]=net.get(mon(a),0)+x
        if p and kind=="t5": net[mon(p[0][0])]+=fee
        fa+=r=="fail"; lo+=how=="lost"; ps+=r=="pass"; ev.append((str(G0[d*24].date()),r,how,str(G0[min(l*24,len(G0)-1)].date())))
        if r=="open" or (r!="fail" and how!="lost"): break
        d=(t if r=="fail" else l)+1
    S=[]
    for d in range(2191,END-365,7):
        r,t,p,how,l=one(kind,d,d+365); S.append((r,(t-d)/30.44,sum(x for _,x in p)-(0 if p and kind=="t5" else fee),how))
    s=pd.DataFrame(S,columns="r mo k how".split()); p=s.r=="pass"
    o.update(raw={k:[round(c[0]),c[1]] for k,c in raw.items()},net={f"{a}-{m}":round(v) for (a,m),v in net.items()},exam=[f"{a}-{m}" for a,m in ex],bought=b,lost=lo,failed=fa,passed=ps,ev=ev,
      st=dict(p6=round(100*(p&(s.mo<=6)).mean()),p12=round(100*p.mean()),fail=round(100*(s.r=="fail").mean()),lost=round(100*(s.how=="lost").mean()),kept=round(s.k.mean()),none=round(100*(s.k<0).mean())))
    return o
if __name__=="__main__":
    with Pool(6) as p: O=p.map(go,[(n,750,k,sl) for n in SETS for k in FEE for sl in (0,.15)],chunksize=1)
    json.dump(O,open("results/round161/big750.json","w")); ms=[f"{y}-{m}" for y in range(2017,2027) for m in range(1,13)]
    for o in O:
        T=[o["net"].get(m,0) for m in ms]; print("\n###",o["name"],o["kind"],o["slip"],"total",sum(T),"last12",sum(T[-13:-1]),"up",sum(x>0 for x in T),"bought",o["bought"],"passed",o["passed"],"failed",o["failed"],"lost",o["lost"],o["st"])
        if not o["slip"]:
            print("|".join(" ".join("n" if (y,m)==(2026,12) else str(o["net"][f"{y}-{m}"]) if o["net"].get(f"{y}-{m}") else ("e" if f"{y}-{m}" in o["exam"] else "0") for m in range(1,13)) for y in range(2017,2027)),[sum(T[i*12:i*12+12]) for i in range(10)]); print(o["ev"][:6])
        if o["kind"]=="t5" and not o["slip"]:
            r=[o["raw"].get(m) for m in ms]; print("RAW","|".join(" ".join("/".join(map(str,x)) if x else "." for x in r[i*12:i*12+12]) for i in range(10)),[sum(x[0] for x in r[i*12:i*12+12] if x) for i in range(10)],sum(x[0] for x in r if x),"last12",sum(x[0] for x in r[-13:-1] if x))
            e=np.cumsum([x[0] if x else 0 for x in r]); print("month-end drop",(np.maximum.accumulate(np.r_[0,e])[1:]-e).max())
