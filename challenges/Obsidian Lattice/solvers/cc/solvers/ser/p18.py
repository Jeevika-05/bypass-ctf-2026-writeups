import json
from collections import Counter,defaultdict
e=json.load(open('page18.json'))['evidence'][0]['json'];lv=e['leaves']
vals=defaultdict(list)
for a,b,v in e['replicates']: vals[frozenset((a,b))].append(v)
print(len(vals),Counter(len(v) for v in vals.values()))
D={}
for k,v in vals.items():
    c=Counter(v).most_common();assert c[0][1]>=5 and (len(c)==1 or c[1][1]<5),(k,c)
    D[k]=c[0][0]
merges=[]
def build(S):
    if len(S)==1: return
    h=max(D[frozenset((a,b))] for a in S for b in S if a<b)
    # components using edges with dist<h
    comp={x:x for x in S}
    def find(x):
        while comp[x]!=x: comp[x]=comp[comp[x]];x=comp[x]
        return x
    for a in S:
        for b in S:
            if a<b and D[frozenset((a,b))]<h: comp[find(a)]=find(b)
    groups=defaultdict(list)
    for x in S: groups[find(x)].append(x)
    assert len(groups)==2,(h,len(groups))
    merges.append((h,sorted(S)))
    for g in groups.values(): build(sorted(g))
build(sorted(lv))
hs=[h for h,_ in merges];assert len(set(hs))==len(hs)==31
merges.sort()
ans=';'.join('%d:%s'%(h,','.join(s)) for h,s in merges);print(ans[:300])
open('ans/18.txt','w').write(ans)
