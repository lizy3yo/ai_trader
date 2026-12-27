"""Buy one 1 Step $100K: exam with the six at the 2% size, then the seven at 1%. Dollars paid to the user by month 6 / 12 / 18 / 24 from buying, fee $287 taken off, no second account."""
import sys, pickle; sys.path.insert(0,"results/round159"); import exact as E, numpy as np
from multiprocessing import Pool
SIX,SEV=(0,2,3,4,7,9),(0,1,2,3,6,8,9)
def go(a):
    f6,f7,sl=a; K=E.K; E.load(f6,sl); ds=list(range(2,3616-365,7)); ex={d:K.exam(d,(0,),"1 Step",min(d+731,3616)) for d in ds}
    E.load(f7,sl); out=[]
    for d in ds:
        res,t=ex[d]; pay=[]; how="-"
        if res=="pass" and t<3616: pay,how=K.funded(t,(0,),"1 Step",min(d+731,3616))
        out.append((d,res,(t-d)/30.44,how,[sum(x for q,x in pay if q<=d+m*30.44) if d+m*30.44<=3617 else np.nan for m in (6,12,18,24)],(pay[0][0]-d)/30.44 if pay else np.nan))
    return out
if __name__=="__main__":
    use=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); f6,f7=E.sizes(use,SIX,.02),E.sizes(use,SEV,.01)
    print("exam sizes",{E.Y.NAMES[i]:round(v*1e5) for i,v in enumerate(f6) if v})
    with Pool(3) as p: R=p.map(go,[(f6,f7,s) for s in (0,.05,.15)])
    for s,r in zip((0,.05,.15),R):
        for e,q in (("17-22",[x for x in r if x[0]<2191]),("23-25",[x for x in r if x[0]>=2191])):
            m=np.array([x[4] for x in q],float)-287; ps=[x for x in q if x[1]=="pass"]
            print(f"losers {s}R worse, starts {e}, n {len(q)}: passed {100*len(ps)/len(q):.0f}% failed {100*np.mean([x[1]=='fail' for x in q]):.0f}%, middle months to pass {np.median([x[2] for x in ps]):.1f}, first payout {np.nanmedian([x[5] for x in q]):.1f}, funded lost {100*np.mean([x[3]=='lost' for x in ps]):.0f}%")
            for j,k in enumerate((6,12,18,24)):
                z=m[:,j][~np.isnan(m[:,j])]
                if len(z): print(f"   by month {k}: average {z.mean():,.0f} middle {np.median(z):,.0f} low 10% {np.quantile(z,.1):,.0f} high 10% {np.quantile(z,.9):,.0f} still down {100*(z<0).mean():.0f}% (n {len(z)})")
