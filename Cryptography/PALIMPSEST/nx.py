import pickle, collections
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
t=collections.defaultdict(collections.Counter)
for r in data:
    w=list(r['w']); L=len(r['lg'])
    for pos,(c,d,k) in enumerate(r['lg']):
        nxt=r['lg'][pos+1][0] if pos+1<L else -1
        new=(w[c]+d)%26
        t[(c,'E' if new in E[c] else '.',d)][nxt]+=1
        w[c]=new
for k,v in sorted(t.items()): print(k,dict(v))
