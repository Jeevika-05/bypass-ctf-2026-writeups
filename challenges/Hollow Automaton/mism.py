from solve_stage0 import *
from collections import Counter
tr=list(traces())
S=[run(b,[dec(p) for p in ph]) for b,ph,e in tr]
M={}
for i in range(80):
    c,j,v=max((c,j,v) for j in range(80) for v,c in Counter(tr[t][2][i]^S[t][j] for t in range(100)).most_common(1))
    M[i]=(j,v)
inv_={j:(i,v) for i,(j,v) in M.items()}
touched=Counter();tb=Counter()
for t,(b,ph,e) in enumerate(tr):
    got=[e[inv_[j][0]]^inv_[j][1] for j in range(80)]
    bad=[j for j in range(80) if got[j]!=S[t][j]]
    ins=[dec(p) for p in ph]
    print(t,ins,[(j,b[j],S[t][j],got[j]) for j in bad])
