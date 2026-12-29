import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(18); j=e['recurrence.json']; p=j['modulus']; n=j['order']; T=j['traces']
X=[t[:n][::-1] for t in T]; y=[t[n] for t in T]; random.seed(1)
for it in range(2000):
    S=random.sample(range(len(T)),n); c=modsolve([X[i] for i in S],[y[i] for i in S],p)
    if c is None: continue
    good=sum((sum(a*b for a,b in zip(x,c))-v)%p==0 for x,v in zip(X,y))
    if good>len(T)*0.7: break
else: raise SystemExit('none')
def real(t):
    s=list(t[:n])
    for k in range(len(t)-n): s.append(sum(a*b for a,b in zip(c,s[::-1]))%p)
    return s
dist={sum(a!=b for a,b in zip(real(t),t)) for t in T}; print('good first eq',good,'altered per trace',dist); assert dist=={1}
s=list(j['terminal_seed'])
for k in range(j['forecast_count']): s.append(sum(a*b for a,b in zip(c,s[::-1]))%p)
J=lambda v:','.join(map(str,v))
save(18,J(c)+'|'+J(s[n:]))
