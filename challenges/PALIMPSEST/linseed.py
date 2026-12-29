import itertools
exec(open('seedfit.py').read().split("for P in presses:\n    w=P['old']")[0])
def solve_mod(rows, rhs, p):
    # gaussian elimination mod prime p; return (consistent, rank)
    n=len(rows[0]); A=[r[:]+[b] for r,b in zip(rows,rhs)]; rk=0
    for c in range(n):
        piv=next((i for i in range(rk,len(A)) if A[i][c]%p),None)
        if piv is None: continue
        A[rk],A[piv]=A[piv],A[rk]
        inv=pow(A[rk][c],-1,p); A[rk]=[(v*inv)%p for v in A[rk]]
        for i in range(len(A)):
            if i!=rk and A[i][c]%p:
                f=A[i][c]; A[i]=[(a-f*b)%p for a,b in zip(A[i],A[rk])]
        rk+=1
    ok=all(any(v%p for v in r[:-1]) or r[-1]%p==0 for r in A)
    return ok,rk
def feats(P, extra):
    f=list(P['old'])+[P['pt'],P['ct']]
    if extra: f+= [P['n']]
    return f+[1]
for extra in (0,1):
  for choice in itertools.product(*[P['seeds'] for P in presses]):
    rows=[feats(P,extra) for P in presses]
    res=[]
    for p in (2,5):
        ok,rk=solve_mod(rows,[s%p for s in choice],p); res.append(ok)
    if all(res): print('LINEAR FIT', extra, choice)
    elif any(res): print('partial', extra, res, choice) if len(choice) else None
print('done')
