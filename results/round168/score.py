import glob,numpy as np,pandas as pd
EX=("1R","1.5R","2R","3R","5R","TOP","BACK"); rows=[]
def pick(q,e):
    b=-1;k=[]
    for n,(j,x) in enumerate(zip(q.j.to_numpy(),q["x"+e].to_numpy())):
        if j>b: k.append(n); b=x
    return q.iloc[k]
if __name__=="__main__":
    for f in sorted(glob.glob("results/round168/*[5hm].pkl")):
        if f.endswith("_h.pkl"): continue
        T=pd.read_pickle(f).sort_values("j"); 
        for tr in (0,1):
            for e in EX:
                q=pick(T[T.trend] if tr else T,e); r=q[e].to_numpy(float); y=pd.to_datetime(q.t).dt.year.to_numpy(); c=np.cumsum(r); z=q["z"+e].to_numpy(float)
                p=[r[(y>=a)&(y<=b)].sum() for a,b in ((2017,2022),(2023,2024),(2025,2026))]
                rows.append((q.sym.iloc[0],q.tf.iloc[0],"4h200" if tr else "none",e,len(r),100*(r>0).mean(),r.mean(),r.mean()/r.std(ddof=1)*len(r)**.5,r.sum(),*p,(np.maximum.accumulate(np.r_[0,c])-np.r_[0,c]).max(),z.mean(),z.mean()/z.std(ddof=1)*len(r)**.5))
    S=pd.DataFrame(rows,columns="sym tf trend exit n win avgR t totR p17 p23 p25 dropR zeroR zeroT".split()); S.to_csv("results/round168/scores.csv",index=False); pd.set_option("display.width",220)
    print(len(S),"versions; make money",(S.totR>0).sum(),"| without costs",(S.zeroR>0).sum(),"| all 3 periods up, n>=100",((S[["p17","p23","p25"]].min(axis=1)>0)&(S.n>=100)).sum(),"| zero-cost t>3.2",(S.zeroT>3.2).sum())
    print(S.groupby("tf").agg(n=("n","median"),up=("totR",lambda v:(v>0).sum()),of=("n","size"),avgR=("avgR","median"),zeroR=("zeroR","median"),win=("win","median")).round(3))
    print("\nVIDEO: EURUSD 5m, no trend\n",S[(S.sym=="EURUSD")&(S.tf=="5m")&(S.trend=="none")].round(3).to_string()); print("\nGOLD 5m\n",S[(S.sym=="GOLD")&(S.tf=="5m")].round(3).to_string())
    print("\nbest by t\n",S.sort_values("t",ascending=False).head(18).round(3).to_string())
