import pandas as pd
T=pd.read_pickle("results/round153/GOLD.pkl"); q=T[(T.tf=="15m")&T["L:EMA 20/50"]&T.tr&(T.hr>=3)&(T.hr<10)]; b=-1;s=n=0
for a in q.itertuples():
    if a.j>b: n+=1; s+=750*(a.r5-.07/a.dist); b=a.x5
print("20/50 back:",n,round(s)); A=T[(T.tf=="15m")]; print(len(T),len(A)); print({c[2:]:int(A[c].sum()) for c in T.columns if c[:2]=="L:"}); print({c[2:]:round(100*A[c].mean()) for c in T.columns if c[:2]=="C:"})
