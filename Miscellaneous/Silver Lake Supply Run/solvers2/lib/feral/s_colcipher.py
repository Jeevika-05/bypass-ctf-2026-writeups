import itertools, hashlib
def solve(d):
    B=7; pr=d['probes']; good=[]
    for perm in itertools.permutations(range(B)):   # cipher[perm[k]] = S(plain[k])
        S={}; ok=True
        for p,c in pr:
            for b in range(0,len(p),B):
                for k in range(B):
                    x=p[b+k]; y=c[b+perm[k]]
                    if S.setdefault(x,y)!=y: ok=False;break
                if not ok:break
            if not ok:break
        if ok and len(set(S.values()))==len(S): good.append((perm,S))
    print('perms',len(good),[g[0] for g in good])
    perm,S=good[0]; Si={v:k for k,v in S.items()}; t=d['target']; out=''
    missing=[c for c in set(t) if c not in Si]; print('missing cipher symbols',missing)
    for b in range(0,len(t),B):
        blk=t[b:b+B]; out+=''.join(Si.get(blk[perm[k]],'?') for k in range(B))
    out=out[:d['length']]; print(out, hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256'])
    return out
