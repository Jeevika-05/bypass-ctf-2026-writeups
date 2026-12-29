import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
t=collections.defaultdict(collections.Counter)
for h in H:
    if len(h['opts'])==2 and h['nxt']!=-1:
        X=h['X']; c=X['c']; a,b=ch[c]
        key=(X['c'],X['c0'] in E[a],X['c1'] in E[b])
        t[key][h['nxt']==a]+=1
print('child choice by (c, child0 old in E, child1 old in E): first-child chosen counts')
for k,v in sorted(t.items()): print(k,dict(v))
# stop events
t=collections.defaultdict(collections.Counter)
for h in H:
    if h['opts']:
        X=h['X']; c=X['c']
        nxtw=h['opts']
        t[(h['kind'],c)][h['nxt']!=-1]+=1
print('continue by kind,c')
for k,v in sorted(t.items()): print(k,dict(v))
