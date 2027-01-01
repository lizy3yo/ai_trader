import sys, pickle; sys.path.insert(0,"results/round159"); sys.path.insert(0,"results/round160")
import importlib.util as U; s=U.spec_from_file_location("r160","results/round160/run.py"); R=U.module_from_spec(s); s.loader.exec_module(R)
import numpy as np, pandas as pd
from multiprocessing import Pool
E,K=R.E,R.K
K.KIND.update({"FTMO":((.10,.05),.05,.10),"SWG3":((.10,.06),.03,.10),"T5":((.08,.05),.05,.10),"FN":((.08,.05),.05,.10)})
#      kind size first next good minimum$ fee
ACC={"FTMO $10K":("FTMO",10,14,14,0,20,105),"FTMO $25K":("FTMO",25,14,14,0,20,293),"FTMO $10K, 3% day version":("SWG3",10,14,14,0,20,105),"The5ers $10K":("T5",10,14,14,3,20,78),"The5ers $25K":("T5",25,14,14,3,20,195),"FundedNext $15K":("FN",15,21,14,0,20,120),"FundedNext $6K":("FN",6,21,14,0,20,60)}
def paid(d0,a,end):
    kind,size,first,nxt,good,mini,fee=ACC[a]; _,dl,ml=K.KIND[kind]; out=[]
    if d0>=end: return out,"alive"
    fall,mn,cl,f,flat,n=K.cut(d0,end-d0,(0,)); taken=acct=0.; last=None; g=0; S=size*1000
    for d in range(n):
        if fall[d]>=dl or mn[d]-taken<=-ml: return out,"lost"
        acct+=cl[d]; g+=cl[d]>=.005-1e-7
        if last is None:
            if cl[d]: last=d-1+(first-nxt)
            continue
        if d-last>=nxt and g>=good and flat[d] and K.WEEKDAY[d0+d] and acct*S*.8>=mini:
            out.append((d0+d,acct*S*.8)); taken+=acct; acct=0.; last=d; g=0
    return out,"alive"
def job(z):
    a,sc,slip,fss=z; kind,size,*_,fee=ACC[a]; use=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); E.load(R.lots(use,R.MIX["six"],sc,size),slip); K.A["size"]=size
    ds=list(range(2,3616-365,14)); ex={d:K.exam(d,(0,),kind,min(d+731,3616)) for d in ds}; rows=[]
    for fs in fss:
        E.load(R.lots(use,R.MIX["nine"],fs,size),slip); K.A["size"]=size
        for d in ds:
            r,t=ex[d]; pay,how=paid(t,a,min(d+731,3616)) if r=="pass" else ([],"-")
            k=[sum(x for q,x in pay if q<=d+m*30.44)-(0 if any(q<=d+m*30.44 for q,_ in pay) else fee) if d+m*30.44<=3617 else np.nan for m in (6,12,24)]
            rows.append((a,sc,fs,slip,d,r,(t-d)/30.44,how,*k,(pay[0][0]-d)/30.44 if pay else np.nan))
    return rows
C="acc sc fs slip d0 res mo how k6 k12 k24 first".split()
if __name__=="__main__":
    with Pool(6) as p:
        d=pd.DataFrame([x for r in p.imap_unordered(job,[(a,s,0,(.0075,.01,.0125,.0175)) for a in ACC for s in (.02,.025,.03)]) for x in r],columns=C); J=[]
        for a,g in d[d.d0<2191].groupby("acc"):
            t=g.groupby(["sc","fs"]).k12.mean().idxmax(); J+=[(a,t[0],s,(t[1],)) for s in (.05,.15)]
        d=pd.concat([d,pd.DataFrame([x for r in p.imap_unordered(job,J) for x in r],columns=C)])
    d.to_pickle("results/round161/r.pkl")
    for a in ACC:
        g=d[d.acc==a]; s=[j for j in J if j[0]==a][0]; g=g[(g.sc==s[1])&(g.fs==s[3][0])]; print("\n##",a,"exam",s[1],"after",s[3][0])
        for n,q in (("17-22",g[(g.slip==0)&(g.d0<2191)]),("23-",g[(g.slip==0)&(g.d0>=2191)]),("23- .05",g[(g.slip==.05)&(g.d0>=2191)]),("23- .15",g[(g.slip==.15)&(g.d0>=2191)])):
            p=q.res=="pass"; print(f"  {n:8} 3m {100*(p&(q.mo<=3)).mean():.0f} 6m {100*(p&(q.mo<=6)).mean():.0f} 12m {100*(p&(q.mo<=12)).mean():.0f} fail {100*(q.res=='fail').mean():.0f} mid {q.mo[p].median():.1f} first pay {q['first'].median():.1f} lost after {100*(q.how[p]=='lost').mean():.0f} | kept 6m {q.k6.mean():.0f} 12m {q.k12.mean():.0f} mid {q.k12.median():.0f} 24m {q.k24.mean():.0f} | none at 12m {100*(q.k12<0).mean():.0f}%")
