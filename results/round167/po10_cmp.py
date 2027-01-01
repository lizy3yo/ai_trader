"""PO10 Bitcoin, trade by trade: 1-minute model against real ticks with the stop (3 ATR) watched tick by tick."""
import sys,glob; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round163 as Q
m=Q.M("BTCUSD"); d=pd.read_pickle("results/round167/btc_po10.pkl")
Z=[np.load(f) for f in sorted(glob.glob("data/ticks/btcusd_*.npz"))]; t,B,A=(np.concatenate([z[k] for z in Z]) for k in("time_msc","bid","ask")); q=np.argsort(t,kind="stable"); t,B,A=t[q],B[q],A[q]; w=pd.to_datetime(t,unit='ms'); t=(w.tz_localize('Europe/Athens',ambiguous='NaT',nonexistent='NaT').tz_convert('America/New_York').tz_localize(None)); ok=~t.isna(); t=t[ok].as_unit('ms').asi8; B,A=B[ok],A[ok]
x=d[(d.tin*60000>=t[0])&(d.tout*60000<=t[-1])]; out=[]
for r in x.itertuples():
    mj=int(np.searchsorted(m.t,r.tin)); mx=int(np.searchsorted(m.t,r.tout)); j=np.searchsorted(t,r.tin*60000+1000); p=A[j] if r.d>0 else B[j]; D=m.sp[mj]/r.cost
    s=p-r.d*D; same=np.searchsorted(t,r.tout*60000); nxt=np.searchsorted(t,(r.tout+1)*60000); w=(B[j:nxt+1] if r.d>0 else A[j:nxt+1]); hit=np.flatnonzero(r.d*(w-s)<=0); k=j+hit[0] if len(hit) else None
    f=lambda k:r.d*((B[min(k,len(t)-1)] if r.d>0 else A[min(k,len(t)-1)])-p)
    out.append((r.t,r.d,round(m.o[mj]-B[j],1),round(D),round(r.R*D),None if k is None else round(f(k)),round(f(same)),round(f(nxt)),pd.Timestamp(t[j],unit="ms").strftime("%H:%M:%S"),pd.Timestamp(r.tout*60,unit="s").strftime("%H:%M"),round(m.c[mx]-B[max(same-1,0)],1) if hasattr(m,"c") else None))
o=pd.DataFrame(out,columns="t d open_minus_bid stop$ model$ tick_stop$ tick_exit_start$ tick_exit_end$ in out chk".split()); pd.set_option("display.width",200); print(o.to_string()); b=o["tick_stop$"].fillna(o["tick_exit_end$"]); b0=o["tick_stop$"].fillna(o["tick_exit_start$"]); print("model",o["model$"].sum(),"ticks",b.sum(),b0.sum(),"in R: model",round((o["model$"]/o["stop$"]).sum(),1),"ticks",round((b/o["stop$"]).sum(),1),round((b0/o["stop$"]).sum(),1))
