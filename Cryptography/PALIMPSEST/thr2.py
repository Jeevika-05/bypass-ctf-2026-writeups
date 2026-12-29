import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
byw=collections.defaultdict(list)
for idx,h in enumerate(H): byw[(h['msg'],h['X']['c'])].append(idx)
t=collections.defaultdict(collections.Counter)
bad=[]
for key,l in byw.items():
    for i1,i2 in zip(l,l[1:]):
        a,b=H[i1],H[i2]
        if a['X']['pos']==0: continue
        X=a['X']; c=X['c']
        rel=X['new']<X['pw'] if par[c]>=0 else 'root'
        t[(c,rel)][a['d']!=b['d']]+=1
        t[('all',rel)][a['d']!=b['d']]+=1
for k,v in sorted(t.items(),key=str): print(k,'noflip',v[False],'flip',v[True])
