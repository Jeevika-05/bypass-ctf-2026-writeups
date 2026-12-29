import sys,os,collections; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(20); j=e['observations.json']; p=j['p']; pr=collections.defaultdict(list)
for l,x,y in j['probes']: pr[l].append((x,y))
ops={}
for l,T in sorted(pr.items()):
    best=(0,None)
    for (x1,y1),(x2,y2) in itertools.combinations(T,2):
        if (x1-x2)%p==0: continue
        a=(y1-y2)*pow(x1-x2,-1,p)%p; b=(y1-a*x1)%p; sc=sum((a*x+b-y)%p==0 for x,y in T)
        if a and sc>best[0]: best=(sc,(a,b))
    print(l,best[0],len(T)); ops[l]=best[1]
v=j['terminal']
for c in reversed(j['program']):
    a,b=ops[c]; v=(v-b)*pow(a,-1,p)%p
ans=str(v); assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
save(20,ans)
