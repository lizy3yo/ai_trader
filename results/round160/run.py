import sys, pickle, inspect; sys.path.insert(0,"results/round159"); import exact as E, numpy as np, pandas as pd
from multiprocessing import Pool
from small import risk
K=E.K
K.KIND.update({"Prem5":((.10,.05),.03,.10),"Prem6":((.10,.06),.03,.10),"PremDD5":((.10,.05),.05,.10),"1S2":((.10,),.02,.06),"FN":((.08,.04),.04,.08),"G1":((.08,.06),.04,.10)})
src=inspect.getsource(K.funded)
def var(**r):
    s=src
    for a,b in r.values(): assert s.count(a)>=1,a; s=s.replace(a,b)
    ns=dict(vars(K)); exec(s,ns); return ns["funded"]
PREM=var(a=("d - last >= 14 and good >= 4","good >= 7"),b=("(.8, .6, .4, .2)","(.85, .6, .4, .2)"))
G1=var(a=("if hits >= 4:","if hits >= 1:"))
FN=var(a=("good >= 4 and ",""),b=("big >= -small and ",""),c=("if hits >= 4:","if False:"),d=("(.8, .6, .4, .2)[hits] * .97",".8"),e=("cap = kind","cap = 9 if kind"),) if False else None
ACC={"2 Step GOAT $10K $39":("2 Step",10,39,K.funded),"2 Step GOAT $5K $22":("2 Step",5,22,K.funded),"GOAT 1% open loss $10K $25":("G1",10,25,G1),"Premium $10K $37":("Prem5",10,37,PREM),"Premium $10K $25":("Prem6",10,25,PREM),"Premium $5K 5% day $33":("PremDD5",5,33,PREM),"1 Step $5K 2% day $34":("1S2",5,34,K.funded),"FundedNext $5K $33 (exam only)":("FN",5,33,None)}
MIX={"six":(0,2,3,4,7,9),"seven":(0,1,2,3,6,8,9),"nine":(0,1,2,3,4,6,7,8,9)}
def lots(use,ns,sc,size):
    m=np.zeros((1,14),np.float32); m[0,list(ns)]=1; f=np.minimum(E.Y.scaled(use,m)[0]*sc,.01)*size*1000; out=np.zeros(14)
    for n in ns:
        q=risk[n][0]; k=np.floor(f[n]/q+1e-9); k=1 if k==0 and q<=1.5*f[n] else k; out[n]=k*q/(size*1000)
    return out
def exam1(d0,kind,end):                                                   # exam, with the 1% open-loss limit for G1
    if kind!="G1": return K.exam(d0,(0,),kind,end)
    t=d0
    for g in (.08,.06):
        if t>=end: return "open",end
        fall,mn,cl,f,_,n=K.cut(t,end-t,(0,)); bad=(fall>=.04)|(mn<=-.10)|(f<=-.01); ok=(np.cumsum(cl)>=g-1e-7)&(np.cumsum(cl>=.005-1e-7)>=3)
        b,o=(int(np.argmax(z)) if z.any() else 10**6 for z in (bad,ok))
        if b<=o and b<10**6: return "fail",t+b
        if o==10**6: return "open",end
        t+=o+1
    return "pass",t
def job(a):
    acc,mx,sc,slip=a; kind,size,fee,fun=ACC[acc]; use=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); f=lots(use,MIX[mx],sc,size); E.load(f,slip); K.A["size"]=size
    ds=list(range(2,3616-365,14)); ex={d:exam1(d,kind,min(d+731,3616)) for d in ds}; rows=[]
    def row(d,fm,fs,pay,how): return (acc,mx,sc,slip,fm,fs,d,ex[d][0],(ex[d][1]-d)/30.44,how,*[sum(x for q,x in pay if q<=d+m*30.44)-fee if d+m*30.44<=3617 else np.nan for m in (6,12,24)],next((( q-d)/30.44 for i,(q,_) in enumerate(pay) if sum(x for _,x in pay[:i+1])>=287),np.nan))
    if fun is None: return [row(d,"-",0,[],"-") for d in ds]
    for fm in ("seven","nine"):
        for fs in (.0075,.01,.0125):
            E.load(lots(use,MIX[fm],fs,size),slip); K.A["size"]=size
            for d in ds:
                pay,how=fun(ex[d][1],(0,),kind if kind in("2 Step",) else kind,min(d+731,3616)) if ex[d][0]=="pass" and ex[d][1]<3616 else ([],"-"); rows.append(row(d,fm,fs,pay,how))
    return rows
if __name__=="__main__":
    key=["mix","sc","fmix","fsc"]; col="acc mix sc slip fmix fsc d0 res mo how k6 k12 k24 grow".split()
    with Pool(6) as p:
        d=pd.DataFrame([x for r in p.imap_unordered(job,[(a,m,s,0) for a in ACC for m in MIX for s in (.02,.025,.03)]) for x in r],columns=col); J=[]
        for a,g in d[d.d0<2191].groupby("acc"):
            t=(g.groupby(key).apply(lambda q:((q.res=="pass")&(q.mo<=12)).mean()-(q.res=="fail").mean(),include_groups=False) if "exam only" in a else g.groupby(key).k12.mean()).idxmax(); J+=[(a,t[0],t[1],sl) for sl in (.05,.15)]
        d=pd.concat([d,pd.DataFrame([x for r in p.imap_unordered(job,J) for x in r],columns=col)])
    d.to_pickle("results/round160/r0.pkl")
