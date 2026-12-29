from solve_stage0 import *
tr=list(traces())
S=[run(b,[dec(p) for p in ph]) for b,ph,e in tr];X=[e for *_,e in tr]
def score(i,j):
    # best (mul,add/xor) relation: test xor const, add const
    from collections import Counter
    a=Counter(X[k][i]^S[k][j] for k in range(len(tr))).most_common(1)[0]
    b=Counter((X[k][i]-S[k][j])&255 for k in range(len(tr))).most_common(1)[0]
    return (a[1],'xor',a[0]),(b[1],'add',b[0])
for i in range(80):
    r=sorted(((*s,j) for j in range(80) for s in score(i,j)),reverse=True)[:2]
    print(i,r)
