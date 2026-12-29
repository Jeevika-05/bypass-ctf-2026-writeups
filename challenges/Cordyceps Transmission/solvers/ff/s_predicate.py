import itertools, hashlib
def cond(r,m,b,c): return r[b]%m < r[c]%m
def fwd(r,m,a,b,c):
    if cond(r,m,b,c): r[a]=(r[a]+r[b])&255
    else: r[a]^=r[c]
def inv(r,m,a,b,c):
    if cond(r,m,b,c): r[a]=(r[a]-r[b])&255
    else: r[a]^=r[c]
def solve(d):
    ops=sorted({i[0] for p in d['probes'] for i in p[1]}|{i[0] for i in d['program']}); assert len(ops)==4
    good=[]
    for order in itertools.permutations([3,5,7,11]):
        mp=dict(zip(ops,order)); ok=True
        for init,ins,fin in d['probes']:
            r=list(init)
            for o,a,b,c in ins: fwd(r,mp[o],a,b,c)
            if r!=fin: ok=False;break
        if ok: good.append(mp)
    print('mappings',good)
    mp=good[0]; r=list(d['terminal'])
    for o,a,b,c in reversed(d['program']): inv(r,mp[o],a,b,c)
    ans=bytes(r).hex()
    print('sha ok', hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
    return ans
