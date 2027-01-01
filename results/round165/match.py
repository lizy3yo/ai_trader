import sys; sys.path.insert(0,"results/round165"); import numpy as np,pandas as pd; from video_trades import T
d=pd.read_csv("results/round165/dec31_m5.csv",parse_dates=["time"]); d.index=d.time-pd.Timedelta("2h"); c=d.close; e={n:c.ewm(span=n,adjust=False).mean() for n in (8,13,21)}
h=pd.read_csv("results/round165/dec31_h4.csv",parse_dates=["time"]).set_index("time").close; h4=np.sign(h-h.ewm(span=200,adjust=False).mean()); h4.index=h4.index+pd.Timedelta("2h")
z=np.load("results/round165/dec31_ticks.npz"); tt=pd.to_datetime(z["time_msc"],unit="ms")-pd.Timedelta("2h"); B,A=z["bid"],z["ask"]
G={}
for t in T: G.setdefault((t[0],t[1],t[2]),[]).append(t)
bal=10.; rows=[]
for (day,ck,s),v in G.items():
    ct=pd.Timestamp(f"2026-12-{day} {ck}"); pr=sum(t[6] for t in v); lots=sum(t[3] for t in v)/100; ent=[t[4] for t in v]; hold=[]; ex=v[0][5]
    n=tt.searchsorted(ct); off=np.nan
    if n<len(tt): off=ex-(B[n] if s>0 else A[n]); 
    if not np.isnan(off) and abs(off)<1.5:
        q=(A if s>0 else B)[:n]
        for x in ent:
            near=np.flatnonzero(np.abs(q-(x-off))<.12); hold.append((ct-tt[near[-1]]).total_seconds()/60 if len(near) else np.nan)
    op=ct-pd.Timedelta(minutes=np.nanmax(hold)) if len(hold) and not np.isnan(hold).all() else ct
    k=d.index.searchsorted(op,"right")-2; a,b,g=(e[m].iloc[k] for m in (8,13,21)); st="in order" if s*(a-b)>0 and s*(b-g)>0 else "8/13 only" if s*(a-b)>0 else "AGAINST"
    x=s*(e[8]-e[13]).iloc[:k+1].to_numpy(); age=0
    while age<len(x) and x[-1-age]>0: age+=1
    f=(s*(e[8]-e[13])>0)&(s*(e[13]-e[21])>0); f=f.iloc[:k+1].to_numpy(); fa=0
    while fa<len(f) and f[-1-fa]: fa+=1
    rows.append((ct.strftime("%d %H:%M:%S"),"buy" if s>0 else "sell",len(v),lots,round(np.mean([abs(t[5]-t[4]) for t in v]),2),round(pr,2),round(bal,2),f"{100*pr/bal:.0f}%",round(lots*100*3560/bal),round(off,2),"/".join("?" if np.isnan(q) else f"{q:.1f}" for q in hold),st if ct<d.index[-1] else "video",age,fa,"with" if h4.asof(op)==s else "against")); bal+=pr
R=pd.DataFrame(rows,columns="closed side n lots move profit balance_before gain x_leverage off mins_held_min lines cross_age order_age 4h".split()); pd.set_option("display.width",220); print(R.to_string()); print("final",round(bal,2),"groups",len(R),"won",(R.profit>0).sum()); R.to_csv("results/round165/video_groups.csv",index=False)
