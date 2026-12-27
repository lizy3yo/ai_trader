import sys, random, pickle, re
import numpy as np
sys.path.insert(0,"results/round159"); sys.path.insert(0,"tools"); import exact as E
src=open("results/round158/check.py").read(); walk_src=src[src.index("def walk"):src.index("random.seed")]; ns={}; exec("import numpy as np\n"+walk_src,ns); walk=ns["walk"]
TR=pickle.load(open(E.Y.OUT/"trades.pkl","rb")); random.seed(9); bad=n=0
def book(f,slip):
    out=[]
    for t in TR:
        if f[t[4]] and not any(o[2]==t[2] and o[3]!=t[3] and o[1]>t[0] for o in out[-80:]): out.append(t)
    return [(h0,h1,f[g],v,np.minimum(w,v),r-(slip if r<0 else 0)) for h0,h1,s,d,g,v,w,r in out]
for name,sc in (("gold, ETH, US100, US500, push, crossover",.025),("gold, BTC, ETH, US100, 20/50, crossover, 50 line",.025),("all 12",.02),("pick 2017-22",.025)):
    f=E.sizes(TR,E.MIX[name],sc)
    for s in (0,.15):
        E.load(f,s); B=book(f,s)
        for _ in range(12):
            d0,k=random.randrange(2,3300),random.choice(("1 Step","2 Step")); a,b=E.K.exam(d0,(0,),k,d0+300),walk(B,d0,k,d0+300); n+=1
            if a[0]!=b[0] or abs(a[1]-b[1])>1: bad+=1; print(name,s,d0,k,a,b)
print("walks",n,"different",bad)
