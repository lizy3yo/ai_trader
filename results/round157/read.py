import sys, numpy as np, pandas as pd
P={"17-22":(0,2022),"23-24":(2023,2024),"25-26":(2025,2027)}
ST,TG=("S1","S2","S3"),(1,2,3,5,99)
def cells(T):
    for (s,tf,p,k),g in T.groupby(["start","tf","p","kind"]):
        for w in (0,1):
            q=g[g.with4h] if w else g
            if len(q)<100: continue
            for c in ST:
                if k=="LATE" and c=="S3": continue
                for t in TG:
                    r=q[f"{c} {t}"].to_numpy(); y=q.y.to_numpy()
                    a=r[y<=2022]
                    if len(a)<60: continue
                    o=dict(start=s,tf=tf,p=p,kind=k,f4h=w,stop=c,tg=t,n=len(r),win=(r>0).mean(),t17=a.mean()/a.std()*len(a)**.5,tall=r.mean()/r.std()*len(r)**.5)
                    for n,(x,z) in P.items(): o[n]=750*r[(y>=x)&(y<=z)].sum()
                    e=750*r.cumsum(); o["tot"]=e[-1]; o["dd"]=(np.maximum.accumulate(np.r_[0,e])[1:]-e).max()
                    o["yrs"]=sum(v>0 for v in q.assign(r=r).groupby("y").r.sum()); yield o
if __name__=="__main__":
    pd.set_option("display.width",220,"display.max_columns",30)
    for s in sys.argv[1:]:
        C=pd.DataFrame(cells(pd.read_pickle(f"results/round157/{s}.pkl")))
        C.to_pickle(f"results/round157/cells_{s}.pkl")
        A=C[(C["17-22"]>0)&(C["23-24"]>0)&(C["25-26"]>0)]
        print(f"\n=== {s}: {len(C)} versions, {100*(C.tot>0).mean():.0f}% make money, {len(A)} up in all 3 periods, {(A.tall>=3).sum()} with t>=3")
        print(C.groupby("kind").tot.agg(["size","median","max",lambda x:(x>0).mean()]).round(2).to_string())
        f=lambda q:q.round({"win":2,"t17":1,"tall":1,"17-22":0,"23-24":0,"25-26":0,"tot":0,"dd":0}).to_string(index=False)
        print("PICK on 17-22, per kind"); print(f(C.sort_values("t17",ascending=False).groupby("kind").head(1)))
        print("best overall t"); print(f(C.sort_values("tall",ascending=False).head(6)))
