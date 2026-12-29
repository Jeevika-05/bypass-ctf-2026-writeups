import hashlib
def solve(d):
    B=d['bases']; n=len(B); rad=[1]
    for b in B: rad.append(rad[-1]*b)
    cand=[set(range(n)) for _ in range(n)]
    for v,e in d['probes']:
        dig=[(v//rad[i])%B[i] for i in range(n)]
        for j in range(n): cand[j]={i for i in cand[j] if dig[i]==e[j]}
    print([sorted(c) for c in cand])
    # resolve by bounds then uniqueness
    perm=[None]*n; changed=True
    cand=[set(c) for c in cand]
    while changed:
        changed=False
        for j in range(n):
            if len(cand[j])==1:
                x=next(iter(cand[j]))
                for k in range(n):
                    if k!=j and x in cand[k]: cand[k].discard(x); changed=True
    assert all(len(c)==1 for c in cand); perm=[next(iter(c)) for c in cand]
    dig=[0]*n
    for j,x in enumerate(d['target']): dig[perm[j]]=x
    val=sum(dig[i]*rad[i] for i in range(n)); ans=str(val); print(ans,hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
    return ans
