import sys,os,collections; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(13); j=e['observations.json']; p=j['p']; pr=collections.defaultdict(list)
for l,a,b in j['probes']: pr[l].append((a,b))
n=len(j['terminal']); ops={}
for l,T in sorted(pr.items()):
    best=[]
    for i in range(n):
        for jj in range(n):
            if i==jj: continue
            for (b1,a1),(b2,a2) in itertools.combinations(T,2):
                if (b1[jj]-b2[jj])%p==0: continue
                a=((a1[i]-b1[i])-(a2[i]-b2[i]))*pow(b1[jj]-b2[jj],-1,p)%p; b=(a1[i]-b1[i]-a*b1[jj])%p
                if not a: continue
                sc=sum(all(y[k]==((x[k]+a*x[jj]+b)%p if k==i else x[k]) for k in range(n)) for x,y in T)
                if not best or sc>best[0]: best=[sc,(i,jj,a,b)]
    print(l,len(T),best); ops[l]=best[1]
s=list(j['terminal'])
for c in reversed(j['program']):
    i,jj,a,b=ops[c]; s[i]=(s[i]-a*s[jj]-b)%p
ans=','.join(map(str,s)); ok=hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
print(ok); assert ok
save(13,ans)
