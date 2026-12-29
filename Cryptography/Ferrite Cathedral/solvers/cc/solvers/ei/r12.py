import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(12); j=e['fractional.json']; p=j['prime']; a=j['numerator_degree']; b=j['denominator_degree']
rows=j['rows']
M=[[pow(x,i,p) for i in range(a+1)]+[-y*pow(x,i,p)%p for i in range(b)] for x,y in rows]
R=[y*pow(x,b,p)%p for x,y in rows]; random.seed(1)
for it in range(20000):
    S=random.sample(range(len(rows)),a+1+b)
    c=modsolve([M[i] for i in S],[R[i] for i in S],p)
    if c is None: continue
    bad=[rows[i][0] for i in range(len(rows)) if (sum(u*v for u,v in zip(M[i],c))-R[i])%p]
    if len(bad)==j['faults']: break
else: raise SystemExit('none')
J=lambda v:','.join(map(str,v))
save(12,'%s|%s|%s'%(J(c[:a+1]),J(c[a+1:]+[1]),J(sorted(bad))))
