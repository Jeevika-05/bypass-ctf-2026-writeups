import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
# link consecutive steps of same wheel within a message, know role of each hop
roles={}
byw=collections.defaultdict(list)
k=0
import itertools
# recompute role: pos==0 -> seed
for idx,h in enumerate(H):
    X=h['X']
    byw[(h['msg'],X['c'])].append(idx)
t=collections.defaultdict(collections.Counter)
for key,l in byw.items():
    for i1,i2 in zip(l,l[1:]):
        a,b=H[i1],H[i2]
        if a['X']['pos']==0: continue
        c=a['X']['c']
        t[(c,a['d'],a['nxt'])][a['d']!=b['d']]+=1
for k,v in sorted(t.items()): print(k,'noflip/flip',v[False],v[True])
