import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
byw=collections.defaultdict(list)
for idx,h in enumerate(H): byw[(h['msg'],h['X']['c'])].append(idx)
t=collections.defaultdict(collections.Counter)
for key,l in byw.items():
    for i1,i2 in zip(l,l[1:]):
        a,b=H[i1],H[i2]
        if a['X']['pos']==0: continue
        t[(a['X']['new'],a['d'])][a['d']!=b['d']]+=1
for k in sorted(t): print(k,'noflip',t[k][False],'flip',t[k][True])
