"""Real gold 5m examples of the 8/13/21 first cross for the drawing (no test result)."""
import numpy as np,pandas as pd,json
d=pd.read_csv("data/gold_m5.csv"); d["time"]=pd.to_datetime(d.time); d=d.sort_values("time").reset_index(drop=True)
c=d.close; e={n:c.ewm(span=n,adjust=False).mean() for n in (8,13,21)}
tr=pd.concat([d.high-d.low,(d.high-c.shift()).abs(),(d.low-c.shift()).abs()],axis=1).max(axis=1); atr=tr.ewm(alpha=1/14,adjust=False).mean()
h=d.set_index("time").close.resample("4h").last().dropna(); h=pd.DataFrame({"c":h,"e":h.ewm(span=200,adjust=False).mean()}); h.index=h.index+pd.Timedelta("4h")
m=pd.merge_asof(d[["time"]].assign(t=d.time+pd.Timedelta("5min")),h.reset_index().rename(columns={"time":"tt"}),left_on="t",right_on="tt")
up=(m.c>m.e).to_numpy(); a,b,g=(e[n].to_numpy() for n in (8,13,21)); C,O,H,L=(d[k].to_numpy() for k in("close","open","high","low")); A=atr.to_numpy()
out={"buy":[],"sell":[],"bad":[]}
for i in range(max(3000,len(d)-26000),len(d)-60):
    for s in (1,-1):
        if up[i]!=(s==1): continue
        if not(s*(a[i]-b[i])>0 and s*(a[i-1]-b[i-1])<=0): continue
        full=next((j for j in range(i,i+15) if s*(a[j]-b[j])>0 and s*(b[j]-g[j])>0),None)
        if full is None: continue
        was=all(s*(a[j]-b[j])<0 and s*(b[j]-g[j])<0 for j in range(i-6,i-1))
        stop=(L[i]-A[i]) if s==1 else (H[i]+A[i]); R=s*(C[i]-stop); tp=C[i]+s*2*R; res=None
        for j in range(i+1,i+45):
            if (L[j]<=stop if s==1 else H[j]>=stop): res=("loss",j);break
            if (H[j]>=tp if s==1 else L[j]<=tp): res=("win",j);break
        if not res or not was: continue
        gap=(d.time[res[1]]-d.time[i-14]).total_seconds()/300>res[1]-i+14+1
        if gap: continue
        rec=(str(d.time[i]),i,s,full-i,res[0],res[1]-i)
        if res[0]=="win" and 2<=full-i<=6 and 10<=res[1]-i<=26: out["buy" if s==1 else "sell"].append(rec)
        if res[0]=="loss" and 2<=full-i<=8 and 3<=res[1]-i<=14: out["bad"].append(rec)
for k in out: print(k,len(out[k]),out[k][-6:])
print("---")
import sys
PICK=list(zip(("Buy","Sell","Fake cross"),sys.argv[1:4]))
P={}
for k,when in PICK:
    r=[r for v in out.values() for r in v if r[0]==when][0]; i,s,f=r[1],r[2],r[3]; E=[]; last=0
    for q in (i,i+f):
        st=(L[q]-A[q]) if s==1 else (H[q]+A[q]); R=s*(C[q]-st); tp=C[q]+s*2*R; w,x="open",q+44
        for j in range(q+1,q+45):
            if (L[j]<=st if s==1 else H[j]>=st): w,x="loss",j;break
            if (H[j]>=tp if s==1 else L[j]<=tp): w,x="win",j;break
        E.append([q-i+12,round(float(C[q]),2),round(float(st),2),round(float(tp),2),w,x-i+12]); last=max(last,x)
    lo,hi=i-12,last+4; x8=next(j for j in range(i,i+f+1) if s*(a[j]-g[j])>0)
    P[k]=dict(s=s,m=[12,x8-i+12,f+12],e=E,h4=[round(float(m.c[i]),2),round(float(m.e[i]),2)],t=[(d.time[j]-pd.Timedelta("6h55min")).tz_localize("America/New_York").tz_convert("Asia/Manila").strftime("%d %b %H:%M") for j in (i,i+f)],c=[[round(float(v),1) for v in(O[j],H[j],L[j],C[j],a[j],b[j],g[j])] for j in range(lo,hi)])
    print(k,len(P[k]["c"]),P[k]["m"],E,P[k]["h4"],P[k]["t"],(d.time[hi-1]-d.time[lo]).total_seconds()/300+1)
print(json.dumps(P,separators=(",",":")))
