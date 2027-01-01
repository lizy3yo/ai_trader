import sys,pickle; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round164 as Q,itertools as I
G=pickle.load(open("results/round164/trades.pkl","rb")); D=30; rows=[]
def st(p):
    y=pd.DatetimeIndex(p.t).year; R=p.R.to_numpy(); per=[R[y<=2022].sum(),R[(y>2022)&(y<=2024)].sum(),R[y>2024].sum()]; eq=np.r_[0,R.cumsum()]
    return R.sum(),(np.maximum.accumulate(eq)-eq).max(),R.mean()/R.std()*len(R)**.5,per,(R>0).mean()
for e,fr,tr,go,r in I.product("AB",(0,1),("200","none","200+20/50"),(0,1),Q.EX):
    k=0 if tr=="none" else 1; p=Q.pick(G[1.,k,0],e,fr,tr,go,r); s=st(p); w=Q.pick(G[1.5,k,0],e,fr,tr,go,r).R.sum(); z=Q.pick(G[0.,k,0],e,fr,tr,go,r).R
    rows.append((e,"fresh" if fr else "all",tr,"gold" if go else "all",r,len(p),round(100*s[4]),round(D*s[0]),round(D*s[0]/len(p),2),round(D*s[1]),round(s[2],2),*[round(D*x) for x in s[3]],round(D*w),round(D*z.sum()),round(D*z.mean(),2)))
T=pd.DataFrame(rows,columns="entry kind trend hours exit n win% total avg drop t p17-22 p23-24 p25-26 sp1.5 nocost nocost_avg".split()); T.to_csv("results/round164/results.csv",index=False)
pd.set_option("display.width",250,"display.max_rows",300)
print("MAIN"); print(T[(T.kind=="all")&(T.trend=="200")&(T.hours=="all")].to_string())
print("make money",(T.total>0).sum(),"of",len(T),"| all periods",((T["p17-22"]>0)&(T["p23-24"]>0)&(T["p25-26"]>0)).sum(),"| nocost up",(T.nocost>0).sum())
print("BEST"); print(T.sort_values("t",ascending=False).head(14).to_string())
g=G[1.,1,0]; print("stop $ median by entry",g.groupby("e").dist.median().to_dict(),"first trade",g.t.min(),"last",g.t.max())
