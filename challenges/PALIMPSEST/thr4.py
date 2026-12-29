import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
byw=collections.defaultdict(list)
for idx,h in enumerate(H): byw[(h['msg'],h['X']['c'])].append(idx)
t=collections.defaultdict(collections.Counter)
for key,l in byw.items():
    for i1,i2 in zip(l,l[1:]):
        a,b=H[i1],H[i2]
        X=a['X']; c=X['c']
        if X['pos']==0 or c<5: continue
        rel='<' if X['new']<X['pw'] else ('=' if X['new']==X['pw'] else '>')
        t[(rel,a['d'])][b['d']]+=1
for k,v in sorted(t.items()): print(k,'-> dnext',dict(v))
