import sys; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round168 as W,quick as K,order as O
from multiprocessing import Pool
def go(a):
    kind,v,kindly,J,D_,SL,o,h,l,t,y0=a; out=[]; busy=-1
    for j,d,sl in zip(J,D_,SL):
        if j<=busy or not sl>0: continue
        p=o[j]; f=p/4100; V=v*f; c={"c":.11,"z":0,"x":.55}[y0]*f; end=np.searchsorted(t,t[j]+np.timedelta64(5,"D")); pk=-1e9; x=j; r=None; n=len(o); end=min(end,n-1)
        while x<end:                                # profit measured mid to mid less cost; stop and target move with the cost
            op=d*(o[x]-p)-c; hi=(d*((h if d>0 else l)[x]-p))-c; lo=(d*((l if d>0 else h)[x]-p))-c
            if kind=="tp":
                a1=lo<=-sl; a2=hi>=V
                if a1 and (not kindly or not a2): r=min(-sl,op) if x>j else -sl; break
                if a2: r=max(V,op) if x>j else V; break
            else:
                if op<=-sl: r=op; break
                if pk>=V and op<=pk-V: r=op; break
                if kindly: pk=max(pk,hi)
                if lo<=-sl and not(pk>=V and pk-V>-sl): r=-sl; break
                if pk>=V and lo<=pk-V: r=min(pk-V,hi); break
                pk=max(pk,hi)
            x+=1
        if r is None: r=d*(o[end]-p)-c; x=end
        out.append((t[j],5*r/f)); busy=x
    return out
if __name__=="__main__":
    W.signals=O.mk(8); m,S=K.sig(); s=S[5]; s=s[(m.t[s.j]>=np.datetime64("2017-01-01"))]; yr=pd.DatetimeIndex(m.t[s.j]).year.to_numpy(); jobs=[];tag=[]
    for kind,v in(("tr",1.),):
        for kd in(0,):
            for c in("x","c"):
                for y in range(2017,2027):
                    q=s[yr==y]; a=q.j.min(); b=min(q.j.max()+9000,m.n); jobs.append((kind,v,kd,q.j.to_numpy()-a,q.d.to_numpy(),q.sl.to_numpy(),m.o[a:b],m.h[a:b],m.l[a:b],m.t[a:b],c)); tag.append((kind,kd,c))
    with Pool(6) as p: R=p.map(go,jobs,chunksize=1)
    for k in dict.fromkeys(tag):
        z=pd.DataFrame(sum((r for r,g in zip(R,tag) if g==k),[]),columns=["t","g"]); z["y"]=z.t.dt.year; w=z[(z.t>="2026-06-28 18:00")&(z.t<"2026-11-12 09:00")]; print({"tr":"follow give back $5","tp":"take $10"}[k[0]],"kind run" if k[1] else "hard run","cost $0.11" if k[2]=="c" else "no cost","n",len(z),"win",round(100*(z.g>0).mean()),"total",round(z.g.sum()),"avg",round(z.g.mean(),2),"t",round(z.g.mean()/z.g.std()*len(z)**.5,1),z.groupby("y").g.sum().round().astype(int).to_dict(),"| tick period",len(w),round(w.g.sum()),flush=True)
        g=z.groupby(["y",z.t.dt.month]).g.agg(["sum","size"]); print(k[2],"|".join(";".join(f"{round(g['sum'][y,a])},{g['size'][y,a]}" if (y,a) in g.index else "" for a in range(1,13)) for y in range(2017,2027)))
