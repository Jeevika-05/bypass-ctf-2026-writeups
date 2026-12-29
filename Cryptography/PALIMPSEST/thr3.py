import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
t=collections.defaultdict(collections.Counter)
for h in H:
    X=h['X']; c=X['c']
    if par[c]<0: continue
    t[(c,'seed' if X['pos']==0 else 'driven', X['old']<X['pw'], X['old']==X['pw'])][h['d']]+=1
for k,v in sorted(t.items(),key=str): print(k,dict(v))
