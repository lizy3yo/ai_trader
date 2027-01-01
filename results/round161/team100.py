import importlib.util as U,json,pickle,sys,numpy as np,pandas as pd
from multiprocessing import Pool
s=U.spec_from_file_location("r161","results/round161/run.py"); M=U.module_from_spec(s); s.loader.exec_module(M)
E,K,R=M.E,M.K,M.R; G0=E.G0; END=3616
M.ACC["T5 100"]=("T5",100,14,14,3,20,455); M.ACC["FTMO 100"]=("FTMO",100,14,14,0,20,515)
def size(q):
    f=np.zeros(14)
    for n in range(6):
        u=R.risk[n][0]; f[n]=np.floor(q/u+1e-9)*u/1e5
    return f
def go(z):
    q,slip,a=z; kind,sz,*_,fee=M.ACC[a]; use=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); f=size(q); E.load(f,slip); K.A["size"]=100
    out=dict(q=q,slip=slip,a=a,risk=[round(x*1e5) for x in f[:6]])
    di=lambda y,m=1:max(2,(pd.Timestamp(y,m,1)-G0[0]).days)
    # raw account profit by month, trades by close
    mt={}
    for (_,h0,h1,qq,v,w,r) in K.A["L"]:
        if h1>=len(G0): continue
        t=G0[h1]; c=mt.setdefault((t.year,t.month),[0,0]); c[0]+=qq*r*1e5; c[1]+=1
    out["raw"]={f"{y}-{m}":[round(c[0]),c[1]] for (y,m),c in sorted(mt.items())}
    # Jan-1 buys
    J={}
    for y in range(2017,2027):
        r,t=K.exam(di(y),(0,),kind,min(di(y)+730,END)); e=min(di(y+1),END); m=[0]*12
        pay,how=M.paid(t,a,e) if r=="pass" and t<e else ([],"-")
        for d,x in pay: m[G0[d*24].month-1]+=x
        J[y]=[[round(x) for x in m],round(sum(m)-(0 if pay else fee)),r,str(G0[min(t*24,len(G0)-1)].date()),how]
    out["jan"]=J
    # one account kept going, rebuy when lost
    d=2; mm={}; ev=[]; cost=0
    while d<END-1:
        r,t=K.exam(d,(0,),kind,END); ev.append(("buy",str(G0[d*24].date()))); ev.append((r,str(G0[min(t*24,len(G0)-1)].date()))); cost+=fee
        if r=="fail": d=t+1; continue
        if r!="pass": break
        pay,how=M.paid(t,a,END)
        for i,(p,x) in enumerate(pay):
            g=G0[p*24]; mm[f"{g.year}-{g.month}"]=mm.get(f"{g.year}-{g.month}",0)+x
        if pay: cost-=fee
        ev.append((how,str(G0[pay[-1][0]*24].date()) if pay else ""))
        if how!="lost": break
        # find lost day
        fall,mn,cl,ff,flat,n=K.cut(t,END-t,(0,)); taken=0;pp=dict(pay);L=END
        for k in range(n):
            if fall[k]>=.05 or mn[k]-taken<=-.10: L=t+k;break
            if t+k in pp: taken+=pp[t+k]/.8/1e5
        ev.append(("lost day",str(G0[L*24].date()))); d=L+1
    out["run"]={k:round(v) for k,v in mm.items()}; out["ev"]=ev; out["cost"]=cost
    S=[]
    for d in range(2,END-365,7):
        r,t=K.exam(d,(0,),kind,min(d+731,END)); pay,how=M.paid(t,a,min(d+365,END)) if r=="pass" and t<d+365 else ([],"-")
        S.append((d,r,(t-d)/30.44,sum(x for _,x in pay)-(0 if pay else fee),how))
    s=pd.DataFrame(S,columns="d r mo k how".split()); g=s[s.d>=2191]; p=g.r=="pass"
    out["st"]=f"23-: 3m {100*(p&(g.mo<=3)).mean():.0f} 6m {100*(p&(g.mo<=6)).mean():.0f} 12m {100*(p&(g.mo<=12)).mean():.0f} fail {100*(g.r=='fail').mean():.0f} mid {g.mo[p].median():.1f} lost {100*(g.how=='lost').mean():.0f} kept12 {g.k.mean():.0f} mid {g.k.median():.0f} none {100*(g.k<0).mean():.0f} | 17-22 kept {s[s.d<2191].k.mean():.0f} fail {100*(s[s.d<2191].r=='fail').mean():.0f} n{len(g)}"
    return out
if __name__=="__main__":
    with Pool(6) as p: O=p.map(go,[(300,0,"T5 100"),(300,.15,"T5 100"),(400,0,"T5 100"),(500,0,"T5 100"),(500,.15,"T5 100"),(300,0,"FTMO 100")],chunksize=1)
    json.dump(O,open(sys.argv[1]+"/team100.json","w"))
    for o in O:
        print("\n###",o["q"],o["slip"],o["a"],o["risk"]); print(o["st"]); T=sum(o["run"].values()); print("run",T,"cost",o["cost"],o["ev"])
        for y,v in o["jan"].items(): print(y,v)
        print("jan avg",np.mean([v[1] for v in o["jan"].values()]))
        yr={}; 
        for k,v in o["run"].items(): yr[k[:4]]=yr.get(k[:4],0)+v
        print("run yr",yr,"paid months",len(o["run"]),"best",max(o["run"].items(),key=lambda x:x[1],default=None),"last12",sum(v for k,v in o["run"].items() if k in [f"{2025}-12"]+[f"2026-{m}" for m in range(1,12)]))
        ry={}
        for k,v in o["raw"].items(): ry[k[:4]]=ry.get(k[:4],0)+v[0]
        print("raw",sum(ry.values()),ry)
