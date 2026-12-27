import sys, pickle; sys.path.insert(0,"results/round159"); import exact as E, pandas as pd
from multiprocessing import Pool
S={"six (exam mix)":(0,2,3,4,7,9),"seven":(0,1,2,3,6,8,9),"all nine":(0,1,2,3,4,6,7,8,9)}
if __name__=="__main__":
    use=pickle.load(open(E.Y.OUT/"trades.pkl","rb"))
    J=[(k,E.sizes(use,n,sc),sc,sl,"exam") for k,n in S.items() for sc in (.015,.02,.025) for sl in (0,.15)]+[(k,E.sizes(use,n,sc),sc,sl,"funded") for k,n in S.items() for sc in (.01,.0125) for sl in (0,.15)]
    with Pool(5) as p: R=p.map(E.job,J)
    for a,r in zip(J,R):
        d=pd.DataFrame(r,columns=["m","sc","sl","kind","d0","res","mo"]); d=d[d.kind=="1 Step"]
        for e,g in (("17-22",d[d.d0<2191]),("23-26",d[d.d0>=2191])):
            print(a[4],a[0],a[2],"worse" if a[3] else "",e,*(("2m %.0f 3m %.0f 6m %.0f fail %.0f"%(*(100*((g.res=="pass")&(g.mo<=m)).mean() for m in (2,3,6)),100*((g.res=="fail")&(g.mo<=6)).mean()),) if a[4]=="exam" else ("$%.0f lost %.0f"%(g.mo.mean(),100*(g.res=="lost").mean()),)))
