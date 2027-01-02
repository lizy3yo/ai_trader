import sys,json; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round162 as Z,round168 as W,quick as K,green_hold as G
W.signals=G.green; m,S=K.sig(); s=S[5]; b=m.bars(5,1,(8,13)); e=b["end"]; ix=np.searchsorted(e,s.j.to_numpy()); s["edge"]=np.where(s.d>0,b["L"][ix],b["H"][ix])
loc=lambda j:pd.DatetimeIndex(m.t[np.minimum(j,m.n-1)]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT")
ms=lambda z:z.tz_convert("Europe/Athens").tz_localize(None).to_numpy().astype("datetime64[ms]").astype("int64")
T=np.load(K.TMP/"T.npy"); P={k:(np.load(K.TMP/f"B{n}.npy",mmap_mode="r"),np.load(K.TMP/f"A{n}.npy",mmap_mode="r")) for k,n in(("xm",0),("cheap",1))}
me=loc(e).tz_convert("Asia/Manila"); B,A=P["xm"]; f=lambda h:pd.Timestamp("2026-10-15 "+h,tz="Asia/Manila")
L=[Z.ema(b["C"],k) for k in(8,13,21)]; w=np.where((me>=f("15:00"))&(me<=f("16:20")))[0]; print(json.dumps([[me[i].strftime("%H:%M")]+[round(float(b[c][i]),2) for c in "OHLC"]+[round(float(x[i]),2) for x in L] for i in w]))
print("green signals",[(str(x)[11:16],d) for x,d in zip(loc(s.j).tz_convert("Asia/Manila"),s.d) if f("15:00")<=x<=f("16:00")])
for h in("15:15","15:25","15:30"):
    i=int(np.where(me==f(h))[0][0]); t=ms(me[[i]])[0]; a=np.searchsorted(T,t); z=np.searchsorted(T,t+2100000); px=float(A[a]); sl=px-float(b["L"][i]); g=5*(np.asarray(B[a+1:z])-px); x=np.flatnonzero(g<=-5*sl); k=x[0] if len(x) else len(g)-1; q=int(np.argmax(g[:k+1]))
    print(h,"buy",round(px,2),"stop",round(float(b["L"][i]),2),"stopped after min" if len(x) else "never stopped",round((T[a+1+k]-t)/6e4,1),"$",round(float(g[k]),2),"best before",round(float(g[:k+1].max()),2),"at min",round((T[a+1+q]-t)/6e4,1),"first +5/+10/+15/+20 min",[round((T[a+1+y[0]]-t)/6e4,1) if len(y:=np.flatnonzero(g[:k+1]>=v)) else None for v in(5,10,15,20)],"35min $",round(float(g[-1]),2),"low dip $",round(float(g.min()),2))
t=ms(loc(s.j)); w=(t>=T[0])&(t<T[-1]-3e6); q,t=s[w],t[w]; I=np.searchsorted(T,t); k=T[I]-t<60000; q,t,I=q[k],t[k],I[k]; mon=pd.DatetimeIndex(t.astype("datetime64[ms]")).tz_localize("Europe/Athens",ambiguous=True).tz_convert("Asia/Manila").strftime("%m"); out={}
for c,(B,A) in P.items():
    for lab in("t5","t10","f5"):
        busy=-1;r=[]
        for i,d,ed,t0,mo in zip(I,q.d,q.edge,t,mon):
            if i<=busy: continue
            z=np.searchsorted(T,t0+2100000); px=float(A[i] if d>0 else B[i]); g=5*d*(np.asarray((B if d>0 else A)[i+1:z+1])-px)
            if not len(g): continue
            h=g<=-5*max(d*(px-ed),.3); pk=np.maximum.accumulate(g); u=(pk>=5)&(g<=pk-5) if lab=="f5" else g>=int(lab[1:]); x=np.flatnonzero(h|u); y=x[0] if len(x) else len(g)-1; r.append((mo,int(lab[1:]) if len(x) and not h[y] and lab!="f5" else float(g[y]))); busy=i+1+y
        D=pd.DataFrame(r,columns=["m","g"]); out[c+lab]={k:[len(v),round(v.g.sum()),int((v.g>0).sum())] for k,v in D.groupby("m")}; out[c+lab]["all"]=[len(D),round(D.g.sum()),int((D.g>0).sum()),round(D.g[D.g>0].mean(),1),round(D.g[D.g<=0].mean(),1)]
print(json.dumps(out))
