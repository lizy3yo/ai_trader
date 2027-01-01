"""Score the round 3 scalp trades (rows for score.py). Entries 17:00-19:00 New York are left out: the spread is never today's normal one then."""
import sys,pickle,glob; from pathlib import Path; from multiprocessing import Pool
import numpy as np,pandas as pd
V=sys.argv[1]; W=Path(r"C:\Users\User\AppData\Local\Temp\claude\s\319411414652\scratchpad\r167")/V/"results/scalp3"; GATE={"none":9e9,"g10":.1,"g05":.05}
def one(f):
    s=Path(f).stem.split("_")[1].upper(); out=[]
    for r in pickle.load(open(f,"rb")):
        t=r["date"].astype("datetime64[m]"); mi=(t-t.astype("datetime64[D]")).astype(int); ok=((mi<1020)|(mi>=1140))&(t>=np.datetime64("2017-01-01")); p=np.searchsorted([np.datetime64("2023-01-01"),np.datetime64("2025-01-01")],t,"right"); R=r["R"].astype(float)
        for g,q in GATE.items():
            for side in ("both","long","short"):
                if r["key"][0]=="hour_hold" and side!="both": continue
                m=ok&(r["ratio"]<=q); m=m if side=="both" else m&((r["dir"]>0) if side=="long" else (r["dir"]<0)); x=R[m]
                if len(x)<30: continue
                out.append(("3 scalp search"," ".join(map(str,r["key"]))+f" {g} {side}",s,len(x),100*(x>0).mean(),x.mean(),x.sum(),*[x[p[m]==i].sum() for i in range(3)],x.mean()/max(x.std(),1e-9)*len(x)**.5))
    return out
if __name__=="__main__":
    with Pool(2) as p: O=sum(p.map(one,sorted(glob.glob(str(W/"trades_*.pkl"))),chunksize=1),[])
    D=pd.DataFrame(O,columns="round ver sym n win avg tot p1 p2 p3 t".split()); D.to_pickle(W/"all_scored.pkl"); print(len(D),D.sym.value_counts().to_dict())
