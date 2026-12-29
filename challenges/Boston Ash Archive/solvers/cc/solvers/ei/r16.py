import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(16); j=e['observations.json']; p=j['p']; pr=j['probes']
M=[[1]+x+[x[i]*x[k]%p for i in range(7) for k in range(i+1,7)] for x,y in pr]; y=[v for x,v in pr]
random.seed(1)
for it in range(200000):
    S=random.sample(range(len(pr)),29)
    c=modsolve([M[i] for i in S],[y[i] for i in S],p)
    if c is None: continue
    bad=sum((sum(a*b for a,b in zip(m,c))-v)%p!=0 for m,v in zip(M,y))
    if bad<=18:
        ans=','.join(map(str,c))
        if hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']: break
else: raise SystemExit('none')
print('tries',it,'bad',bad,'nonzero cross',sum(v!=0 for v in c[8:])); save(16,ans)
