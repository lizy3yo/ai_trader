import sys,glob; sys.path[:0]=["tools","results/round166"]; import numpy as np,pandas as pd; from multiprocessing import Pool; import after_close as A
COST=(0,.55,.80,1.05)
if __name__=="__main__":
    S=A.table(0); C=["k"]+[f"{x}{s}" for s in A.SEC for x in "gc"]
    with Pool(6) as p: R=pd.DataFrame(sum(p.map(A.day,[(f,S) for f in sorted(glob.glob("data/ticks/gold_*.npz"))]),[]),columns=C)
    V=pd.DataFrame(A.day(("results/round165/dec31_ticks.npz",A.table(1))),columns=C); rows=[]
    def add(per,k,ex,g):
        g=np.asarray(g,float); rows.append((per,k,ex,len(g),round(g.mean(),2),round(g.mean()/g.std()*len(g)**.5,1),*[round((g-c).sum()) for c in COST],*[round(100*((g-c)>0).mean()) for c in COST[1:]]))
    for per,X,f in (("ticks",R,"three_trades"),("video",V,"three_video_days")):
        for k in A.KIND:
            for s in A.SEC: add(per,k,f"{s}s",X[X.k==k][f"g{s}"])
        L=pd.read_csv(f"results/round166/{f}.csv"); L=L[L.kind=="live"]
        for s in (30,45,60): add(per,"LIVE",f"{s}s",5*L[f"g{s}"])
    d=pd.read_csv("data/m1/gold_m1.csv",usecols=["time","open"]); ix=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S"); T,u=np.unique(ix.to_numpy().astype("datetime64[ms]").astype("int64"),return_index=True); o=d.open.to_numpy(float)[u]; y=ix.dt.year.to_numpy()[u]; H=[]
    for k in A.KIND:
        t,w=S[k]; j=np.searchsorted(T,t); ok=j<len(T)-20; j,w,t=j[ok],w[ok],t[ok]; ok=(T[j]-t<60000)&(y[j]>=2017); j,w=j[ok],w[ok]
        for mn in (1,3,5):
            e=np.maximum(np.searchsorted(T,T[j]+mn*60000),j+1); g=5*w*(o[e]-o[j]); add("2017+",k,f"{mn}min",g); H.append((k,mn,*[round((g-.55)[(y[j]>=a)&(y[j]<=b)].sum()) for a,b in ((2017,2022),(2023,2024),(2025,2026))],(pd.Series(g-.55).groupby(y[j]).sum()>0).sum()))
    pd.set_option("display.width",220,"display.max_rows",200); O=pd.DataFrame(rows,columns="period entry exit n before t $0 $.55 $.80 $1.05 win.55 win.80 win1.05".split()); O.to_csv("results/round166/exness.csv",index=False); print(O.to_string()); print(pd.DataFrame(H,columns="entry min 17-22@.55 23-24 25-26 years_up".split()).to_string())
