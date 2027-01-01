import sys; sys.path.insert(0,'tools')
import pickle, round162 as R
z=pickle.load(open('results/round162/gold.pkl','rb'))['res']
g=R.book(R.hours(z['15m',1.0],'GOLD H'),5); print(len(g), round(750*g.r5.sum()), round(100*(g.r5>0).mean()))
