"""First push alone on a GFT account ($100K), one trade a day, flat every night. Rules as in rounds 126 / 138. Uses the bot's own backtest."""
import numpy as np, pandas as pd
b=pd.read_csv("data/backtests/config_push_us100.csv",parse_dates=["open_time"]); R0=(b.pnl/b.risk_amount).to_numpy(); D=b.open_time.dt.normalize(); T=pd.read_pickle("results/round157/US100Cash.pkl"); T=T[(T.tf==5)&(T.p==.35)&(T.kind=="E0")]
KIND={"2 Step":((.08,.06),.04,.10,261),"1 Step":((.10,),.03,.06,287)}
def exam(i,r,targets,ml):
    for g in targets:
        bal=0.; days=0
        while True:
            if i>=len(r): return "open",i
            bal+=r[i]; days+=r[i]>=.005; i+=1
            if bal<=-ml: return "fail",i
            if bal>=g-1e-9 and days>=3: break
    return "pass",i
def funded(i,r,ml,end):
    bal=0.; good=0; pay=0.; n=0; best=worst=0.; last=D.iloc[i] if i<len(r) else end; first=None
    while i<len(r) and D.iloc[i]<end:
        v=min(r[i],.04); bal+=v; good+=v>=.005; best=max(best,v); worst=min(worst,v); i+=1
        if bal<=-ml: return pay,"lost",first
        if (D.iloc[i-1]-last).days>=14 and good>=4 and bal>=.001 and best>=-worst:
            amt=min(bal,.06) if n<2 else bal; pay+=amt*.8*.97*1e5; n+=1; first=first or D.iloc[i-1]; bal=0.; good=0; best=worst=0.; last=D.iloc[i-1]
    return pay,"live",first
def run(R,kind,rx,rf,a,z):
    tg,dl,ml,fee=KIND[kind]; out=[]
    for s in pd.date_range(a,z,freq="MS"):
        end=s+pd.DateOffset(months=24); i=int(D.searchsorted(s)); st,j=exam(i,R*rx,tg,ml)
        if st=="pass" and (j>=len(R) or D.iloc[j-1]>=end): st="open"
        mo=(D.iloc[j-1]-s).days/30.4; p,l,f=funded(j,R*rf,ml,end) if st=="pass" else (0,"-",None)
        out.append((st,mo if st=="pass" else np.nan,p,l,24-mo if st=="pass" else np.nan,(f-s).days/30.4 if f is not None else np.nan))
    o=pd.DataFrame(out,columns="st mo pay live left first".split()); q=o[o.st=="pass"]
    return f"passed {100*(o.st=='pass').mean():3.0f}% failed {100*(o.st=='fail').mean():3.0f}% | months to pass {q.mo.median():4.1f}, first payout {q['first'].median():4.1f} | funded: lost {100*(q.live=='lost').mean():3.0f}%, ${q.pay.sum()/max(q.left.sum(),1e-9):5,.0f} a month | kept in 24 months ${o.pay.mean()-fee:7,.0f}, nothing paid {100*(o.pay==0).mean():3.0f}%"
if __name__=="__main__":
    print("biggest one-day loss, R:",R0.min().round(2))
    for nm,sl in (("backtest",0),("every loser 0.05R worse (2 to 5 points)",.05),("every loser 0.15R worse",.15)):
        R=R0-np.where(R0<0,sl,0); print("\n##",nm)
        for k in KIND:
            for rk in (.0025,.00375,.005,.0075):
                print(k,f"${rk*1e5:,.0f}"); print("    start 2017-22:",run(R,k,rk,rk,"2017-01","2022-12")); print("    start 2023-24:",run(R,k,rk,rk,"2023-01","2024-11"))
