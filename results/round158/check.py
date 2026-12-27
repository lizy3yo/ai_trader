"""A plain hour-by-hour walk, written apart from round138, against the fast version. Also the margin used."""
import pickle, random, sys
import numpy as np, pandas as pd
sys.path.insert(0,"tools"); import round158 as X
TR=pickle.load(open(X.OUT/"trades.pkl","rb"))
def book(name,mult,slip):
    out=[]
    for t in TR:
        if t[4] not in X.SETS[name]: continue
        if any(o[2]==t[2] and o[3]!=t[3] and o[1]>t[0] for o in out[-60:]): continue
        out.append(t)
    return [(h0,h1,X.BASE[g]*mult,v,w,r-(slip if r<0 else 0)) for h0,h1,s,d,g,v,w,r,q in out]
def walk(B,d0,kind,end):
    phases,day,tot=((.08,.06),.04,.10) if kind=="2 Step" else ((.10,),.03,.06)
    h=d0*24
    for goal in phases:
        start=h; todo=[t for t in B if start<=t[0]<end*24]; bal=ref=0.; good=0; opened=0.; live=[]; i=0; ok=False
        while h<end*24:
            opened=bal
            while h<end*24:
                while i<len(todo) and todo[i][0]==h: live.append(todo[i]); i+=1
                for t in [t for t in live if t[1]==h]: bal+=t[2]*t[5]
                live=[t for t in live if t[1]>h]
                eq=bal+sum(t[2]*t[3][h-t[0]] for t in live); lo=min(eq,bal+sum(t[2]*t[4][h-t[0]] for t in live))
                if (h%24==0): day_low=lo
                day_low=min(day_low,lo); h+=1
                if h%24==0: break
            if ref-day_low>=day or day_low<=-tot: return "fail",h//24-1
            good+=bal-opened>=.005-1e-7
            if bal>=goal-1e-7 and good>=3: ok=True; break
            ref=max(bal,eq)
        if not ok: return "open",end
    return "pass",h//24
random.seed(5); bad=n=0
for _ in range(24):
    name,m,s=random.choice(list(X.SETS)),random.choice(X.MULT),random.choice((0,.05,.15)); B=book(name,m,s); X.load(name,m,s)
    for _ in range(4):
        d0,k=random.randrange(2,3480),random.choice(("2 Step","1 Step")); e=min(d0+400,3616); a,b=X.K.exam(d0,(0,),k,e),walk(B,d0,k,e); n+=1
        if a[0]!=b[0] or abs(a[1]-b[1])>1: bad+=1; print(name,m,s,d0,k,a,b)
print("walks",n,"different",bad)
