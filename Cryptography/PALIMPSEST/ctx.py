import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
walk=collections.defaultdict(list)
for h in H: walk[(h['msg'],h['X']['i'])].append(h)
t=collections.defaultdict(collections.Counter)
t2=collections.defaultdict(collections.Counter)
for k,l in walk.items():
    for p,h in enumerate(l):
        prev=l[p-1]['X']['c'] if p else -1
        nxt=h['nxt']
        t[(h['X']['c'],prev)][h['d']]+=1
        t2[(h['X']['c'],prev,nxt)][h['d']]+=1
print('d by (wheel, previous wheel in walk)')
for k,v in sorted(t.items()): print(k,dict(v))
