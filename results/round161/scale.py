"""Growing on FTMO 2-Step Swing (5% a day): one $10K at $40, payouts buy $100K accounts at $300, up to four; the $10K stops when the fourth is bought ($400K cap)."""
import sys,json,importlib.util as U,numpy as np,pandas as pd,pickle
from multiprocessing import Pool
s=U.spec_from_file_location("g100","results/round161/gft100.py"); G=U.module_from_spec(s); s.loader.exec_module(G)
E,K,R,M,G0,END=G.E,G.K,G.R,G.M,G.G0,G.END
FEE={10:105,100:515}; RISK={10:.4,100:.3}
for z in FEE: M.ACC[f"5 {z}"]=("FTMO",z,14,14,0,20,FEE[z])
def lives(a):
    """every start day: list of (day, cash), last day"""
    sz,slip,part=a; want=RISK[sz]*sz*10; f=np.zeros(14)
    for n in range(6): u=R.risk[n][0]; k=np.floor(want/u+1e-9); k=1 if k==0 and u<=1.5*want else k; f[n]=k*u/(sz*1000)
    E.load(f,slip); K.A["size"]=sz; out={}
    for d in range(2+part,END-1,3):
        r,t=K.exam(d,(0,),"FTMO",END)
        if r!="pass" or t>=END: out[d]=([],t if r=="fail" else END,t); continue
        p,how=M.paid(t,f"5 {sz}",END); l=END
        if how=="lost":
            fall,mn,cl,ff,fl,n=K.cut(t,END-t,(0,)); pp=dict(p); tk=0.
            for i in range(n):
                if fall[i]>=.05 or mn[i]-tk<=-.10: l=t+i; break
                if t+i in pp: tk+=pp[t+i]/.8/(sz*1000)
        out[d]=([(q,x+(FEE[sz] if i==0 else 0)) for i,(q,x) in enumerate(p)],l,t)
    return sz,slip,out
def grow(L10,L100,d0,end):
    """cash by day; own = money from the user's pocket"""
    own=105; pot=0.; cash={d0:-105}; acc=[(10,L10[d0])]; log=[(d0,"buy 10K")]; first=None; full=None
    pay={}                                                           # day -> payouts of live accounts
    for d in range(d0+1,end):
        for sz,(p,l,t) in acc:
            for q,x in p:
                if q==d: pot+=x; cash[d]=cash.get(d,0)+x
        gone=[a for a in acc if a[1][1]<=d and a[1][1]<END]
        for a in gone: acc.remove(a); log.append((d,f"lost {a[0]}K"))
        n=sum(a[0]==100 for a in acc)
        if d in L100 and pot>=515 and n<4:
            pot-=515; cash[d]=cash.get(d,0)-515; acc.append((100,L100[d])); log.append((d,"buy 100K")); first=first or d; n+=1
            if n==4:
                full=full or d; acc=[a for a in acc if a[0]==100]
        if not acc and d in L10:
            if pot>=105: pot-=105
            else: own+=105-pot; pot=0.
            cash[d]=cash.get(d,0)-105; acc.append((10,L10[d])); log.append((d,"buy 10K"))
    return cash,own,first,full,log
if __name__=="__main__":
    with Pool(6) as p: got=p.map(lives,[(z,sl,k) for z in FEE for sl in (0,.15) for k in range(3)],chunksize=1)
    LV={}
    for z,sl,o in got: LV.setdefault((z,sl),{}).update(o)
    J={}; ym=lambda d:f"{G0[d*24].year}-{G0[d*24].month}"
    for sl in (0,.15):
        A,B=LV[10,sl],LV[100,sl]; cash,own,first,full,log=grow(A,B,2,END); m={}
        for d,x in cash.items(): m[ym(d)]=m.get(ym(d),0)+x
        J[str(sl)]={k:round(v) for k,v in m.items()}; y={}
        for k,v in m.items(): y[k[:4]]=y.get(k[:4],0)+v
        print("\nslip",sl,"from Jan 2017 total",round(sum(m.values())),"own",own,{k:round(v) for k,v in y.items()}); print([(str(G0[d*24].date()),w) for d,w in log][:40])
        for lab,lo in (("all starts",2),("starts 2020 on",1096)):
            for ny in (1,2,3,4,5):
                R0=[]
                for d0 in range(lo,END-365*ny,14):
                    c,own,fi,fu,_=grow(A,B,d0,d0+365*ny); R0.append((sum(x for q,x in c.items() if q>=d0+365*(ny-1)),sum(c.values()),own,fi is not None,fu is not None,((fi or np.nan)-d0)/30.44,((fu or np.nan)-d0)/30.44))
                a=np.array(R0,float); print(f"  {lab}, year {ny}: n {len(a)} that year avg {a[:,0].mean():.0f} mid {np.median(a[:,0]):.0f} low10 {np.percentile(a[:,0],10):.0f} | total so far {a[:,1].mean():.0f} | own {a[:,2].mean():.0f} | has a 100K {100*a[:,3].mean():.0f}% (mid {np.nanmedian(a[:,5]):.1f} mo) | reached 400K {100*a[:,4].mean():.0f}% (mid {np.nanmedian(a[:,6]) if a[:,4].any() else 0:.1f}) | down in total {100*(a[:,1]<0).mean():.0f}%")
    json.dump(J,open("results/round161/scale.json","w")); ms=[f"{y}-{m}" for y in range(2017,2027) for m in range(1,13)]
    for sl in J: print(sl,"|".join(" ".join("n" if (y,m)==(2026,12) else str(J[sl].get(f"{y}-{m}",0)) for m in range(1,13)) for y in range(2017,2027)))
