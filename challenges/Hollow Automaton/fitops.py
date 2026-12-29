from solve_stage0 import *
from collections import Counter
from itertools import permutations
tr=list(traces())
S=[run(b,[dec(p) for p in ph]) for b,ph,e in tr]
inv_={}
for i in range(80):
    c,j,v=max((c,j,v) for j in range(80) for v,c in Counter(tr[t][2][i]^S[t][j] for t in range(100)).most_common(1))
    inv_[j]=(i,v)
D=[]
for b,ph,e in tr:
    D.append((b,[dec(p) for p in ph],[e[inv_[j][0]]^inv_[j][1] for j in range(80)]))
res=[]
for m in permutations(range(7)):
    ok=sum(run(b,[(m[o],a,c) for o,a,c in ins])==g for b,ins,g in D)
    res.append((ok,m))
res.sort(reverse=True);print(res[:4])
