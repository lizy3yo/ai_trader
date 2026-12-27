"""The picked mixes with the exact exam and payout rules (round138), opposite trades skipped, weekly starts."""
import sys, pickle
from multiprocessing import Pool
import numpy as np, pandas as pd
sys.path.insert(0,"tools"); import round159 as Y
K,G0=Y.K,Y.G0
MIX={"pick 2017-22":(2,3,4,6,7,8,10),"team + First push":(0,1,2,3,4,5,7),"team + 20/50":(0,1,2,3,4,5,6),"team":(0,1,2,3,4,5),
 "gold, ETH, US100, US500, push, crossover":(0,2,3,4,7,9),"gold, US100, US500, push, crossover":(0,3,4,7,9),"gold, US100, US500, push, crossover, 20/50":(0,3,4,6,7,9),"gold, US100, US500, dip, push, crossover, 20/50, playbook":(0,3,4,5,6,7,9,10),
 "team + push, 20/50, crossover":(0,1,2,3,4,5,6,7,9),"team + 20/50, crossover":(0,1,2,3,4,5,6,9),"team + 20/50, crossover, 50 line":(0,1,2,3,4,5,6,8,9),"gold, BTC, ETH, US100, 20/50, crossover, 50 line":(0,1,2,3,6,8,9),"gold only: breakout, 20/50, crossover":(0,6,9),"all 12":(0,1,2,3,4,5,6,7,8,9,10,12)}
def load(f,slip):
    n=len(G0)+1; bal,op,lo,fl,cnt=(np.zeros((1,n)) for _ in range(5)); L,live,day=[],{},{}
    for h0,h1,sym,d,g,v,w,r in pickle.load(open(Y.OUT/"trades.pkl","rb")):
        if not f[g]: continue
        live[sym]=[y for y in live.get(sym,[]) if y[0]>h0]
        if any(y[1]!=d for y in live[sym]): continue
        live[sym].append((h1,d)); q=f[g]; r=r-(slip if r<0 else 0); w=np.minimum(w,v)
        op[0,h0:h1]+=q*v; lo[0,h0:h1]+=q*w; fl[0,h0:h1]+=np.minimum(q*w,0); cnt[0,h0:h1]+=1; bal[0,h1]+=q*r; fl[0,h1]+=min(q*r,0)
        L.append((0,h0,h1,q,v,w,r)); day.setdefault((0,h1//24),[]).append((h0,q*r))
    K.A.clear(); K.A.update(size=100,cum=np.cumsum(bal,1),op=op,lo=lo,fl=fl,cnt=cnt,L=L,j=np.array([x[1] for x in L]),x=np.array([x[2] for x in L]),k=np.zeros(len(L),int),day=day)
def job(a):
    name,f,sc,slip,mode=a; load(f,slip); rows=[]
    for d0 in range(2,3616-95,7 if mode=="exam" else 28):
        for kind in ("1 Step","2 Step"):
            if mode=="exam":
                res,t=K.exam(d0,(0,),kind,min(d0+365,3616)); rows.append((name,sc,slip,kind,d0,res,(t-d0)/30.44))
            elif d0+365<=3616:
                p,how=K.funded(d0,(0,),kind,d0+365); rows.append((name,sc,slip,kind,d0,how,sum(x[1] for x in p)/12))
    return rows
def sizes(use,ns,sc):
    m=np.zeros((1,14),np.float32); m[0,list(ns)]=1; return np.round(np.minimum(Y.scaled(use,m)[0]*sc,.01)*1e5/25)*25/1e5
if __name__=="__main__":
    mode=sys.argv[1]; use=pickle.load(open(Y.OUT/"trades.pkl","rb")); SC=(.015,.02,.025,.03) if mode=="exam" else (.0075,.01,.0125,.015)
    J=[(k,sizes(use,ns,sc),sc,sl,mode) for k,ns in MIX.items() for sc in SC for sl in (0,.05,.15)]
    with Pool(5) as p: R=[x for r in p.imap_unordered(job,J) for x in r]
    d=pd.DataFrame(R,columns=["mix","sc","slip","kind","d0","res","mo"]); d.to_pickle(Y.OUT/f"exact_{mode}.pkl")
